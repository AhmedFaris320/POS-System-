from kivy.app import App
from kivy.uix.boxlayout import BoxLayout
from kivy.uix.recycleview import RecycleView
from kivy.uix.recycleview.layout import LayoutSelectionBehavior
from kivy.uix.recyclegridlayout import RecycleGridLayout
from kivy.uix.label import Label
from kivy.lang import Builder
from kivy.properties import ListProperty, NumericProperty, ColorProperty
from kivy.clock import Clock
from kivy.graphics import Color, Rectangle

from pymongo import MongoClient
from collections import OrderedDict

# Create a custom Label class with background color
class CellLabel(Label):
    bg_color = ColorProperty([1, 1, 1, 1])
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        with self.canvas.before:
            self.bg_rect_color = Color(rgba=self.bg_color)
            self.bg_rect = Rectangle(pos=self.pos, size=self.size)
        self.bind(pos=self.update_rect, size=self.update_rect, bg_color=self.update_color)
    
    def update_rect(self, *args):
        self.bg_rect.pos = self.pos
        self.bg_rect.size = self.size
    
    def update_color(self, *args):
        self.bg_rect_color.rgba = self.bg_color


class DataTable(BoxLayout):
    def __init__(self, table='', **kwargs):
        super().__init__(**kwargs)
        
        products = table
        col_titles = [k for k in products.keys()]
        rows_num = len(products[col_titles[0]])
        num_cols = len(col_titles)
        
        print(col_titles)
        print([rows_num])
        print(f"Creating table with {num_cols} columns")
        
        # Create RecycleView
        rv = RecycleView()
        
        # Create RecycleGridLayout with dynamic columns
        grid = RecycleGridLayout(
            cols=num_cols,
            default_size=(None, 50),
            default_size_hint=(1, None),
            size_hint_y=None,
            spacing=2
        )
        grid.bind(minimum_height=grid.setter('height'))
        
        rv.add_widget(grid)
        
        table_data = []
        
        # Add column headers with header color (dark blue)
        for t in col_titles:
            table_data.append({
                'text': str(t), 
                'size_hint_y': None, 
                'height': 50,
                'bg_color': (0.2, 0.4, 0.8, 1),  # Blue header
                'color': (1, 1, 1, 1)  # White text
            })
        
        # Add data rows with alternating colors
        for row_idx in range(rows_num):
            # Alternate between two colors for rows
            if row_idx % 2 == 0:
                row_color = (0.95, 0.95, 0.95, 1)  # Light gray
            else:
                row_color = (1, 1, 1, 1)  # White
            
            for col_title in col_titles:
                table_data.append({
                    'text': str(products[col_title][row_idx]), 
                    'size_hint_y': None, 
                    'height': 50,
                    'bg_color': row_color,
                    'color': (0, 0, 0, 1)  # Black text
                })
        
        rv.data = table_data
        rv.viewclass = CellLabel
        
        self.add_widget(rv)
        
        print(f"Table created successfully with {len(table_data)} cells")
#     def get_product(self):
#         """Load and organize product data from MongoDB"""
#         # MongoDB connection
#         client = MongoClient('mongodb://localhost:27017/')
#         db = client['silverpos']
#         products_collection = db['stocks']  # Changed from 'stock' to 'stocks'


#         # Initialize OrderedDict for storing product data
#         _stocks = OrderedDict()
        
#         # Initialize empty lists
#         product_names = []
#         product_code = []
#         product_weight = []
#         in_stock = []      # Changed from 'inventory'
#         sold = []
#         order = []
#         last_purchase = []  # Changed from 'lastpurchase'
        
#         # Load data from database into lists
#         for product in products_collection.find():
#             product_names.append(product['product_name'])    # Changed from 'name'
#             product_code.append(product['product_code'])     # Changed from 'code'
#             product_weight.append(product['product_weight']) # Changed from 'weight'
#             in_stock.append(product['in_stock'])             # Changed from 'inventory'
#             sold.append(product['sold'])
#             order.append(product['order'])
#             last_purchase.append(product['last_purchase'])   # Changed from 'lastpurchase'

#         # Build the _stocks dictionary with indexed structure
#         product_length = len(product_names)
#         idx = 0
#         while idx < product_length:
#             _stocks[idx] = product_names[idx]
#             idx += 1
        
#         # Create the complete table structure
#         _stocks = OrderedDict()
#         _stocks['last_purchase'] = OrderedDict()  # Changed from 'lastpurchase'
#         _stocks['order'] = OrderedDict()
#         _stocks['sold'] = OrderedDict()
#         _stocks['in_stock'] = OrderedDict()       # Changed from 'inventory'
#         _stocks['product_weight'] = OrderedDict()
#         _stocks['product_code'] = OrderedDict()
#         _stocks['product_name'] = OrderedDict()   # Changed from 'product_names'

#         # Populate each category with indexed data
#         idx = 0
#         while idx < product_length:
#             _stocks['last_purchase'][idx] = last_purchase[idx]
#             _stocks['order'][idx] = order[idx]
#             _stocks['sold'][idx] = sold[idx]
#             _stocks['in_stock'][idx] = in_stock[idx]
#             _stocks['product_weight'][idx] = product_weight[idx]
#             _stocks['product_code'][idx] = product_code[idx]
#             _stocks['product_name'][idx] = product_names[idx]
#             idx += 1

#         print(_stocks)
#         return _stocks
#     def load_data(self, data):
#         # Method to load data into the table
#         pass

#     def clear_data(self):
#         # Method to clear the table data
#         pass
# class DataTableApp(App):
#     def build(self):
#         return DataTable()
# if __name__ == '__main__':
#     DataTableApp().run()
