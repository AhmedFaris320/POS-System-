from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.dropdown import DropDown
from kivy.uix.button import Button
from kivy.uix.scrollview import ScrollView
from kivy.uix.gridlayout import GridLayout
import csv
import os
import random
from kivy.uix.widget import Widget
from kivy.graphics import Color, Rectangle, Line
from kivy.metrics import dp
from kivy.core.text import Label as CoreLabel
from kivy.uix.spinner import Spinner
from kivy.uix.textinput import TextInput
from pymongo import MongoClient
from collections import OrderedDict
from kivy.clock import Clock
from utils.datatable import DataTable
from datetime import datetime
import json
from pathlib import Path
from kivy.lang import Builder


Builder.load_file('admin/admin.kv')


class AdminScreen(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        
        # Create dropdown menu
        self.file_dropdown = DropDown()
        
        # Add quit button to dropdown
        quit_btn = Button(text='Quit', size_hint_y=None, height=30)
        quit_btn.bind(on_release=lambda btn: App.get_running_app().stop())
        self.file_dropdown.add_widget(quit_btn)
        # Add logout button to dropdown (clears credentials and returns to Sign-In)
        logout_btn = Button(text='Logout', size_hint_y=None, height=30)
        logout_btn.bind(on_release=lambda btn: getattr(self, 'logout', lambda: None)())
        self.file_dropdown.add_widget(logout_btn)

        # Initialize current table state and defer UI setup until kv ids are available
        self.current_table = None
        # Defer showing table and binding handlers until after kv ids are populated
        Clock.schedule_once(lambda dt: self.show_user_table(), 0)
        Clock.schedule_once(self._bind_ui_handlers, 0)

    def _bind_ui_handlers(self, *a):
        """Bind UI handlers after the kv ids have been populated."""
        try:
            # Bind toggle buttons
            self.ids.user_togle.bind(on_release=self.on_user_toggle)
            self.ids.products_togle.bind(on_release=self.on_products_toggle)

            # Bind User CRUD buttons
            self.ids.crud_add.bind(on_release=lambda x: getattr(self, 'add_user_fields', lambda: None)())
            self.ids.crud_update.bind(on_release=lambda x: getattr(self, 'update_user_fields', getattr(self, 'add_user_fields'))())
            self.ids.crud_remove.bind(on_release=lambda x: getattr(self, 'remove_user_fields', lambda: None)())

            # Bind Product CRUD buttons
            self.ids.product_crud_add.bind(on_release=lambda x: getattr(self, 'add_product_fields', lambda: None)())
            self.ids.product_crud_remove.bind(on_release=lambda x: getattr(self, 'remove_product_fields', lambda: None)())
            self.ids.product_crud_update.bind(on_release=lambda x: getattr(self, 'update_product_fields', getattr(self, 'add_product_fields'))())
        except Exception as e:
            print(f"_bind_ui_handlers: error binding UI handlers: {e}")

    def on_user_toggle(self, instance):
        """Handle user table toggle button"""
        if instance.state == 'down':
            self.ids.products_togle.state = 'normal'
            self.show_user_table()
    
    def on_products_toggle(self, instance):
        """Handle products table toggle button"""
        if instance.state == 'down':
            self.ids.user_togle.state = 'normal'
            self.show_products_table()
    
    def show_user_table(self):
        """Display user management table"""
        # Switch to the user content screen
        self.ids.scrn_mngr.current = 'scrn_content'
        
        # Get just the scr_contents area and clear it
        content = self.ids.scr_contents
        content.clear_widgets()
        
        users = self.get_user()
        usertable = DataTable(table=users)
        content.add_widget(usertable)
        self.current_table = 'users'
    
    def show_products_table(self):
        """Display products management table"""
        # Switch to the products content screen
        self.ids.scrn_mngr.current = 'scrn_productcontent'
        
        # Get the product content screen and clear it
        product_content = self.ids.product_scr_contents
        product_content.clear_widgets()
        
        products = self.get_product()
        productstable = DataTable(table=products)
        product_content.add_widget(productstable)
        self.current_table = 'products'
    
    def add_user_fields(self):
        # Get the ops_field widget to add input fields to
        target = self.ids.ops_field
        target.clear_widgets()
        
        crud_first=TextInput(hint_text="First Name")
        crud_last=TextInput(hint_text="Last Name")
        crud_user=TextInput(hint_text="User Name")
        crud_pass=TextInput(hint_text="Password")
        crud_designation=Spinner(text="Select Designation", values=["Admin", "Cashier", "Manager"])
        crud_submit = Button(text="Add", size_hint_x=None, width=100, 
                           on_release=lambda x: self.add_user(crud_first.text, crud_last.text, 
                                                             crud_user.text, crud_pass.text, 
                                                             crud_designation.text))

        target.add_widget(crud_first)
        target.add_widget(crud_last)    
        target.add_widget(crud_user)
        target.add_widget(crud_pass)
        target.add_widget(crud_designation)
        target.add_widget(crud_submit)
    
    def add_user(self, first_name, last_name, user_name, password, designation):
        """Add a new user to the database and refresh the table"""
        content = self.ids.scr_contents
        content.clear_widgets()
        
        # Add user to database
        self.add_user_to_db({
            "first_name": first_name,
            "last_name": last_name,
            "user_name": user_name,
            "password": password,
            "designation": designation,
            "date_created": datetime.now()
        })
        
        # Refresh the table
        users = self.get_user()
        userstable = DataTable(table=users)
        content.add_widget(userstable)
        
        # Clear the input fields
        self.ids.ops_field.clear_widgets()
    
    def add_user_to_db(self, user_data):
        """Add a new user to the MongoDB database"""
        try:
            # MongoDB connection
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            users_collection = db['users']
            
            # Insert the new user
            users_collection.insert_one(user_data)
            print(f"Added new user: {user_data['user_name']}")
            
        except Exception as e:
            print(f"Error adding user to database: {e}")
    
    def remove_user_fields(self):
        """Show user removal interface"""
        # Get the ops_field widget to add input fields to
        target = self.ids.ops_field
        target.clear_widgets()
        
        # Create a spinner with all current usernames
        usernames = self.get_all_usernames()
        user_spinner = Spinner(
            text="Select User to Remove",
            values=usernames,
            size_hint_x=0.7
        )
        
        # Create a remove button
        remove_btn = Button(
            text="Remove Selected User",
            size_hint_x=0.3,
            background_color=(0.8, 0.2, 0.2, 1),
            on_release=lambda x: self.remove_user_from_db(user_spinner.text)
        )
        
        # Add widgets to the target
        target.add_widget(user_spinner)
        target.add_widget(remove_btn)
    
    def get_all_usernames(self):
        """Get a list of all usernames from the database"""
        try:
            # MongoDB connection
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            users_collection = db['users']
            
            # Get all usernames
            usernames = []
            for user in users_collection.find({}, {"user_name": 1}):
                usernames.append(user["user_name"])
            
            return usernames
        except Exception as e:
            print(f"Error getting usernames: {e}")
            return ["No users found"]
    
    def remove_user_from_db(self, username):
        """Remove a user from the database by username"""
        if username == "Select User to Remove" or not username:
            return
        
        try:
            # MongoDB connection
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            users_collection = db['users']
            
            # Find and delete the user
            result = users_collection.delete_one({"user_name": username})
            
            if result.deleted_count > 0:
                print(f"User '{username}' removed successfully")
                # Refresh the table
                content = self.ids.scr_contents
                content.clear_widgets()
                users = self.get_user()
                userstable = DataTable(table=users)
                content.add_widget(userstable)
                # Clear the input fields
                self.ids.ops_field.clear_widgets()
            else:
                print(f"User '{username}' not found")
                
        except Exception as e:
            print(f"Error removing user from database: {e}")
    
    def update_user_fields(self):
        """Show user update interface"""
        # First step - select a user to update
        target = self.ids.ops_field
        target.clear_widgets()
        
        # Create a spinner with all current usernames
        usernames = self.get_all_usernames()
        user_spinner = Spinner(
            text="Select User to Update",
            values=usernames,
            size_hint_x=0.7
        )
        
        # Create a select button
        select_btn = Button(
            text="Edit Selected User",
            size_hint_x=0.3,
            background_color=(0.4, 0.5, 0.8, 1),
            on_release=lambda x: self.show_user_details_for_update(user_spinner.text)
        )
        
        # Add widgets to the target
        target.add_widget(user_spinner)
        target.add_widget(select_btn)
    
    def show_user_details_for_update(self, username):
        """Show the selected user details for editing"""
        if username == "Select User to Update" or not username:
            return
            
        # Get the user details from database
        user_data = self.get_user_by_username(username)
        if not user_data:
            print(f"User '{username}' not found")
            return
            
        # Get the ops_field widget to add input fields to
        target = self.ids.ops_field
        target.clear_widgets()
        
        # Create input fields with current values
        crud_first = TextInput(hint_text="First Name", text=user_data.get("first_name", ""))
        crud_last = TextInput(hint_text="Last Name", text=user_data.get("last_name", ""))
        crud_pass = TextInput(hint_text="Password", text=user_data.get("password", ""))
        
        # Create spinner for designation with current value selected
        current_designation = user_data.get("designation", "")
        crud_designation = Spinner(
            text=current_designation.capitalize() if current_designation else "Select Designation",
            values=["Admin", "Cashier", "Manager"]
        )
        
        # Create update button
        update_btn = Button(
            text="Update",
            size_hint_x=None,
            width=100,
            background_color=(0.4, 0.6, 0.8, 1),
            on_release=lambda x: self.update_user_in_db(
                username,
                crud_first.text,
                crud_last.text,
                crud_pass.text,
                crud_designation.text
            )
        )
        
        # Add widgets to the target
        target.add_widget(crud_first)
        target.add_widget(crud_last)
        target.add_widget(crud_pass)
        target.add_widget(crud_designation)
        target.add_widget(update_btn)
    
    def get_user_by_username(self, username):
        """Get a user document by username from the database"""
        try:
            # MongoDB connection
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            users_collection = db['users']
            
            # Find the user
            user = users_collection.find_one({"user_name": username})
            return user
            
        except Exception as e:
            print(f"Error finding user: {e}")
            return None
    
    def update_user_in_db(self, username, first_name, last_name, password, designation):
        """Update a user in the database"""
        if not username:
            return
            
        try:
            # MongoDB connection
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            users_collection = db['users']
            
            # Create update document
            update_data = {
                "$set": {
                    "first_name": first_name,
                    "last_name": last_name,
                    "password": password,
                    "designation": designation.lower()  # Store in lowercase for consistency
                }
            }
            
            # Find and update the user
            result = users_collection.update_one({"user_name": username}, update_data)
            
            if result.modified_count > 0:
                print(f"User '{username}' updated successfully")
            else:
                print(f"No changes made to user '{username}'")
                
            # Refresh the table
            content = self.ids.scr_contents
            content.clear_widgets()
            users = self.get_user()
            userstable = DataTable(table=users)
            content.add_widget(userstable)
            
            # Clear the input fields
            self.ids.ops_field.clear_widgets()
                
        except Exception as e:
            print(f"Error updating user in database: {e}")



    def get_user(self):
        """Load and organize user data from database"""
        
        # Initialize empty lists
        first_names = []
        last_names = []
        user_names = []
        passwords = []
        designations = []
        
        # MongoDB connection
        client = MongoClient('mongodb://localhost:27017/')
        db = client['silverpos']
        users_collection = db['users']
        
        # Load data from MongoDB into lists
        for user in users_collection.find():
            first_names.append(user['first_name'])
            last_names.append(user['last_name'])
            user_names.append(user['user_name'])
            passwords.append(user['password'])
            designations.append(user['designation'])
        
        # Create the complete table structure with proper order
        stb = OrderedDict()
        stb['first_names'] = OrderedDict()
        stb['last_names'] = OrderedDict()
        stb['user_names'] = OrderedDict()
        stb['passwords'] = OrderedDict()
        stb['designations'] = OrderedDict()
        
        # Populate each category with indexed data
        user_length = len(user_names)
        idx = 0
        while idx < user_length:
            stb['first_names'][idx] = first_names[idx]
            stb['last_names'][idx] = last_names[idx]
            stb['user_names'][idx] = user_names[idx]
            stb['passwords'][idx] = passwords[idx]
            stb['designations'][idx] = designations[idx]
            idx += 1
        
        print(stb)
        return stb

    def get_product(self):
        """Load and organize product data from database"""
        # Initialize empty lists
        product_names = []
        product_code = []
        product_weight = []
        in_stock = []      # Changed from 'inventory'
        sold = []
        price = []
        last_purchase = []  # Changed from 'lastpurchase'
        
        # MongoDB connection
        client = MongoClient('mongodb://localhost:27017/')
        db = client['silverpos']
        products_collection = db['stocks']  # Changed from 'stock' to 'stocks'
        
        # Load data from database into lists
        for product in products_collection.find():
            product_names.append(product['product_name'])    # Changed from 'name'
            product_code.append(product['product_code'])     # Changed from 'code'
            product_weight.append(product['product_weight']) # Changed from 'weight'
            in_stock.append(product['in_stock'])             # Changed from 'inventory'
            sold.append(product['sold'])
            # ensure price is present and non-zero; if missing, fill with default and persist
            p = product.get('price', None)
            try:
                if p is None or float(p) == 0.0:
                    p = 9.99
                    # persist back to DB so subsequent reads are consistent
                    try:
                        products_collection.update_one({"_id": product.get("_id")}, {"$set": {"price": p}})
                    except Exception:
                        pass
                else:
                    p = float(p)
            except Exception:
                p = 9.99
            price.append(p)
            last_purchase.append(product['last_purchase'])   # Changed from 'lastpurchase'

        # Create the complete table structure
        _stocks = OrderedDict()
        _stocks['product_name'] = OrderedDict()   # Changed from 'product_names'
        _stocks['product_code'] = OrderedDict()
        _stocks['product_weight'] = OrderedDict()
        _stocks['in_stock'] = OrderedDict()       # Changed from 'inventory'
        _stocks['sold'] = OrderedDict()
        _stocks['price'] = OrderedDict()
        _stocks['last_purchase'] = OrderedDict()  # Changed from 'lastpurchase'

        # Populate each category with indexed data
        product_length = len(product_names)
        idx = 0
        while idx < product_length:
            _stocks['product_name'][idx] = product_names[idx]
            _stocks['product_code'][idx] = product_code[idx]
            _stocks['product_weight'][idx] = product_weight[idx]
            _stocks['in_stock'][idx] = in_stock[idx]
            _stocks['sold'][idx] = sold[idx]
            _stocks['price'][idx] = price[idx]
            _stocks['last_purchase'][idx] = last_purchase[idx]
            idx += 1

        print(_stocks)
        return _stocks
    
    def open_file_dropdown(self, widget):
        """Open the file dropdown menu"""
        self.file_dropdown.open(widget)

    def logout(self):
        """Logout from admin: clear sign-in credentials/messages and switch to Sign-In screen.

        This mirrors the operator logout behavior: clears username/password/info fields
        on the SignInScreen and switches the ScreenManager to the sign-in screen.
        """
        # try to switch via App root ScreenManager
        try:
            from kivy.app import App
            app_root = App.get_running_app().root
        except Exception as e:
            app_root = None
            print(f"AdminScreen.logout: cannot get App root: {e}")

        switched = False
        try:
            if app_root and hasattr(app_root, 'ids') and 'scrn_mngr_main' in app_root.ids:
                sm = app_root.ids.scrn_mngr_main
                try:
                    sm.current = 'screensi'
                    switched = True
                except Exception:
                    pass
        except Exception:
            pass

        # fallback: if this widget is within a Screen with a manager
        if not switched:
            try:
                parent = getattr(self, 'parent', None)
                while parent is not None:
                    if hasattr(parent, 'manager') and parent.manager:
                        parent.manager.current = 'screensi'
                        switched = True
                        break
                    parent = getattr(parent, 'parent', None)
            except Exception:
                pass

        # clear sign-in fields/messages so credentials are not visible
        try:
            si_widget = None
            if app_root and hasattr(app_root, 'ids') and 'scrn_mngr_main' in app_root.ids:
                sm = app_root.ids.scrn_mngr_main
                try:
                    si_screen = sm.get_screen('screensi')
                except Exception:
                    si_screen = None
                if si_screen:
                    for c in si_screen.children:
                        if hasattr(c, 'ids') and 'user_field' in c.ids:
                            si_widget = c
                            break
            if si_widget is None:
                # try parent chain search
                parent = getattr(self, 'parent', None)
                while parent is not None:
                    if hasattr(parent, 'ids') and 'user_field' in parent.ids:
                        si_widget = parent
                        break
                    parent = getattr(parent, 'parent', None)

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
            print(f"AdminScreen.logout: error clearing sign-in fields: {e}")

    def write_products_cache(self, path=None):
        """Write a simple JSON cache of products for other processes (operator) to read.

        The JSON will be written to <workspace>/data/products_cache.json by default
        and will contain a list of product dicts with keys: product_code, product_name,
        price, product_weight, in_stock, sold, last_purchase.
        """
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            products_collection = db['stocks']
            cursor = products_collection.find({})
        except Exception as e:
            # if DB not reachable, skip
            print(f"write_products_cache: DB error: {e}")
            return

        out = []
        for p in cursor:
            out.append({
                'product_code': str(p.get('product_code','')),
                'product_name': p.get('product_name',''),
                'price': float(p.get('price') or 0.0),
                'product_weight': p.get('product_weight',''),
                'in_stock': int(p.get('in_stock') or 0),
                'sold': int(p.get('sold') or 0),
                'last_purchase': p.get('last_purchase','')
            })

        # prepare path
        if path is None:
            base = Path(os.getcwd())
            data_dir = base / 'data'
            data_dir.mkdir(parents=True, exist_ok=True)
            path = data_dir / 'products_cache.json'
        else:
            path = Path(path)
            path.parent.mkdir(parents=True, exist_ok=True)

        try:
            with open(path, 'w', encoding='utf-8') as f:
                json.dump(out, f, ensure_ascii=False, indent=2)
            print(f"Wrote products cache to {path}")
        except Exception as e:
            print(f"write_products_cache: write error: {e}")
    
    def add_product_fields(self):
        """Add input fields for creating a new product"""
        # Get the ops_field widget to add input fields to
        target = self.ids.product_ops_field
        target.clear_widgets()
        
        crud_name = TextInput(hint_text="Product Name")
        crud_code = TextInput(hint_text="Product Code")
        crud_weight = TextInput(hint_text="Product Weight (e.g., 500g, 1kg)")
        crud_stock = TextInput(hint_text="Initial Stock", input_filter="int")
        crud_price = TextInput(hint_text="Price (e.g., 12.99)", input_filter="float")
        crud_submit = Button(text="Add", size_hint_x=None, width=100, 
                           on_release=lambda x: self.add_product(
                               crud_name.text, crud_code.text, 
                               crud_weight.text, crud_stock.text, crud_price.text))

        target.add_widget(crud_name)
        target.add_widget(crud_code)    
        target.add_widget(crud_weight)
        target.add_widget(crud_stock)
        target.add_widget(crud_price)
        target.add_widget(crud_submit)
    
    def add_product(self, product_name, product_code, product_weight, in_stock, price=0):
        """Add a new product to the database and refresh the table"""
        try:
            in_stock = int(in_stock) if in_stock else 0
        except ValueError:
            in_stock = 0
            
        content = self.ids.product_scr_contents
        content.clear_widgets()
        
        # Add product to database (price saved as float)
        try:
            price_val = float(price) if str(price).strip() else 0.0
        except Exception:
            price_val = 0.0
        self.add_product_to_db({
            "product_name": product_name,
            "product_code": product_code,
            "product_weight": product_weight,
            "in_stock": in_stock,
            "sold": 0,
            "price": price_val,
            "last_purchase": datetime.now().strftime("%Y-%m-%d")
        })
        
        # Refresh the table
        products = self.get_product()
        productstable = DataTable(table=products)
        content.add_widget(productstable)
        
        # Clear the input fields
        self.ids.product_ops_field.clear_widgets()
    
    def add_product_to_db(self, product_data):
        """Add a new product to the MongoDB database"""
        try:
            # MongoDB connection
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            stocks_collection = db['stocks']
            
            # Insert the new product
            stocks_collection.insert_one(product_data)
            print(f"Added new product: {product_data['product_name']}")

            # update local JSON cache for operator to consume
            try:
                self.write_products_cache()
            except Exception:
                pass
            
        except Exception as e:
            print(f"Error adding product to database: {e}")
    
    def change_screen(self, instance):
        """Change the screen based on toggle button state"""
        # Check instance's ID property (available as a property, not attribute)
        if instance.text == "Manage User":
            self.ids.scrn_mngr.current = 'scrn_content'
            self.show_user_table()
        elif instance.text == "Manage Products":
            self.ids.scrn_mngr.current = 'scrn_productcontent'
            self.show_products_table()
        elif instance.text == "Product Analysis":
            self.ids.scrn_mngr.current = 'scrn_analysis'
            # clear analysis content when switched to it
            if hasattr(self.ids, 'analysis_content'):
                try:
                    self.ids.analysis_content.clear_widgets()
                except Exception:
                    pass

    def open_product_selector(self):
        """Display a scrollable list of products (code | name) in the analysis area."""
        # ensure analysis screen is visible
        self.ids.scrn_mngr.current = 'scrn_analysis'

        # target content area
        try:
            content = self.ids.analysis_content
        except Exception:
            print('analysis_content not found in kv')
            return

        content.clear_widgets()

        # build scrollable list
        scroll = ScrollView(size_hint=(1, 1))
        grid = GridLayout(cols=1, spacing=6, size_hint_y=None, padding=6)
        grid.bind(minimum_height=grid.setter('height'))

        # fetch products
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            products_collection = db['stocks']
            cursor = products_collection.find({}, {"product_code": 1, "product_name": 1})
        except Exception as e:
            print(f"Error fetching products: {e}")
            cursor = []

        # selection state
        self._last_selected_btn = None
        self.selected_product_code = None

        for prod in cursor:
            code = str(prod.get('product_code', ''))
            name = str(prod.get('product_name', ''))
            btn = Button(text=f"{code} | {name}", size_hint_y=None, height=40, halign='center')
            # capture btn and code in callback
            btn.bind(on_release=lambda inst, c=code: self._select_product_row(inst, c))
            grid.add_widget(btn)

        scroll.add_widget(grid)
        content.add_widget(scroll)

        # bottom confirm area
        from kivy.uix.boxlayout import BoxLayout as _Box
        bl = _Box(size_hint_y=None, height=40)
        confirm = Button(text='Confirm Selection', size_hint_x=1, background_color=(0.2,0.6,0.6,1), on_release=lambda x: self._confirm_product_selection())
        bl.add_widget(confirm)
        content.add_widget(bl)

    def view_stats(self, product_code):
        """Try to build a per-day sales series for the selected product from the
        `sales` collection in MongoDB. If sales documents are not present, fall
        back to the sample CSV behavior used previously.

        Expected sales document shape in MongoDB:
            {"product_code": "P001", "date": "2025-10-25", "sold": 3}

        The method will aggregate the last 30 days (or available days) and
        provide `days` (1..N) and `solds` arrays to BarChart.
        """
        # attempt to read real sales data from MongoDB
        days = []
        solds = []
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            sales_col = db.get_collection('sales')

            # check if there are any sales for this product
            sample = sales_col.find_one({"product_code": product_code})
            if sample:
                # aggregate sold per day (assume 'date' stored as ISO string YYYY-MM-DD or a date object)
                pipeline = [
                    {"$match": {"product_code": product_code}},
                    {"$project": {"sold": 1, "date": {"$substr": ["$date", 0, 10]}}},
                    {"$group": {"_id": "$date", "total_sold": {"$sum": "$sold"}}},
                    {"$sort": {"_id": 1}}
                ]
                try:
                    agg = list(sales_col.aggregate(pipeline))
                except Exception:
                    # If date is stored as a Date type, use a different pipeline
                    pipeline_dt = [
                        {"$match": {"product_code": product_code}},
                        {"$group": {"_id": {"$dateToString": {"format": "%Y-%m-%d", "date": "$date"}}, "total_sold": {"$sum": "$sold"}}},
                        {"$sort": {"_id": 1}}
                    ]
                    agg = list(sales_col.aggregate(pipeline_dt))

                # convert aggregated results to day indices (1..N) and totals
                # we'll map each unique date to a sequential day index for plotting
                if agg:
                    agg_dates = [r['_id'] for r in agg]
                    # create mapping date -> day index
                    date_to_idx = {d: i+1 for i, d in enumerate(agg_dates)}
                    days = [date_to_idx[r['_id']] for r in agg]
                    solds = [int(r['total_sold']) for r in agg]
        except Exception as e:
            print(f"Error reading sales collection: {e}")

        # if no DB sales found, fall back to CSV sample as before
        if not days:
            # create sample CSV in workspace if missing
            csv_path = os.path.join(os.getcwd(), 'sample_sales.csv')
            # get first 5 product codes from DB if available
            try:
                client = MongoClient('mongodb://localhost:27017/')
                db = client['silverpos']
                products_collection = db['stocks']
                codes_cursor = products_collection.find({}, {"product_code": 1}).limit(5)
                codes = [str(d.get('product_code','')) for d in codes_cursor]
            except Exception:
                codes = []

            if not codes:
                codes = [f'P{i:03d}' for i in range(1,6)]

            try:
                with open(csv_path, 'w', newline='', encoding='utf-8') as f:
                    writer = csv.writer(f)
                    writer.writerow(['product_code','day','sold'])
                    for code in codes:
                        for day in range(1,31):
                            sold = random.randint(0,50)
                            writer.writerow([code, day, sold])
            except Exception as e:
                print(f"Error creating sample CSV: {e}")
                return

            try:
                with open(csv_path, 'r', encoding='utf-8') as f:
                    reader = csv.DictReader(f)
                    for row in reader:
                        if str(row['product_code']) == str(product_code):
                            days.append(int(row['day']))
                            solds.append(int(row['sold']))
            except Exception as e:
                print(f"Error reading CSV: {e}")
                return

        if not days:
            print('No sales data available for selected product')
            return

        # create and display a Kivy bar chart widget
        try:
            content = self.ids.analysis_content
            content.clear_widgets()
            chart = BarChart(days, solds, title=f'Product {product_code} - Sold by Day', x_label='day', y_label='Total Purchases')
            chart.size_hint = (1, None)
            try:
                chart.height = dp(360)
            except Exception:
                chart.height = 360
            content.add_widget(chart)
        except Exception as e:
            print(f"Error displaying chart widget: {e}")

    def _select_product_row(self, btn, code):
        """Handle product row selection and visual highlight"""
        # reset previous
        try:
            if self._last_selected_btn and self._last_selected_btn is not btn:
                self._last_selected_btn.background_color = (1,1,1,1)
        except Exception:
            pass
        # highlight current
        btn.background_color = (0.2,0.5,0.7,1)
        self._last_selected_btn = btn
        self.selected_product_code = code
        print(f"Selected product: {code}")

    def _confirm_product_selection(self):
        """Called when user confirms the selected product"""
        if not getattr(self, 'selected_product_code', None):
            print('No product selected')
            return
        code = self.selected_product_code
        print(f"Confirmed product: {code}")
        # Replace analysis content with a View Stats button and chart placeholder
        try:
            content = self.ids.analysis_content
        except Exception:
            print('analysis_content not found')
            return

        content.clear_widgets()

        # Add View Stats button
        from kivy.uix.boxlayout import BoxLayout as _Box
        bl = _Box(orientation='vertical')
        btn = Button(text='View Stats', size_hint_y=None, height=40, background_color=(0.2,0.6,0.6,1),
                     on_release=lambda x: self.view_stats(code))
        bl.add_widget(btn)

        # Placeholder: the chart widget will be added when View Stats is clicked

        content.add_widget(bl)



    def remove_product_fields(self):
        """Show product removal interface"""
        target = self.ids.product_ops_field
        target.clear_widgets()
        product_codes = self.get_all_product_codes()
        product_spinner = Spinner(
            text="Select Product to Remove",
            values=product_codes,
            size_hint_x=0.7
        )
        remove_btn = Button(
            text="Remove Selected Product",
            size_hint_x=0.3,
            background_color=(0.8, 0.2, 0.2, 1),
            on_release=lambda x: self.remove_product_from_db(product_spinner.text)
        )
        target.add_widget(product_spinner)
        target.add_widget(remove_btn)

    def get_all_product_codes(self):
        """Get a list of all product codes from the database"""
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            products_collection = db['stocks']
            codes = []
            for product in products_collection.find({}, {"product_code": 1}):
                codes.append(product["product_code"])
            return codes
        except Exception as e:
            print(f"Error getting product codes: {e}")
            return ["No products found"]

    def remove_product_from_db(self, product_code):
        """Remove a product from the database by product_code"""
        if product_code == "Select Product to Remove" or not product_code:
            return
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            products_collection = db['stocks']
            result = products_collection.delete_one({"product_code": product_code})
            if result.deleted_count > 0:
                print(f"Product '{product_code}' removed successfully")
                content = self.ids.product_scr_contents
                content.clear_widgets()
                products = self.get_product()
                productstable = DataTable(table=products)
                content.add_widget(productstable)
                self.ids.product_ops_field.clear_widgets()
                try:
                    self.write_products_cache()
                except Exception:
                    pass
            else:
                print(f"Product '{product_code}' not found")
        except Exception as e:
            print(f"Error removing product from database: {e}")

    def update_product_fields(self):
        """Show product update interface"""
        target = self.ids.product_ops_field
        target.clear_widgets()
        product_codes = self.get_all_product_codes()
        product_spinner = Spinner(
            text="Select Product to Update",
            values=product_codes,
            size_hint_x=0.7
        )
        select_btn = Button(
            text="Edit Selected Product",
            size_hint_x=0.3,
            background_color=(0.4, 0.5, 0.8, 1),
            on_release=lambda x: self.show_product_details_for_update(product_spinner.text)
        )
        target.add_widget(product_spinner)
        target.add_widget(select_btn)

    def show_product_details_for_update(self, product_code):
        """Show the selected product details for editing"""
        if product_code == "Select Product to Update" or not product_code:
            return
        product_data = self.get_product_by_code(product_code)
        if not product_data:
            print(f"Product '{product_code}' not found")
            return
        target = self.ids.product_ops_field
        target.clear_widgets()
        crud_name = TextInput(hint_text="Product Name", text=product_data.get("product_name", ""))
        crud_weight = TextInput(hint_text="Product Weight", text=product_data.get("product_weight", ""))
        # Add fields for stock and sold so user can edit inventory numbers
        crud_stock = TextInput(hint_text="Stock", text=str(product_data.get("in_stock", "")), input_filter="int")
        crud_sold = TextInput(hint_text="Sold", text=str(product_data.get("sold", "")), input_filter="int")
        # New fields: price (float) and last_purchase (date string)
        crud_price = TextInput(hint_text="Price", text=str(product_data.get("price", "")), input_filter="float")
        crud_last_purchase = TextInput(hint_text="Last Purchase (YYYY-MM-DD)", text=product_data.get("last_purchase", ""))
        update_btn = Button(
            text="Update",
            size_hint_x=None,
            width=100,
            background_color=(0.4, 0.6, 0.8, 1),
            on_release=lambda x: self.update_product_in_db(
                product_code,
                crud_name.text,
                crud_weight.text,
                crud_stock.text,
                crud_sold.text,
                crud_price.text,
                crud_last_purchase.text
            )
        )
        target.add_widget(crud_name)
        target.add_widget(crud_weight)
        target.add_widget(crud_stock)
        target.add_widget(crud_sold)
        target.add_widget(crud_price)
        target.add_widget(crud_last_purchase)
        target.add_widget(update_btn)

    def get_product_by_code(self, product_code):
        """Get a product document by product_code from the database"""
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            products_collection = db['stocks']
            product = products_collection.find_one({"product_code": product_code})
            return product
        except Exception as e:
            print(f"Error finding product: {e}")
            return None

    def update_product_in_db(self, product_code, product_name, product_weight, in_stock, sold, price, last_purchase):
        """Update a product in the database (including stock, sold, price and last_purchase fields)"""
        # normalize product_code
        product_code = str(product_code).strip() if product_code is not None else ''
        if not product_code:
            print('update_product_in_db: no product_code provided')
            return
        try:
            in_stock = int(in_stock) if str(in_stock).strip() else 0
        except ValueError:
            in_stock = 0
        try:
            sold = int(sold) if str(sold).strip() else 0
        except ValueError:
            sold = 0
        try:
            # price may be float-like
            price = float(price) if str(price).strip() else 0.0
        except Exception:
            price = 0.0
        # last_purchase left as string; user should provide YYYY-MM-DD or leave blank
        last_purchase = last_purchase.strip() if isinstance(last_purchase, str) else ''
        try:
            client = MongoClient('mongodb://localhost:27017/')
            db = client['silverpos']
            products_collection = db['stocks']

            update_data = {
                "$set": {
                    "product_name": product_name,
                    "product_weight": product_weight,
                    "in_stock": in_stock,
                    "sold": sold,
                    "price": price,
                    "last_purchase": last_purchase
                }
            }

            # debug log incoming values
            print("update_product_in_db: updating", product_code, update_data["$set"])

            result = products_collection.update_one({"product_code": product_code}, update_data)

            # consider matched_count as success even when nothing changed
            if result.matched_count > 0:
                print(f"Product '{product_code}' update applied (matched_count={result.matched_count}, modified_count={result.modified_count})")
            else:
                print(f"Product '{product_code}' not found (matched_count=0)")

            # refresh product table UI
            try:
                content = self.ids.product_scr_contents
                content.clear_widgets()
                products = self.get_product()
                productstable = DataTable(table=products)
                content.add_widget(productstable)
                self.ids.product_ops_field.clear_widgets()
                try:
                    self.write_products_cache()
                except Exception:
                    pass
            except Exception as ui_e:
                print(f"Error refreshing product table UI: {ui_e}")

        except Exception as e:
            print(f"Error updating product in database: {e}")


class BarChart(Widget):
    """Simple bar chart widget that draws bars for (days, values) with title and axis labels."""
    def __init__(self, days, values, title=None, x_label='day', y_label='Total Purchases', **kwargs):
        super().__init__(**kwargs)
        self.days = days
        self.values = values
        self.title = title or ''
        self.x_label = x_label
        self.y_label = y_label
        # minimal padding
        self.bind(pos=self._redraw, size=self._redraw)

    def _draw_text(self, text, x, y, font_size=14):
        # draw text; support bold by overdrawing with offsets for thicker appearance
        lbl = CoreLabel(text=str(text), font_size=font_size)
        lbl.refresh()
        tex = lbl.texture
        # default single draw
        Rectangle(texture=tex, pos=(x, y), size=tex.size)

    def _draw_text_bold(self, text, x, y, font_size=14):
        lbl = CoreLabel(text=str(text), font_size=font_size)
        lbl.refresh()
        tex = lbl.texture
        # draw multiple times with tiny offsets to simulate bold
        offsets = [(-1,0),(0,0),(1,0),(0,1),(0,-1)]
        for ox, oy in offsets:
            Rectangle(texture=tex, pos=(x+ox, y+oy), size=tex.size)

    def _redraw(self, *args):
        self.canvas.clear()
        if not self.days or not self.values:
            return
        w, h = self.width, self.height
        padding = dp(20)
        chart_w = max(w - padding*2, dp(10))
        chart_h = max(h - padding*2 - dp(20), dp(10))
        max_val = max(self.values) if self.values else 1
        n = len(self.values)
        bar_w = chart_w / max(n, 1)

        with self.canvas:
            # background
            Color(0.95, 0.95, 0.95, 1)
            Rectangle(pos=self.pos, size=self.size)

        # draw title (centered at top) — measure first and reserve space so it won't be clipped
        title_tex = None
        title_h = dp(0)
        if self.title:
            title_space_w = max(w - padding*2, dp(10))
            lbl = CoreLabel(text=self.title, font_size=18, halign='center', valign='middle', text_size=(title_space_w, None))
            lbl.refresh()
            title_tex = lbl.texture
            title_h = title_tex.size[1] + dp(6)

        # recompute chart height reserving space for title (if any)
        chart_h = max(h - padding*2 - title_h - dp(8), dp(10))

        # draw title now that we measured sizes
        if title_tex:
            tx = self.x + (w - title_tex.width) / 2
            ty = self.y + padding + chart_h + dp(4)
            with self.canvas:
                for ox, oy in [(-1,0),(0,0),(1,0),(0,1),(0,-1)]:
                    Rectangle(texture=title_tex, pos=(tx+ox, ty+oy), size=title_tex.size)

        # draw bars and axis in separate canvas block
        with self.canvas:
            # draw bars
            for i, val in enumerate(self.values):
                # bar height proportional
                h_val = (val / max_val) * (chart_h)
                x = self.x + padding + i * bar_w + dp(4)
                y = self.y + padding
                bw = max(bar_w - dp(8), dp(2))
                Color(0.06, 0.45, 0.45, 1)
                Rectangle(pos=(x, y), size=(bw, h_val))

            # axes lines
            Color(0, 0, 0, 0.6)
            Line(points=[self.x + padding, self.y + padding, self.x + padding, self.y + padding + chart_h], width=1)
            Line(points=[self.x + padding, self.y + padding, self.x + padding + chart_w, self.y + padding], width=1)

        # draw y-axis label vertically on the left (stacked characters) — bold
        vlabel = '\n'.join(list(self.y_label))
        lbl = CoreLabel(text=vlabel, font_size=12)
        lbl.refresh()
        tex = lbl.texture
        lx = self.x + dp(2)
        ly = self.y + padding + (chart_h - tex.height) / 2
        with self.canvas:
            for ox, oy in [(-1,0),(0,0),(1,0)]:
                Rectangle(texture=tex, pos=(lx+ox, ly+oy), size=tex.size)

        # draw x-axis label centered below — bold
        lblx = CoreLabel(text=self.x_label, font_size=12)
        lblx.refresh()
        texx = lblx.texture
        xx = self.x + (w - texx.width) / 2
        xy = self.y + dp(4)
        with self.canvas:
            for ox, oy in [(-1,0),(0,0),(1,0)]:
                Rectangle(texture=texx, pos=(xx+ox, xy+oy), size=texx.size)


class AdminApp(App):
    title = "Admin Screen"

    def build(self):
        return AdminScreen()

if __name__ == '__main__':
    aa = AdminApp()
    aa.run()