import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent

RAW = BASE / "data" / "raw"
REPORT = BASE / "documentation"

REPORT.mkdir(parents=True, exist_ok=True)

datasets = [
    "customers",
    "products",
    "stores",
    "sales"
]

summary = []
column_report = []
quality_report = []

for name in datasets:

    df = pd.read_csv(RAW / f"{name}.csv")

    print("\n" + "=" * 50)
    print("DATASET:", name.upper())
    print("=" * 50)

    # 1. Number of rows and columns

    print("Total Records:", df.shape[0])
    print("Total Columns:", df.shape[1])

    # 2. Display first five records

    print("\nFirst Five Records:")
    print(df.head())

    # 3. Missing values

    print("\nMissing Values:")
    print(df.isnull().sum())

    # 4. Duplicate records

    print("\nDuplicate Records:")
    print(df.duplicated().sum())

    # 5. Data types

    print("\nData Types:")
    print(df.dtypes)

    # 6. Statistical information

    print("\nStatistical Summary:")
    print(df.describe(include="all"))

    # 7. Dataset summary

    summary.append({
        "Dataset": name,
        "Total Records": len(df),
        "Total Columns": len(df.columns),
        "Missing Values": df.isnull().sum().sum(),
        "Duplicate Rows": df.duplicated().sum()
    })

    # 8. Column-level profiling

    for column in df.columns:

        column_report.append({
            "Dataset": name,
            "Column": column,
            "Data Type": str(df[column].dtype),
            "Missing Values": df[column].isnull().sum(),
            "Unique Values": df[column].nunique()
        })

    # 9. Check repeated IDs

    id_columns = {
        "customers": "customer_id",
        "products": "product_id",
        "stores": "store_id",
        "sales": "transaction_id"
    }

    key = id_columns[name]

    repeated_ids = df[key].duplicated().sum()

    print("\nRepeated IDs:", repeated_ids)

    quality_report.append({
        "Dataset": name,
        "Issue": "Repeated IDs - review required",
        "Count": repeated_ids
    })

    # 10. Product price validation

    if name == "products":

        price = pd.to_numeric(
            df["unit_price"], errors="coerce"
        )

        invalid_prices = (
            price.isna() | (price <= 0)
        ).sum()

        print("Invalid Product Prices:", invalid_prices)

        quality_report.append({
            "Dataset": name,
            "Issue": "Invalid Product Prices",
            "Count": invalid_prices
        })

    # 11. Sales data validation

    if name == "sales":

        quantity = pd.to_numeric(
            df["quantity"], errors="coerce"
        )

        price = pd.to_numeric(
            df["unit_price"], errors="coerce"
        )

        discount = pd.to_numeric(
            df["discount"], errors="coerce"
        )

        invalid_quantity = (
            quantity.isna()
            | (quantity <= 0)
            | (quantity % 1 != 0)
        ).sum()

        invalid_price = (
            price.isna()
            | (price <= 0)
        ).sum()

        invalid_discount = (
            discount.isna()
            | (discount < 0)
            | (
                (quantity > 0)
                & (price > 0)
                & (discount > quantity * price)
            )
        ).sum()

        print("\nSALES QUALITY CHECK")

        print("Invalid Quantity:", invalid_quantity)
        print("Invalid Unit Price:", invalid_price)
        print("Invalid Discount:", invalid_discount)

        quality_report.extend([
            {
                "Dataset": name,
                "Issue": "Invalid Quantity",
                "Count": invalid_quantity
            },
            {
                "Dataset": name,
                "Issue": "Invalid Unit Price",
                "Count": invalid_price
            },
            {
                "Dataset": name,
                "Issue": "Invalid or Missing Discount",
                "Count": invalid_discount
            }
        ])


# 12. Generate Excel profiling report

summary_df = pd.DataFrame(summary)
columns_df = pd.DataFrame(column_report)
quality_df = pd.DataFrame(quality_report)

with pd.ExcelWriter(
    REPORT / "data_profiling_report.xlsx",
    engine="openpyxl"
) as writer:

    summary_df.to_excel(
        writer,
        sheet_name="Dataset Summary",
        index=False
    )

    columns_df.to_excel(
        writer,
        sheet_name="Column Analysis",
        index=False
    )

    quality_df.to_excel(
        writer,
        sheet_name="Quality Issues",
        index=False
    )

print("\n" + "=" * 50)
print("FINAL DATA PROFILING SUMMARY")
print("=" * 50)

print(summary_df.to_string(index=False))

print("\nDATA PROFILING COMPLETED SUCCESSFULLY")

print("Report saved in documentation folder")