from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.lang import Builder

# import screen classes so Builder can resolve them in KV
from signin.signin import SignInScreen
from admin.admin import AdminScreen
from op.operater import OperaterScreen

Builder.load_file('main.kv')


class MainRoot(BoxLayout):
    pass


class MainApp(App):
    title = "POS Main"

    def build(self):
        return MainRoot()


if __name__ == '__main__':
    MainApp().run()
from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from admin.admin import AdminScreen
from op.operater import OperaterScreen
from signin.signin import SignInScreen


class MainWindow(BoxLayout):
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        # create instance widgets here (not at class scope) to avoid
        # creating UI widgets at import time which can cause duplicate
        # or shared-state widgets in Kivy. Instantiate in __init__ so
        # each MainWindow gets its own child widgets.
        admin_widget = AdminScreen()
        operator_widget = OperaterScreen()
        signin_widget = SignInScreen()

        # add the widgets to their screens defined in the KV rule
        # (do not clear the widget tree - clearing would remove the ScreenManager)
        try:
                # Only add if not already present
                if not any(isinstance(c, SignInScreen) for c in self.ids.screen_si.children):
                    self.ids.screen_si.add_widget(signin_widget)
                else:
                    print("MainWindow: SignInScreen already present; skipping add")

                if not any(type(c).__name__ == type(admin_widget).__name__ for c in self.ids.screen_ad.children):
                    self.ids.screen_ad.add_widget(admin_widget)
                else:
                    print("MainWindow: AdminScreen already present; skipping add")

                if not any(isinstance(c, OperaterScreen) for c in self.ids.screen_op.children):
                    self.ids.screen_op.add_widget(operator_widget)
                else:
                    print("MainWindow: OperaterScreen already present; skipping add")
                # Cleanup duplicates if any were added elsewhere: keep first instance only
                try:
                    # SignInScreen cleanup
                    si_children = [c for c in self.ids.screen_si.children if isinstance(c, SignInScreen)]
                    if len(si_children) > 1:
                        for c in si_children[1:]:
                            try:
                                self.ids.screen_si.remove_widget(c)
                            except Exception:
                                pass
                    # AdminScreen cleanup (by class-name match)
                    ad_children = [c for c in self.ids.screen_ad.children if type(c).__name__ == type(admin_widget).__name__]
                    if len(ad_children) > 1:
                        for c in ad_children[1:]:
                            try:
                                self.ids.screen_ad.remove_widget(c)
                            except Exception:
                                pass
                    # OperaterScreen cleanup
                    op_children = [c for c in self.ids.screen_op.children if isinstance(c, OperaterScreen)]
                    if len(op_children) > 1:
                        for c in op_children[1:]:
                            try:
                                self.ids.screen_op.remove_widget(c)
                            except Exception:
                                pass
                except Exception:
                    pass
        except Exception as e:
            # in case ids are not yet available, schedule adding after
            # the widget tree has been built
            from kivy.clock import Clock

            def _deferred_add(dt):
                try:
                        # Only add if not already present (deferred path)
                        if not any(isinstance(c, SignInScreen) for c in self.ids.screen_si.children):
                            self.ids.screen_si.add_widget(signin_widget)
                        else:
                            print("MainWindow (deferred): SignInScreen already present; skipping add")

                        if not any(type(c).__name__ == type(admin_widget).__name__ for c in self.ids.screen_ad.children):
                            self.ids.screen_ad.add_widget(admin_widget)
                        else:
                            print("MainWindow (deferred): AdminScreen already present; skipping add")

                        if not any(isinstance(c, OperaterScreen) for c in self.ids.screen_op.children):
                            self.ids.screen_op.add_widget(operator_widget)
                        else:
                            print("MainWindow (deferred): OperaterScreen already present; skipping add")
                        # deferred cleanup: ensure only one instance remains
                        try:
                            si_children = [c for c in self.ids.screen_si.children if isinstance(c, SignInScreen)]
                            if len(si_children) > 1:
                                for c in si_children[1:]:
                                    try:
                                        self.ids.screen_si.remove_widget(c)
                                    except Exception:
                                        pass
                            ad_children = [c for c in self.ids.screen_ad.children if type(c).__name__ == type(admin_widget).__name__]
                            if len(ad_children) > 1:
                                for c in ad_children[1:]:
                                    try:
                                        self.ids.screen_ad.remove_widget(c)
                                    except Exception:
                                        pass
                            op_children = [c for c in self.ids.screen_op.children if isinstance(c, OperaterScreen)]
                            if len(op_children) > 1:
                                for c in op_children[1:]:
                                    try:
                                        self.ids.screen_op.remove_widget(c)
                                    except Exception:
                                        pass
                        except Exception:
                            pass
                except Exception as ee:
                    print(f"MainWindow: deferred add failed: {ee}")

            Clock.schedule_once(_deferred_add, 0)

class MainApp(App):
    def build(self):
        return MainWindow()
    
if __name__ == '__main__':
    MainApp().run()
