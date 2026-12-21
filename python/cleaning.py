import pandas as pd
from pathlib import Path
from decimal import Decimal

# Project paths

BASE = Path(__file__).resolve().parent.parent

RAW = BASE / "data" / "raw"
CLEAN = BASE / "data" / "cleaned"
REJECT = BASE / "data" / "rejected"
REPORT = BASE / "documentation"

for folder in [CLEAN, REJECT, REPORT]:
    folder.mkdir(parents=True, exist_ok=True)

summary = []

# Load datasets

customers = pd.read_csv(RAW / "customers.csv")
products = pd.read_csv(RAW / "products.csv")
stores = pd.read_csv(RAW / "stores.csv")
sales = pd.read_csv(RAW / "sales.csv")

print("All datasets loaded successfully")


# Function to save cleaned and rejected records

def save_results(name, original, cleaned, rejected):

    assert len(original) == len(cleaned) + len(rejected)

    cleaned.to_csv(
        CLEAN / f"cleaned_{name}.csv",
        index=False
    )

    rejected.to_csv(
        REJECT / f"rejected_{name}.csv",
        index=False
    )

    summary.append({
        "Dataset": name,
        "Original Records": len(original),
        "Cleaned Records": len(cleaned),
        "Rejected Records": len(rejected)
    })

    print(f"\n{name.upper()}")
    print("Original:", len(original))
    print("Cleaned:", len(cleaned))
    print("Rejected:", len(rejected))


# Standardize location names

def standardize_location(df):

    df["city"] = (
        df["city"]
        .str.strip()
        .str.title()
        .replace({"Bangalore": "Bengaluru"})
    )

    df["state"] = (
        df["state"]
        .str.strip()
        .str.title()
    )

    return df


# 1. CUSTOMER CLEANING

original_customers = customers.copy()

customers = standardize_location(customers)

customers["customer_name"] = (
    customers["customer_name"]
    .str.strip()
    .fillna("Unknown")
)

customers["email"] = (
    customers["email"]
    .str.strip()
    .str.lower()
)

email_pattern = r"[^@\s]+@[^@\s]+\.[^@\s]+"

valid_email = customers["email"].str.fullmatch(
    email_pattern, na=False
)

customers.loc[~valid_email, "email"] = pd.NA

# Prefer records with valid email and known name

customers["quality_score"] = (
    valid_email.astype(int)
    + customers["customer_name"].ne("Unknown").astype(int)
)

customers = customers.sort_values(
    "quality_score",
    ascending=False,
    kind="stable"
)

duplicate = customers.duplicated(
    subset="customer_id",
    keep="first"
)

invalid_customer = customers["customer_id"].isna()

customer_mask = duplicate | invalid_customer

rejected_customers = original_customers.loc[
    customers.index[customer_mask]
].copy()

rejected_customers["rejection_reason"] = (
    "Duplicate customer ID - review conflicting details"
)

rejected_customers.loc[
    rejected_customers["customer_id"].isna(),
    "rejection_reason"
] = "Missing customer ID"

customers = customers.loc[~customer_mask].copy()

customers = customers.drop(columns="quality_score")

customers["registration_date"] = pd.to_datetime(
    customers["registration_date"],
    errors="coerce"
).dt.strftime("%Y-%m-%d")

save_results(
    "customers",
    original_customers,
    customers,
    rejected_customers
)


# 2. PRODUCT CLEANING

original_products = products.copy()

products["product_name"] = (
    products["product_name"].fillna("Unknown Product")
)

products["category"] = (
    products["category"].fillna("Uncategorized")
)

products["unit_price"] = pd.to_numeric(
    products["unit_price"],
    errors="coerce"
)

product_mask = (
    products["product_id"].isna()
    | products["product_id"].duplicated()
    | products["unit_price"].isna()
    | (products["unit_price"] <= 0)
)

rejected_products = original_products.loc[
    product_mask
].copy()

rejected_products["rejection_reason"] = (
    "Invalid price or missing/duplicate product ID"
)

products = products.loc[~product_mask].copy()

save_results(
    "products",
    original_products,
    products,
    rejected_products
)


# 3. STORE CLEANING

original_stores = stores.copy()

stores = standardize_location(stores)

stores["store_manager"] = (
    stores["store_manager"].fillna("Unknown")
)

store_mask = (
    stores["store_id"].isna()
    | stores["store_id"].duplicated()
)

rejected_stores = original_stores.loc[
    store_mask
].copy()

