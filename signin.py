"""Simple Kivy sign-in app entrypoint.

This module provides a minimal App and BoxLayout subclass for a
sign-in screen. It's intentionally small; add widgets in a `.kv`
file or extend `SignInScreen` in Python.
"""

try:
    from kivy.app import App
    from kivy.uix.boxlayout import BoxLayout
    from kivy.uix.behaviors import ButtonBehavior
    from pymongo import MongoClient
    from collections import OrderedDict
    from kivy.lang import Builder
    import hashlib
except Exception as e:
    raise ImportError(
        "Kivy is required to run this app. Install it with `pip install kivy`."
    ) from e

Builder.load_file('signin/signin.kv')
class SignInScreen(BoxLayout):
    """Container for sign-in widgets (defined in Python or a .kv file)."""
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # diagnostic: count instances to help detect duplicate instantiation
        try:
            SignInScreen._instances += 1
        except Exception:
            SignInScreen._instances = 1
        print(f"SignInScreen.__init__: instance #{SignInScreen._instances}, id={id(self)}")
    def validate_user(self):
        # normalize inputs
        user_field = self.ids.user_field
        password_field = self.ids.pswd_field
        info = self.ids.info
        uname = (user_field.text or '').strip()
        pword = (password_field.text or '').strip()

        if not uname or not pword:
            info.text = "[color=ff0000]Please enter username and password[/color]"
            return

        # debug
        try:
            print(f"SignInScreen.validate_user called: uname={uname!r}")
        except Exception:
            pass

        # lookup user document - support both 'user_name' and 'username' keys
        try:
            client = MongoClient("mongodb://localhost:27017/", serverSelectionTimeoutMS=2000)
            db = client.get_database('silverpos')
            users_collection = db.get_collection('users')
            user_doc = users_collection.find_one({"user_name": uname})
            if not user_doc:
                user_doc = users_collection.find_one({"username": uname})
        except Exception as e:
            print(f"SignInScreen: DB lookup error: {e}")
            user_doc = None

        if not user_doc:
            info.text = "[color=ff0000]Invalid username or password[/color]"
            return

        # verify password - accept either plain-text or sha256-hashed stored passwords
        stored = user_doc.get('password', '')
        pw_ok = False
        try:
            if stored == pword:
                pw_ok = True
            else:
                import hashlib as _hashlib
                if _hashlib.sha256(pword.encode()).hexdigest() == stored:
                    pw_ok = True
        except Exception:
            pw_ok = False

        if not pw_ok:
            info.text = "[color=ff0000]Invalid username or password[/color]"
            return

        # determine destination screen based on designation
        desig = str(user_doc.get('designation') or '').strip().lower()
        info.text = "[color=00ff00]Login Successful[/color]"
        dest = 'screenadmin' if 'admin' in desig or desig == 'administrator' else 'screen_op'

        # set operator header username (if operator widget is present)
        try:
            from kivy.app import App
            app_root = App.get_running_app().root
            op_screen = app_root.ids.get('screen_op')
            if op_screen:
                op_widget = None
                for c in op_screen.children:
                    # choose the first widget that looks like the OperaterScreen
                    if c.__class__.__name__ == 'OperaterScreen' or hasattr(c, 'logout'):
                        op_widget = c
                        break
                if op_widget:
                    try:
                        op_widget.ids.loggedin_user.text = uname
                    except Exception as e:
                        print(f"SignInScreen: could not set operator username: {e}")
        except Exception as e:
            print(f"SignInScreen: operator widget set failed: {e}")

        # attempt to switch the screen manager to destination
        try:
            mgr = self.parent.parent
            mgr.current = dest
        except Exception:
            try:
                from kivy.app import App
                app_root = App.get_running_app().root
                try:
                    app_root.ids.scrn_mngr_main.current = dest
                except Exception as e:
                    print(f"SignInScreen: failed to switch via app_root.ids.scrn_mngr_main: {e}")
            except Exception as e:
                print(f"SignInScreen: failed to switch screens: {e}")

class SignInApp(App):
    """Main application class."""

    title = "Sign In"

    def build(self):
        return SignInScreen()


if __name__ == '__main__':
    sa = SignInApp()
    sa.run()