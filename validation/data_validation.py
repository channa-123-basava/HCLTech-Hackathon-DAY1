import pandas as pd
import numpy as np
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data"

customers = pd.read_csv(
    DATA / "cleaned/cleaned_customers.csv"
)

products = pd.read_csv(
    DATA / "cleaned/cleaned_products.csv"
)

stores = pd.read_csv(
    DATA / "cleaned/cleaned_stores.csv"
)

sales = pd.read_csv(
    DATA / "cleaned/cleaned_sales.csv"
)

results = []


def section(title):
    print("\n" + "=" * 65)
    print(title)
    print("=" * 65)


def validate(name, count):
    status = "PASS" if count == 0 else "FAIL"

    print(f"{name}: {count} | {status}")

    results.append({
        "validation": name,
        "issue_count": count,
        "status": status
    })


section("HCLTECH HACKATHON - DAY 01")
print("Member 4 - Data Quality Validation")


# 1. Record count reconciliation

section("1. RECORD COUNT RECONCILIATION")

for name in ["customers", "products", "stores", "sales"]:

    raw = pd.read_csv(DATA / f"raw/{name}.csv")

    cleaned = pd.read_csv(
        DATA / f"cleaned/cleaned_{name}.csv"
    )

    rejected = pd.read_csv(
        DATA / f"rejected/rejected_{name}.csv"
    )

    difference = abs(
        len(raw) - len(cleaned) - len(rejected)
    )

    print(f"\nDataset: {name}")
    print(f"Raw Records: {len(raw)}")
    print(f"Cleaned Records: {len(cleaned)}")
    print(f"Rejected Records: {len(rejected)}")

    validate(f"{name} count mismatch", difference)


# 2. Duplicate validation

section("2. DUPLICATE VALIDATION")

validate(
    "Duplicate customer IDs",
    customers["customer_id"].duplicated().sum()
)

validate(
    "Duplicate product IDs",
    products["product_id"].duplicated().sum()
)

validate(
    "Duplicate store IDs",
    stores["store_id"].duplicated().sum()
)

validate(
    "Duplicate sales rows",
    sales.duplicated().sum()
)

validate(
    "Repeated transaction IDs (review grain)",
    sales["transaction_id"].duplicated().sum()
)


# 3. Missing value validation

section("3. MISSING VALUE VALIDATION")

datasets = {
    "Customers": customers,
    "Products": products,
    "Stores": stores,
    "Sales": sales
}

for name, df in datasets.items():

    missing = df.isna().sum()

    print(f"\n{name}:")
    print(missing[missing > 0].to_string())

    validate(
        f"{name} missing values",
        missing.sum()
    )


# 4. Foreign key validation

section("4. FOREIGN KEY VALIDATION")

invalid_customers = sales[
    ~sales["customer_id"].isin(
        customers["customer_id"].dropna()
    )
]

invalid_products = sales[
    ~sales["product_id"].isin(
        products["product_id"].dropna()
    )
]

invalid_stores = sales[
    ~sales["store_id"].isin(
        stores["store_id"].dropna()
    )
]

validate(
    "Invalid customer references",
    len(invalid_customers)
)

validate(
    "Invalid product references",
    len(invalid_products)
)

validate(
    "Invalid store references",
    len(invalid_stores)
)


# 5. Transaction value validation

section("5. TRANSACTION VALUE VALIDATION")

validate(
    "Invalid quantities",
    (sales["quantity"] <= 0).sum()
)

validate(
    "Invalid unit prices",
    (sales["unit_price"] <= 0).sum()
)

validate(
    "Negative discounts",
    (sales["discount"] < 0).sum()
)

gross_sales = (
    sales["quantity"] * sales["unit_price"]
)

validate(
    "Discount exceeds gross sales",
    (sales["discount"] > gross_sales).sum()
)

validate(
    "Negative net sales",
    (sales["net_sales"] < 0).sum()
)


# 6. Net sales calculation validation

section("6. NET SALES VALIDATION")

expected_net_sales = (
    sales["quantity"] * sales["unit_price"]
    - sales["discount"]
).round(2)

incorrect_sales = sales[
    ~np.isclose(
        sales["net_sales"],
        expected_net_sales,
        atol=0.005,
        rtol=0
    )
]

validate(
    "Incorrect net sales calculations",
    len(incorrect_sales)
)

print(
    f"Actual Revenue: "
    f"{sales['net_sales'].sum():,.2f}"
)

print(
    f"Calculated Revenue: "
    f"{expected_net_sales.sum():,.2f}"
)


# 7. Date validation

section("7. DATE VALIDATION")

transaction_dates = pd.to_datetime(
    sales["transaction_date"],
    format="%Y-%m-%d",
    errors="coerce"
)

validate(
    "Invalid transaction dates",
    transaction_dates.isna().sum()
)

print("Earliest Date:", transaction_dates.min())
print("Latest Date:", transaction_dates.max())


# 8. Rejected record analysis

section("8. REJECTED RECORD ANALYSIS")

for name in ["customers", "products", "stores", "sales"]:

    rejected = pd.read_csv(
        DATA / f"rejected/rejected_{name}.csv"
    )

    print(f"\n{name.upper()}")
    print(f"Total Rejected: {len(rejected)}")

    if not rejected.empty:
        print(
            rejected["rejection_reason"]
            .value_counts(dropna=False)
            .to_string()
        )


# 9. Export validation results

section("9. VALIDATION SUMMARY")

report = pd.DataFrame(results)

passed = (report["status"] == "PASS").sum()
failed = (report["status"] == "FAIL").sum()

print(report.to_string(index=False))

print(f"\nTotal Checks: {len(report)}")
print(f"Passed: {passed}")
print(f"Failed: {failed}")

print(
    f"Pass Rate: "
    f"{passed / len(report) * 100:.2f}%"
)

report_path = (
    BASE / "documentation/member4_validation_results.csv"
)

report.to_csv(report_path, index=False)

print(f"\nReport saved: {report_path}")

section("VALIDATION COMPLETED")