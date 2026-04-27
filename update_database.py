"""Update MongoDB database with new field names to match the video"""

from pymongo import MongoClient

# Use fixed prices instead of random values
DEFAULT_PRICE = 9.99

# MongoDB connection
client = MongoClient('mongodb://localhost:27017/')
db = client['silverpos']

print("=== Updating Database Structure ===\n")

# 1. Update Users Collection
print("1. Updating users collection...")
users_collection = db['users']
users_collection.delete_many({})  # Clear old data

new_users = [
    {
        "user_name": "admin",  # Changed from 'username' to 'user_name'
        "password": "admin",
        "designation": "admin",  # Changed from 'role' to 'designation'
        "first_name": "Admin",
        "last_name": "User",
        "email": "admin@pos.com"
    },
    {
        "user_name": "operator",
        "password": "operator123",
        "designation": "operator",
        "first_name": "Store",
        "last_name": "Operator",
        "email": "operator@pos.com"
    },
    {
        "user_name": "jsmith",
        "password": "pass123",
        "designation": "cashier",
        "first_name": "John",
        "last_name": "Smith",
        "email": "jsmith@pos.com"
    },
    {
        "user_name": "mjohnson",
        "password": "pass456",
        "designation": "cashier",
        "first_name": "Mary",
        "last_name": "Johnson",
        "email": "mjohnson@pos.com"
    },
    {
        "user_name": "rbrown",
        "password": "pass789",
        "designation": "manager",
        "first_name": "Robert",
        "last_name": "Brown",
        "email": "rbrown@pos.com"
    },
    {
        "user_name": "sdavis",
        "password": "pass321",
        "designation": "cashier",
        "first_name": "Sarah",
        "last_name": "Davis",
        "email": "sdavis@pos.com"
    },
    {
        "user_name": "dwilson",
        "password": "pass654",
        "designation": "operator",
        "first_name": "David",
        "last_name": "Wilson",
        "email": "dwilson@pos.com"
    },
    {
        "user_name": "lmartinez",
        "password": "pass987",
        "designation": "cashier",
        "first_name": "Linda",
        "last_name": "Martinez",
        "email": "lmartinez@pos.com"
    }
]

users_collection.insert_many(new_users)
print(f"✓ Inserted {len(new_users)} users with new field names")

# 2. Update Stock/Products Collection
print("\n2. Updating stock collection...")
# Remove old 'stock' collection
db['stock'].delete_many({})

# Create new 'stocks' collection (plural) with new field names
stocks_collection = db['stocks']
stocks_collection.delete_many({})  # Clear if exists

new_products = [
    {
        "product_code": "PA001",      # Changed from 'code'
        "product_name": "Product A",   # Changed from 'name'
        "product_weight": "1kg",       # Changed from 'weight'
        "in_stock": 1649,              # Changed from 'inventory'
        "sold": 120,
        "price": 10.00,
        "last_purchase": "2018-08-27"  # Changed from 'lastpurchase'
    },
    {
        "product_code": "PB002",
        "product_name": "Product B",
        "product_weight": "2kg",
        "in_stock": 1846,
        "sold": 85,
        "price": 20.00,
        "last_purchase": "2018-08-27"
    },
    {
        "product_code": "PC003",
        "product_name": "Product C",
        "product_weight": "500g",
        "in_stock": 1850,
        "sold": 95,
        "price": 30.00,
        "last_purchase": "2018-08-27"
    },
    {
        "product_code": "PD004",
        "product_name": "Product D",
        "product_weight": "1.5kg",
        "in_stock": 1740,
        "sold": 110,
        "price": 40.00,
        "last_purchase": "2018-08-27"
    },
    {
        "product_code": "PE005",
        "product_name": "Product E",
        "product_weight": "3kg",
        "in_stock": 1647,
        "sold": 75,
        "price": 50.00,
        "last_purchase": "2018-08-27"
    }
]

stocks_collection.insert_many(new_products)
print(f"✓ Inserted {len(new_products)} products into 'stocks' collection")

# 3. Verify the changes
print("\n=== Verification ===")
print(f"\nUsers collection ({users_collection.count_documents({})}):")
for user in users_collection.find():
    print(f"  - {user['user_name']} ({user['designation']}): {user['first_name']} {user['last_name']}")

print(f"\nStocks collection ({stocks_collection.count_documents({})}):")
for product in stocks_collection.find():
    print(f"  - [{product['product_code']}] {product['product_name']}: {product['product_weight']} | In Stock: {product['in_stock']}")

# 4. Migrate/fill missing prices for existing documents (give random prices where missing or zero)
print("\n4. Ensuring all products have a non-zero price...")
updated_count = 0
for doc in stocks_collection.find({"$or": [{"price": {"$exists": False}}, {"price": 0}]}, {"_id": 1}):
    new_price = DEFAULT_PRICE
    stocks_collection.update_one({"_id": doc["_id"]}, {"$set": {"price": new_price}})
    updated_count += 1
print(f"✓ Assigned fixed price ({DEFAULT_PRICE}) to {updated_count} existing products (if any)")

print("\n✓ Database update complete!")
client.close()
