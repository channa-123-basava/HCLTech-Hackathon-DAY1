
import pandas as pd
import mysql.connector
from pathlib import Path
from datetime import datetime, timedelta
from getpass import getpass

# ----------------------------------
# 1. PROJECT PATHS
# ----------------------------------

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data" / "cleaned"

# ----------------------------------
# 2. MYSQL CONNECTION
# ----------------------------------

password = getpass("Enter MySQL root password: ")

conn = mysql.connector.connect(
    host="localhost",
    port=3306,
    user="root",
    password=password,
    database="retail_sales_dwh"
)

cursor = conn.cursor()

print("\nMySQL connection successful!")

# ----------------------------------
# 3. LOAD CSV FILES
# ----------------------------------

customers = pd.read_csv(DATA_DIR / "cleaned_customers.csv")
products = pd.read_csv(DATA_DIR / "cleaned_products.csv")
stores = pd.read_csv(DATA_DIR / "cleaned_stores.csv")
sales = pd.read_csv(DATA_DIR / "cleaned_sales.csv")


# Convert Pandas NaN values into Python None (SQL NULL)

customers = customers.astype(object).where(pd.notna(customers), None)
products = products.astype(object).where(pd.notna(products), None)
stores = stores.astype(object).where(pd.notna(stores), None)
sales = sales.astype(object).where(pd.notna(sales), None)

print("Missing values converted to SQL NULL successfully!")

# Convert date columns
customers["registration_date"] = pd.to_datetime(
    customers["registration_date"], errors="raise"
).dt.date

sales["transaction_date"] = pd.to_datetime(
    sales["transaction_date"], errors="raise"
).dt.date

# ----------------------------------
# 4. LOAD CUSTOMER DIMENSION
# ----------------------------------

cursor.executemany(
    """
    INSERT INTO Dim_Customer
    (customer_id, customer_name, email, city, state, registration_date)
    VALUES (%s, %s, %s, %s, %s, %s)
    """,
    [
        (
            r.customer_id, r.customer_name, r.email,
            r.city, r.state, r.registration_date
        )
        for r in customers.itertuples(index=False)
    ]
)

print("Customer dimension loaded:", cursor.rowcount)

# ----------------------------------
# 5. LOAD PRODUCT DIMENSION
# ----------------------------------

cursor.executemany(
    """
    INSERT INTO Dim_Product
    (product_id, product_name, category, unit_price, supplier_name)
    VALUES (%s, %s, %s, %s, %s)
    """,
    [
        (
            r.product_id, r.product_name, r.category,
            r.unit_price, r.supplier_name
        )
        for r in products.itertuples(index=False)
    ]
)

print("Product dimension loaded:", cursor.rowcount)

# ----------------------------------
# 6. LOAD STORE DIMENSION
# ----------------------------------

cursor.executemany(
    """
    INSERT INTO Dim_Store
    (store_id, store_name, city, state, store_manager)
    VALUES (%s, %s, %s, %s, %s)
    """,
    [
        (
            r.store_id, r.store_name, r.city,
            r.state, r.store_manager
        )
        for r in stores.itertuples(index=False)
    ]
)

print("Store dimension loaded:", cursor.rowcount)

# ----------------------------------
# 7. LOAD DATE DIMENSION
# ----------------------------------

start_date = sales["transaction_date"].min()
end_date = sales["transaction_date"].max()

date_rows = []
current_date = start_date

while current_date <= end_date:

    date_rows.append((
        int(current_date.strftime("%Y%m%d")),
        current_date,
        current_date.day,
        current_date.month,
        current_date.strftime("%B"),
        (current_date.month - 1) // 3 + 1,
        current_date.year
    ))

    current_date += timedelta(days=1)

cursor.executemany(
    """
    INSERT INTO Dim_Date
    (date_key, full_date, day, month, month_name, quarter, year)
    VALUES (%s, %s, %s, %s, %s, %s, %s)
    """,
    date_rows
)

print("Date dimension loaded:", cursor.rowcount)

# ----------------------------------
# 8. CREATE DIMENSION KEY MAPPINGS
# ----------------------------------

cursor.execute("SELECT customer_id, customer_key FROM Dim_Customer")
customer_map = dict(cursor.fetchall())

cursor.execute("SELECT product_id, product_key FROM Dim_Product")
product_map = dict(cursor.fetchall())

cursor.execute("SELECT store_id, store_key FROM Dim_Store")
store_map = dict(cursor.fetchall())

cursor.execute("SELECT date_key, date_key FROM Dim_Date")
date_map = dict(cursor.fetchall())

# ----------------------------------
# 9. LOAD FACT SALES
# ----------------------------------

fact_rows = []

for r in sales.itertuples(index=False):

    date_key = int(r.transaction_date.strftime("%Y%m%d"))

    fact_rows.append((
        r.transaction_id,
        customer_map[r.customer_id],
        product_map[r.product_id],
        store_map[r.store_id],
        date_key,
        int(r.quantity),
        float(r.unit_price),
        float(r.discount),
        r.payment_mode,
        float(r.net_sales)
    ))

cursor.executemany(
    """
    INSERT INTO Fact_Sales
    (
        transaction_id,
        customer_key,
        product_key,
        store_key,
        date_key,
        quantity,
        unit_price,
        discount,
        payment_mode,
        net_sales
    )
    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
    """,
    fact_rows
)

print("Fact sales loaded:", cursor.rowcount)

# ----------------------------------
# 10. COMMIT TRANSACTION
# ----------------------------------

conn.commit()

print("\nALL DATA LOADED SUCCESSFULLY!")

# ----------------------------------
# 11. VERIFY RECORD COUNTS
# ----------------------------------

for table in [
    "Dim_Customer",
    "Dim_Product",
    "Dim_Store",
    "Dim_Date",
    "Fact_Sales"
]:

    cursor.execute(f"SELECT COUNT(*) FROM {table}")
    count = cursor.fetchone()[0]

    print(f"{table}: {count} records")

cursor.close()
conn.close()

print("\nMySQL connection closed.")
