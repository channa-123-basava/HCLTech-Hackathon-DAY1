import pandas as pd
from pathlib import Path

BASE = Path(__file__).resolve().parent.parent
DATA = BASE / "data" / "cleaned"

OUTPUT = BASE / "documentation" / "member4_analytics"
OUTPUT.mkdir(parents=True, exist_ok=True)

customers = pd.read_csv(DATA / "cleaned_customers.csv")
products = pd.read_csv(DATA / "cleaned_products.csv")
stores = pd.read_csv(DATA / "cleaned_stores.csv")
sales = pd.read_csv(DATA / "cleaned_sales.csv")

sales["transaction_date"] = pd.to_datetime(
    sales["transaction_date"], errors="raise"
)

sales["month"] = (
    sales["transaction_date"].dt.to_period("M").astype(str)
)

# Integrate sales with master datasets

df = sales.merge(
    customers[["customer_id", "customer_name"]],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

df = df.merge(
    products[["product_id", "product_name", "category"]],
    on="product_id",
    how="left",
    validate="many_to_one"
)

df = df.merge(
    stores[["store_id", "store_name", "city", "state"]],
    on="store_id",
    how="left",
    validate="many_to_one"
)

assert len(df) == len(sales), "Join count mismatch"


def section(number, title):
    print("\n" + "=" * 70)
    print(f"{number}. {title}")
    print("=" * 70)


def display_result(name, result):
    print(result.to_string(index=False))
    result.to_csv(OUTPUT / f"{name}.csv", index=False)


print("=" * 70)
print("HCLTECH HACKATHON - DAY 01")
print("MEMBER 4 - BUSINESS ANALYTICS")
print("=" * 70)

print("Integrated sales records:", len(df))


# Q1. Total sales revenue

section(1, "TOTAL SALES REVENUE")

total_revenue = df["net_sales"].sum()

print(f"Total Revenue: {total_revenue:,.2f}")


# Q2. Total number of sales transactions

section(2, "TOTAL SALES TRANSACTIONS")

total_transactions = df["transaction_id"].nunique()

print(f"Total Transactions: {total_transactions:,}")


# Q3. Top 10 best-selling products

section(3, "TOP 10 BEST-SELLING PRODUCTS")

top_products = (
    df.groupby(["product_id", "product_name"])["quantity"]
    .sum()
    .reset_index(name="quantity_sold")
    .sort_values(
        ["quantity_sold", "product_id"],
        ascending=[False, True]
    )
    .head(10)
)

display_result("03_top_10_products", top_products)


# Q4. Top 5 customers

section(4, "TOP 5 CUSTOMERS")

customer_sales = (
    df.groupby(["customer_id", "customer_name"])["net_sales"]
    .sum()
    .reset_index(name="total_purchase")
)

top_customers = customer_sales.sort_values(
    ["total_purchase", "customer_id"],
    ascending=[False, True]
).head(5)

display_result("04_top_5_customers", top_customers)


# Q5. Monthly sales revenue

section(5, "MONTHLY SALES REVENUE")

monthly_sales = (
    df.groupby("month")["net_sales"]
    .sum()
    .reset_index(name="revenue")
    .sort_values("month")
)

display_result("05_monthly_sales", monthly_sales)


# Q6. Highest revenue store

section(6, "HIGHEST REVENUE STORE")

store_sales = (
    df.groupby(["store_id", "store_name"])["net_sales"]
    .sum()
    .reset_index(name="revenue")
    .sort_values(
        ["revenue", "store_id"],
        ascending=[False, True]
    )
)

display_result(
    "06_highest_revenue_store",
    store_sales.head(1)
)


# Q7. Category-wise revenue

section(7, "CATEGORY-WISE SALES REVENUE")

category_sales = (
    df.groupby("category")["net_sales"]
    .sum()
    .reset_index(name="revenue")
    .sort_values("revenue", ascending=False)
)

display_result("07_category_sales", category_sales)


# Q8. Average transaction value

section(8, "AVERAGE TRANSACTION VALUE")

transaction_totals = (
    df.groupby("transaction_id")["net_sales"].sum()
)

average_transaction = transaction_totals.mean()

print(
    f"Average Transaction Value: "
    f"{average_transaction:,.2f}"
)


# Q9. Customers without purchases

section(9, "CUSTOMERS WITHOUT PURCHASES")

inactive_customers = customers.loc[
    ~customers["customer_id"].isin(sales["customer_id"]),
    ["customer_id", "customer_name"]
]

print("Total:", len(inactive_customers))

display_result(
    "09_customers_without_purchases",
    inactive_customers
)


# Q10. Products never sold

section(10, "PRODUCTS NEVER SOLD")

unsold_products = products.loc[
    ~products["product_id"].isin(sales["product_id"]),
    ["product_id", "product_name", "category"]
]

print("Total:", len(unsold_products))

display_result(
    "10_products_never_sold",
    unsold_products
)


# Q11. Total discount by store

section(11, "TOTAL DISCOUNT BY STORE")

store_discounts = (
    df.groupby(["store_id", "store_name"])["discount"]
    .sum()
    .reset_index(name="total_discount")
    .sort_values("total_discount", ascending=False)
)

display_result("11_store_discounts", store_discounts)


# Q12. Highest revenue month

section(12, "HIGHEST REVENUE MONTH")

best_month = monthly_sales.sort_values(
    ["revenue", "month"],
    ascending=[False, True]
).head(1)

display_result("12_highest_revenue_month", best_month)


# Q13. Category revenue percentage

section(13, "CATEGORY REVENUE CONTRIBUTION")

category_percentage = category_sales.copy()

category_percentage["percentage"] = (
    category_percentage["revenue"]
    / total_revenue * 100
).round(2)

display_result(
    "13_category_revenue_percentage",
    category_percentage
)


# Q14. Store ranking

section(14, "STORE REVENUE RANKING")

store_ranking = store_sales.copy()

store_ranking["rank"] = (
    store_ranking["revenue"]
    .round(2)
    .rank(method="dense", ascending=False)
    .astype(int)
)

display_result("14_store_ranking", store_ranking)


# Q15. Customers purchasing above average

section(15, "CUSTOMERS WITH ABOVE-AVERAGE PURCHASES")

average_customer_purchase = (
    customer_sales["total_purchase"].mean()
)

above_average = customer_sales[
    customer_sales["total_purchase"]
    > average_customer_purchase
].sort_values("total_purchase", ascending=False)

print(
    f"Average Customer Purchase: "
    f"{average_customer_purchase:,.2f}"
)

print("Customers Above Average:", len(above_average))

display_result(
    "15_above_average_customers",
    above_average
)


# Export KPI summary

summary = pd.DataFrame({
    "metric": [
        "Total Revenue",
        "Total Transactions",
        "Total Quantity Sold",
        "Total Discount",
        "Average Transaction Value",
        "Average Customer Purchase",
        "Customers Without Purchases",
        "Products Never Sold",
        "Customers Above Average"
    ],
    "value": [
        round(total_revenue, 2),
        total_transactions,
        df["quantity"].sum(),
        round(df["discount"].sum(), 2),
        round(average_transaction, 2),
        round(average_customer_purchase, 2),
        len(inactive_customers),
        len(unsold_products),
        len(above_average)
    ]
})

section("FINAL", "BUSINESS KPI SUMMARY")

display_result("00_kpi_summary", summary)

print("\n" + "=" * 70)
print("ALL 15 BUSINESS ANALYSES COMPLETED")
print("Reports saved in:", OUTPUT)
print("=" * 70)