rejected_stores["rejection_reason"] = (
    "Missing or duplicate store ID"
)

stores = stores.loc[~store_mask].copy()

save_results(
    "stores",
    original_stores,
    stores,
    rejected_stores
)


# 4. SALES CLEANING

original_sales = sales.copy()

# Identify exact duplicate transaction lines

duplicate_sales = sales.duplicated()

# Convert numeric columns

sales["quantity"] = pd.to_numeric(
    sales["quantity"],
    errors="coerce"
)

sales["unit_price"] = pd.to_numeric(
    sales["unit_price"],
    errors="coerce"
)

sales["discount"] = pd.to_numeric(
    sales["discount"],
    errors="coerce"
)


# Standardize multiple date formats

dates = sales["transaction_date"].astype("string").str.strip()

parsed_dates = pd.to_datetime(
    dates,
    format="%Y-%m-%d",
    errors="coerce"
)

for date_format in ["%d-%m-%Y", "%m/%d/%Y"]:

    parsed_dates = parsed_dates.fillna(
        pd.to_datetime(
            dates,
            format=date_format,
            errors="coerce"
        )
    )

sales["transaction_date"] = parsed_dates


# Validation rules

checks = {
    "Duplicate transaction line":
        duplicate_sales,

    "Missing transaction ID":
        sales["transaction_id"].isna(),

    "Invalid quantity":
        sales["quantity"].isna()
        | (sales["quantity"] <= 0)
        | (sales["quantity"] % 1 != 0),

    "Invalid unit price":
        sales["unit_price"].isna()
        | (sales["unit_price"] <= 0),

    "Invalid discount":
        sales["discount"].isna()
        | (sales["discount"] < 0)
        | (
            (sales["quantity"] > 0)
            & (sales["unit_price"] > 0)
            & (
                sales["discount"]
                > sales["quantity"] * sales["unit_price"]
            )
        ),

    "Invalid customer ID":
        ~sales["customer_id"].isin(
            customers["customer_id"]
        ),

    "Invalid product ID":
        ~sales["product_id"].isin(
            products["product_id"]
        ),

    "Invalid store ID":
        ~sales["store_id"].isin(
            stores["store_id"]
        ),

    "Invalid transaction date":
        sales["transaction_date"].isna()
}


# Store rejection reasons

reasons = pd.Series("", index=sales.index, dtype="string")

for reason, condition in checks.items():

    reasons.loc[condition] = (
        reasons.loc[condition] + reason + " | "
    )

invalid_sales = reasons.ne("")

rejected_sales = original_sales.loc[
    invalid_sales
].copy()

rejected_sales["rejection_reason"] = (
    reasons.loc[invalid_sales].str.rstrip(" |")
)

sales = sales.loc[~invalid_sales].copy()

sales["quantity"] = sales["quantity"].astype(int)

sales["transaction_date"] = (
    sales["transaction_date"].dt.strftime("%Y-%m-%d")
)


# 5. NET SALES CALCULATION

sales["net_sales"] = [
    (
        Decimal(str(q)) * Decimal(str(p))
        - Decimal(str(d))
    ).quantize(Decimal("0.01"))
    for q, p, d in zip(
        sales["quantity"],
        sales["unit_price"],
        sales["discount"]
    )
]

save_results(
    "sales",
    original_sales,
    sales,
    rejected_sales
)


# 6. FINAL VALIDATION

assert customers["customer_id"].is_unique
assert products["product_id"].is_unique
assert stores["store_id"].is_unique

assert (sales["quantity"] > 0).all()
assert (sales["unit_price"] > 0).all()
assert (sales["discount"] >= 0).all()
assert (sales["net_sales"] >= 0).all()

assert sales["customer_id"].isin(
    customers["customer_id"]
).all()

assert sales["product_id"].isin(
    products["product_id"]
).all()

assert sales["store_id"].isin(
    stores["store_id"]
).all()


# 7. CLEANING REPORT

report_df = pd.DataFrame(summary)

report_df.to_excel(
    REPORT / "data_cleaning_report.xlsx",
    index=False
)

print("\n" + "=" * 50)
print("FINAL DATA CLEANING SUMMARY")
print("=" * 50)

print(report_df.to_string(index=False))

print("\nTotal Net Sales:", sales["net_sales"].sum())

print("\nALL VALIDATION CHECKS PASSED")
print("DATA CLEANING COMPLETED SUCCESSFULLY")