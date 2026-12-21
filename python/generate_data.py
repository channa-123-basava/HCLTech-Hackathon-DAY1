import pandas as pd
import random
from datetime import datetime, timedelta
from pathlib import Path

random.seed(42)

BASE = Path(__file__).resolve().parent.parent
RAW = BASE / "data" / "raw"

RAW.mkdir(parents=True, exist_ok=True)

# Protect existing datasets
for name in ["customers", "products", "stores", "sales"]:
    file = RAW / f"{name}.csv"

    if file.exists() and file.stat().st_size > 0:
        raise FileExistsError(
            f"{file.name} already contains data."
        )

# Common sample information

names = [
    "Rahul", "Anita", "Priya", "Kiran", "Arun",
    "Meena", "Vijay", "Ravi", "Sneha", "Akash",
    "Pooja", "Manoj", "Deepak", "Divya", "Sanjay"
]

locations = [
    ("Bengaluru", "Karnataka"),
    ("Mysuru", "Karnataka"),
    ("Hyderabad", "Telangana"),
    ("Chennai", "Tamil Nadu"),
    ("Mumbai", "Maharashtra"),
    ("Pune", "Maharashtra"),
    ("Kochi", "Kerala"),
    ("Raichur", "Karnataka")
]

categories = {
    "Electronics": ["Laptop", "Mobile", "Headphones"],
    "Clothing": ["Shirt", "Jeans", "Jacket"],
    "Grocery": ["Rice", "Milk", "Sugar"],
    "Furniture": ["Chair", "Table", "Sofa"],
    "Appliances": ["Mixer", "Fan", "Iron"]
}

payment_modes = [
    "UPI", "Cash", "Credit Card", "Debit Card"
]


# 1. CUSTOMER DATASET

customers = []

for i in range(1, 1001):

    name = random.choice(names)
    city, state = random.choice(locations)

    registration_date = (
        datetime(2022, 1, 1)
        + timedelta(days=random.randint(0, 700))
    )

    customers.append({
        "customer_id": f"C{i:04d}",
        "customer_name": f"{name} {i}",
        "email": f"{name.lower()}{i}@example.com",
        "city": city,
        "state": state,
        "registration_date":
            registration_date.strftime("%Y-%m-%d")
    })

# Introduce customer data-quality issues

customers[10] = customers[0].copy()
customers[20] = customers[1].copy()
customers[20]["email"] = "different@example.com"
customers[30]["email"] = "invalid-email"
customers[40]["customer_name"] = None
customers[50]["city"] = "bangalore"
customers[60]["state"] = "karnataka"
customers[70]["email"] = None
customers[80]["city"] = "  BENGALURU  "

customers_df = pd.DataFrame(customers)

customers_df.to_csv(
    RAW / "customers.csv",
    index=False
)


# 2. PRODUCT DATASET

products = []

for i in range(1, 201):

    category = random.choice(list(categories))
    product = random.choice(categories[category])

    products.append({
        "product_id": f"P{i:04d}",
        "product_name": f"{product} {i}",
        "category": category,
        "unit_price": random.randint(100, 50000),
        "supplier_name": f"Supplier_{random.randint(1, 20)}"
    })

# Introduce product data-quality issues

products[5]["unit_price"] = -500
products[10]["product_name"] = None
products[15]["category"] = None
products[20]["unit_price"] = 0

products_df = pd.DataFrame(products)

products_df.to_csv(
    RAW / "products.csv",
    index=False
)


# 3. STORE DATASET

stores = []

for i in range(1, 21):

    city, state = random.choice(locations)

    stores.append({
        "store_id": f"S{i:03d}",
        "store_name": f"Retail Store {i}",
        "city": city,
        "state": state,
        "store_manager": random.choice(names)
    })

# Introduce store data-quality issues

stores[3]["state"] = stores[3]["state"].lower()
stores[5]["city"] = stores[5]["city"].upper()
stores[8]["store_manager"] = None

stores_df = pd.DataFrame(stores)

stores_df.to_csv(
    RAW / "stores.csv",
    index=False
)


# 4. SALES DATASET

sales = []

valid_products = [
    p for p in products[:190]
    if p["unit_price"] > 0
]

for i in range(1, 10001):

    product = random.choice(valid_products)

    date = (
        datetime(2024, 1, 1)
        + timedelta(days=random.randint(0, 729))
    )

    quantity = random.randint(1, 5)
    price = product["unit_price"]

    discount = round(
        quantity * price * random.choice(
            [0, 0.05, 0.10, 0.15]
        ),
        2
    )

    sales.append({
        "transaction_id": f"T{i:05d}",
        "customer_id": random.choice(
            customers[:950]
        )["customer_id"],
        "product_id": product["product_id"],
        "store_id": random.choice(stores)["store_id"],
        "transaction_date": date.strftime("%Y-%m-%d"),
        "quantity": quantity,
        "unit_price": price,
        "discount": discount,
        "payment_mode": random.choice(payment_modes)
    })

# Introduce transaction data-quality issues

sales[10]["quantity"] = -5
sales[20]["quantity"] = 0
sales[30]["unit_price"] = -100
sales[40]["unit_price"] = 0
sales[50]["discount"] = -200
sales[60]["discount"] = 999999
sales[70]["customer_id"] = None
sales[80]["product_id"] = "P9999"
sales[90]["store_id"] = "S999"
sales[100]["quantity"] = None
sales[110]["discount"] = None
sales[120]["transaction_date"] = "31-02-2025"
sales[130]["transaction_date"] = "25-05-2025"
sales[140]["transaction_date"] = "12/25/2025"
sales[150]["quantity"] = "invalid"
sales[160] = sales[0].copy()
sales[170] = sales[1].copy()

sales_df = pd.DataFrame(sales)

sales_df.to_csv(
    RAW / "sales.csv",
    index=False
)


# FINAL SUMMARY

print("\nDATASET GENERATION SUCCESSFUL")
print("--------------------------------")
print("Customers:", len(customers_df))
print("Products:", len(products_df))
print("Stores:", len(stores_df))
print("Sales:", len(sales_df))

print("\nAll datasets saved in data/raw/")