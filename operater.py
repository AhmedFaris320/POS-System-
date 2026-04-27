try:
    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.label import Label
    from kivy.factory import Factory
    from kivy.uix.behaviors.button import ButtonBehavior
    import re
    from pymongo import MongoClient
    import re
    from kivy.lang import Builder

    Builder.load_file('op/operater.kv')

    # Register ButtonBehavior with Factory so it can be used in .kv files
    Factory.register('ButtonBehavior', ButtonBehavior)
    
except Exception as e:
    raise ImportError(
        "Kivy is required to run this app. Install it with `pip install kivy`."
    ) from e

class OperaterScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # in-memory cart: list of product_codes and quantities
        self.cart = []
        self.qty = []
        self.total = 0.0
        print("[operater] OperaterScreen initialized")

    def update_purchases(self):
        """Add product to cart and update the receipt.

        Behavior follows the example you provided but uses the KV ids in this repo:
          - code_input -> product code input (on_text_validate calls this)
          - Products -> container where product rows are added
          - our_product / our_price -> current product display
          - Recipt -> receipt preview TextInput
          - qty_input, price_input, total_input, disc_input, discper_input, vat_input
        """
        pcode = str(self.ids.code_input.text).strip()
        products_box = self.ids.Products
        if not pcode:
            return

        # Lookup product document from DB
        try:
            prod = self.lookup_product(pcode)
        except Exception as e:
            print(f"DB lookup error: {e}")
            prod = None

        if prod is None:
            print(f"Product code '{pcode}' not found in DB")
            self.ids.our_product.text = "Not found"
            self.ids.our_price.text = "0.00"
            self.ids.price_input.text = "0.00"
            self.ids.total_input.text = "0.00"
            return

        # Resolve product name and price (support multiple field names)
        pname = prod.get('product_name') or prod.get('name') or prod.get('product') or 'Unknown'
        raw_price = prod.get('price', prod.get('product_price', 0.0))
        try:
            pprice = float(raw_price or 0.0)
        except Exception:
            pprice = 0.0

        # Add a visual row to the Products container
        details = BoxLayout(size_hint_y=None, height=30, pos_hint={"top": 1})
        code_label = Label(text=pcode, size_hint_x=0.2, color=(.06, .45, .45, 1), font_size=10)
        name_label = Label(text=str(pname), size_hint_x=0.3, color=(.06, .45, .45, 1), font_size=10)
        qty_label = Label(text='1', size_hint_x=0.1, color=(.06, .45, .45, 1), font_size=10)
        disc_label = Label(text='0.00', size_hint_x=0.1, color=(.06, .45, .45, 1), font_size=10)
        price_label = Label(text=f"{pprice:.2f}", size_hint_x=0.1, color=(.06, .45, .45, 1), font_size=10)
        total_label = Label(text=f"{pprice:.2f}", size_hint_x=0.2, color=(.06, .45, .45, 1), font_size=10)
        details.add_widget(code_label)
        details.add_widget(name_label)
        details.add_widget(qty_label)
        details.add_widget(disc_label)
        details.add_widget(price_label)
        details.add_widget(total_label)
        products_box.add_widget(details)

        # Update in-memory cart and qty
        ptarget = -1
        for i, c in enumerate(self.cart):
            if c == pcode:
                ptarget = i
                break

        if ptarget >= 0:
            self.qty[ptarget] += 1
        else:
            self.cart.append(pcode)
            self.qty.append(1)

        # Rebuild receipt preview from cart contents
        preview = self.ids.Recipt
        prev_text = preview.text
        marker = '\n\nTotal'
        cut = prev_text.find(marker)
        if cut > 0:
            prev_text = prev_text[:cut]

        lines = []
        total_amount = 0.0
        for i, item_code in enumerate(self.cart):
            item_prod = None
            try:
                item_prod = self.lookup_product(item_code)
            except Exception:
                item_prod = None
            item_name = item_prod.get('product_name') if item_prod else f"Unknown ({item_code})"
            item_price = 0.0
            if item_prod:
                try:
                    item_price = float(item_prod.get('price', item_prod.get('product_price', 0.0)) or 0.0)
                except Exception:
                    item_price = 0.0
            item_qty = self.qty[i]
            item_total = item_price * item_qty
            total_amount += item_total
            lines.append(f"{item_name}\t\tx{item_qty}\t{item_price:.2f}")

        receipt_body = '\n'.join(lines)
        receipt_total = f"\n\nTotal:\t\t\t{total_amount:.2f}"
        preview.text = prev_text + '\n' + receipt_body + receipt_total

        # Update current display fields
        self.ids.our_product.text = str(pname)
        self.ids.our_price.text = f"{pprice:.2f}"
        self.ids.price_input.text = f"{pprice:.2f}"
        try:
            qty_idx = self.cart.index(pcode)
            self.ids.qty_input.text = str(self.qty[qty_idx])
        except Exception:
            self.ids.qty_input.text = '1'
        try:
            self.ids.total_input.text = f"{pprice * int(self.ids.qty_input.text):.2f}"
        except Exception:
            self.ids.total_input.text = f"{pprice:.2f}"
        self.ids.disc_input.text = '0.00'
        self.ids.discper_input.text = '0'
        self.ids.vat_input.text = '15%'

    def logout(self):
        """Logout the current operator and return to Sign In screen.

        Uses the ScreenManager if available, with a fallback to App root.
        """
        # Clear displayed username in header immediately
        try:
            if 'loggedin_user' in self.ids:
                self.ids.loggedin_user.text = ''
        except Exception:
            pass

        # Switch to the Sign-In screen (preferred via ScreenManager)
        from kivy.app import App
        try:
            app_root = App.get_running_app().root
        except Exception as e:
            app_root = None
            print(f"OperaterScreen.logout: cannot get App root: {e}")

        switched = False
        # try the screen manager on app root
        try:
            if app_root and hasattr(app_root, 'ids') and 'scrn_mngr_main' in app_root.ids:
                sm = app_root.ids.scrn_mngr_main
                try:
                    sm.current = 'screensi'
                    switched = True
                except Exception:
                    # try by screen name if different
                    try:
                        sm.current = 'screensi'
                        switched = True
                    except Exception:
                        pass
        except Exception:
            pass

        # fallback: use this widget's parent manager
        if not switched:
            try:
                if hasattr(self.parent, 'manager') and self.parent.manager:
                    self.parent.manager.current = 'screensi'
                    switched = True
            except Exception:
                pass

        # final fallback: try setting root.current
        if not switched and app_root is not None:
            try:
                app_root.current = 'screensi'
                switched = True
            except Exception:
                pass

        # Clear sign-in fields/messages so no credentials remain visible
        try:
            # if we have the screenmanager, fetch the sign-in screen by name
            si_widget = None
            if app_root and hasattr(app_root, 'ids') and 'scrn_mngr_main' in app_root.ids:
                sm = app_root.ids.scrn_mngr_main
                try:
                    # 'screensi' is the name used in main.kv
                    si_screen = sm.get_screen('screensi')
                except Exception:
                    si_screen = None
                if si_screen:
                    # find the SignInScreen instance among its children
                    for c in si_screen.children:
                        if hasattr(c, 'ids') and 'user_field' in c.ids:
                            si_widget = c
                            break
            # if not found via app root, try parent chain
            if si_widget is None:
                try:
                    parent = self.parent
                    while parent is not None:
                        if hasattr(parent, 'ids') and 'user_field' in parent.ids:
                            si_widget = parent
                            break
                        parent = getattr(parent, 'parent', None)
                except Exception:
                    pass

            if si_widget is not None:
                try:
                    si_widget.ids.user_field.text = ''
                except Exception:
                    pass
                try:
                    si_widget.ids.pswd_field.text = ''
                except Exception:
                    pass
                try:
                    si_widget.ids.info.text = ''
                except Exception:
                    pass
        except Exception as e:
            print(f"OperaterScreen.logout: error clearing sign-in fields: {e}")
    def lookup_product(self, code):
        """Robust lookup of product by product_code directly from MongoDB.

        Attempts: exact string, case-insensitive regex, numeric, upper/lower variants.
        Returns the document or None.
        """
        code = str(code).strip()
        print(f"[operater.lookup] searching for code: {code!r}")
        if not code:
            print("[operater.lookup] empty code")
            return None
        client = MongoClient('mongodb://localhost:27017/', serverSelectionTimeoutMS=2000)
        db = client['silverpos']
        col = db['stocks']

        # 1) exact matches across likely fields
        candidate_fields = ['product_code', 'code', 'sku', 'barcode']
        for field in candidate_fields:
            try:
                print(f"[operater.lookup] trying exact match on field '{field}' for {code!r}")
                prod = col.find_one({field: code})
                if prod:
                    print(f"[operater.lookup] exact match found on {field}: _id={prod.get('_id')}")
                    return prod
            except Exception:
                pass

        # 2) case-insensitive regex allowing surrounding whitespace
        try:
            rx = f'^\\s*{re.escape(code)}\\s*$'
            print(f"[operater.lookup] trying case-insensitive whitespace-tolerant regex {rx!r}")
            prod = col.find_one({'product_code': {'$regex': rx, '$options': 'i'}})
            if prod:
                print(f"[operater.lookup] regex (whitespace-tolerant) match: _id={prod.get('_id')}")
                return prod
        except Exception:
            pass

        # 3) numeric match (if code is integer-like) across candidate fields
        if re.fullmatch(r'\d+', code):
            try:
                ival = int(code)
                for field in candidate_fields:
                    try:
                        prod = col.find_one({field: ival})
                        if prod:
                            print(f"[operater.lookup] numeric match found on {field}: _id={prod.get('_id')}")
                            return prod
                    except Exception:
                        pass
            except Exception:
                pass

        # 4) try variants (upper/lower) on product_code field
        for variant in (code.upper(), code.lower()):
            try:
                print(f"[operater.lookup] trying variant match for {variant!r}")
                prod = col.find_one({'product_code': variant})
                if prod:
                    print(f"[operater.lookup] variant match found: _id={prod.get('_id')}")
                    return prod
            except Exception:
                pass

        # 5) fallback: substring match on product_code or product_name (case-insensitive)
        try:
            print(f"[operater.lookup] trying substring match against product_code/product_name for {code!r}")
            sub_rx = re.escape(code)
            prod = col.find_one({'$or': [
                {'product_code': {'$regex': sub_rx, '$options': 'i'}},
                {'product_name': {'$regex': sub_rx, '$options': 'i'}}
            ]})
            if prod:
                print(f"[operater.lookup] substring match found: _id={prod.get('_id')}")
                return prod
        except Exception:
            pass

        # 6) suffix-numeric fallback: if the entered code contains trailing digits
        # try to match any product_code that ends with the same digits (helps when
        # the letter prefix varies, e.g. user types 'PE003' but DB has 'PC003').
        try:
            m = re.search(r"(\d+)$", code)
            if m:
                digits = m.group(1)
                print(f"[operater.lookup] trying suffix-numeric match for digits={digits!r}")
                prod = col.find_one({'product_code': {'$regex': f'{digits}$', '$options': 'i'}})
                if prod:
                    print(f"[operater.lookup] suffix-numeric match found: _id={prod.get('_id')}")
                    return prod
        except Exception:
            pass

        # nothing found - print a small sample from the collection to inspect storage (no inspect tool needed)
        try:
            print("[operater.lookup] no match found; sampling first 10 docs in stocks to inspect product_code fields:")
            for doc in col.find({}, {'product_code': 1, 'code': 1, 'product_name': 1}).limit(10):
                pc = doc.get('product_code')
                code_field = doc.get('code')
                print(f"  doc _id={doc.get('_id')!s}: product_code={pc!r} (type={type(pc).__name__}), code_field={code_field!r}, product_name={doc.get('product_name')!r}")
        except Exception as e:
            print(f"[operater.lookup] error sampling docs: {e}")

        return None


class OperaterApp(App):
    title = "Operater Screen"

    def build(self):
        print("[operater] OperaterApp.build() called")
        return OperaterScreen()


if __name__ == '__main__':
    try:
        print("[operater] Starting OperaterApp...")
        oa = OperaterApp()
        oa.run()
    except Exception as e:
        import traceback
        print("[operater] Unhandled exception while starting app:")
        traceback.print_exc()