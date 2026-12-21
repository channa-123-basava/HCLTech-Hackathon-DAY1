"""Automated pytest suite covering all 14 Member 2 cleaning & quality-control rules."""

from __future__ import annotations

from decimal import Decimal
import json
from pathlib import Path
import sys
import openpyxl
import pandas as pd

REPO_ROOT = Path(__file__).resolve().parent.parent
PYTHON_DIR = REPO_ROOT / "python"
if str(PYTHON_DIR) not in sys.path:
    sys.path.insert(0, str(PYTHON_DIR))

import cleaning  # noqa: E402

REF_DATE = pd.Timestamp("2026-12-21")


def _base_sale(**overrides: object) -> dict:
    row = {
        "transaction_id": "T00001",
        "customer_id": "C0001",
        "product_id": "P0001",
        "store_id": "S001",
        "transaction_date": "2025-01-15",
        "quantity": 2,
        "unit_price": 1000,
        "discount": 100.0,
        "payment_mode": "UPI",
    }
    row.update(overrides)
    return row


def test_1_duplicate_customer_handling() -> None:
    df = pd.DataFrame(
        [
            {
                "customer_id": "C0002",
                "customer_name": "Anita 2",
                "email": "anita2@example.com",
                "city": "Chennai",
                "state": "Tamil Nadu",
                "registration_date": "2022-04-01",
            },
            {
                "customer_id": "C0001",
                "customer_name": None,
                "email": "bad-email",
                "city": "Mysuru",
                "state": "Karnataka",
                "registration_date": "2022-05-10",
            },
            {
                "customer_id": "C0001",
                "customer_name": "Rahul 1",
                "email": "rahul1@example.com",
                "city": "Mysuru",
                "state": "Karnataka",
                "registration_date": "2022-05-10",
            },
        ]
    )
    cleaned, rejected, _, dup_audit, metrics = cleaning.clean_customers(
        df, reference_date=REF_DATE
    )
    assert list(cleaned["customer_id"]) == ["C0001", "C0002"]
    assert cleaned.loc[0, "customer_name"] == "Rahul 1"
    assert cleaned.loc[0, "email"] == "rahul1@example.com"
    assert len(rejected) == 1
    assert "Duplicate customer ID" in rejected.loc[0, "rejection_reason"]
    assert metrics["duplicates_rejected"] == 1
    assert len(dup_audit) == 1


def test_2_missing_customer_fields() -> None:
    df = pd.DataFrame(
        [
            {
                "customer_id": " c0010 ",
                "customer_name": None,
                "email": "c10@example.com",
                "city": "Pune",
                "state": "Maharashtra",
                "registration_date": "2023-03-01",
            },
            {
                "customer_id": "   ",
                "customer_name": "No ID",
                "email": "noid@example.com",
                "city": "Pune",
                "state": "Maharashtra",
                "registration_date": "2023-03-01",
            },
            {
                "customer_id": "C0011",
                "customer_name": "Missing Reg",
                "email": "noreg@example.com",
                "city": "Pune",
                "state": "Maharashtra",
                "registration_date": None,
            },
        ]
    )
    cleaned, rejected, _, _, _ = cleaning.clean_customers(df, reference_date=REF_DATE)
    assert list(cleaned["customer_id"]) == ["C0010"]
    assert cleaned.loc[0, "customer_name"] == "Unknown"
    assert len(rejected) == 2
    reasons = " ".join(rejected["rejection_reason"])
    assert "Missing customer ID" in reasons
    assert "Invalid or missing registration date" in reasons


def test_3_email_validation_and_audit() -> None:
    df = pd.DataFrame(
        [
            {
                "customer_id": "C0001",
                "customer_name": "Valid User",
                "email": "  USER@EXAMPLE.COM ",
                "city": "Kochi",
                "state": "Kerala",
                "registration_date": "2022-01-01",
            },
            {
                "customer_id": "C0002",
                "customer_name": "Invalid Email",
                "email": "invalid-email",
                "city": "Kochi",
                "state": "Kerala",
                "registration_date": "2022-01-02",
            },
            {
                "customer_id": "C0003",
                "customer_name": "Missing Email",
                "email": None,
                "city": "Kochi",
                "state": "Kerala",
                "registration_date": "2022-01-03",
            },
        ]
    )
    cleaned, rejected, invalid_emails, _, metrics = cleaning.clean_customers(
        df, reference_date=REF_DATE
    )
    assert len(cleaned) == 3
    assert len(rejected) == 0
    assert cleaned.loc[0, "email"] == "user@example.com"
    assert pd.isna(cleaned.loc[1, "email"])
    assert pd.isna(cleaned.loc[2, "email"])
    assert metrics["retained_null_emails"] == 2
    assert list(invalid_emails["customer_id"]) == ["C0002", "C0003"]
    assert list(invalid_emails["email_issue"]) == [
        "Invalid Email Format",
        "Missing Email",
    ]


def test_4_product_price_validation() -> None:
    df = pd.DataFrame(
        [
            {
                "product_id": " p0001 ",
                "product_name": None,
                "category": None,
                "unit_price": 1200,
                "supplier_name": " Supplier_1 ",
            },
            {
                "product_id": "P0001",
                "product_name": "Dup",
                "category": "Electronics",
                "unit_price": 1200,
                "supplier_name": "Supplier_1",
            },
            {
                "product_id": "P0002",
                "product_name": "Neg Price",
                "category": "Electronics",
                "unit_price": -100,
                "supplier_name": "Supplier_2",
            },
            {
                "product_id": "P0003",
                "product_name": "Zero Price",
                "category": "Electronics",
                "unit_price": 0,
                "supplier_name": "Supplier_3",
            },
        ]
    )
    cleaned, rejected, dup_audit, metrics = cleaning.clean_products(df)
    assert list(cleaned["product_id"]) == ["P0001"]
    assert cleaned.loc[0, "product_name"] == "Unknown Product"
    assert cleaned.loc[0, "category"] == "Uncategorized"
    assert len(rejected) == 3
    assert metrics["duplicates_rejected"] == 1
    assert len(dup_audit) == 1


def test_5_city_and_state_standardisation() -> None:
    customers_df = pd.DataFrame(
        [
            {
                "customer_id": "C0001",
                "customer_name": "A",
                "email": "a@example.com",
                "city": "  bangalore ",
                "state": "Maharashtra",
                "registration_date": "2022-01-01",
            },
            {
                "customer_id": "C0002",
                "customer_name": "B",
                "email": "b@example.com",
                "city": "  jaipur ",
                "state": "rajasthan",
                "registration_date": "2022-01-01",
            },
        ]
    )
    c_clean, _, _, _, c_metrics = cleaning.clean_customers(
        customers_df, reference_date=REF_DATE
    )
    assert (c_clean.loc[0, "city"], c_clean.loc[0, "state"]) == ("Bengaluru", "Karnataka")
    assert (c_clean.loc[1, "city"], c_clean.loc[1, "state"]) == ("Jaipur", "Rajasthan")
    assert c_metrics["reconciled_city_state"] == 1
    assert c_metrics["unmapped_cities"] == 1

    stores_df = pd.DataFrame(
        [
            {
                "store_id": "S001",
                "store_name": "Store 1",
                "city": " MUMBAI ",
                "state": "maharashtra",
                "store_manager": None,
            },
            {
                "store_id": "S002",
                "store_name": "Bad Geo Store",
                "city": "Bengaluru",
                "state": "Kerala",
                "store_manager": "Ravi",
            },
        ]
    )
    s_clean, s_rej, _, s_metrics = cleaning.clean_stores(stores_df)
    assert list(s_clean["store_id"]) == ["S001"]
    assert (s_clean.loc[0, "city"], s_clean.loc[0, "state"]) == ("Mumbai", "Maharashtra")
    assert s_clean.loc[0, "store_manager"] == "Unknown"
    assert len(s_rej) == 1
    assert "Invalid city-state combination" in s_rej.loc[0, "rejection_reason"]
    assert s_metrics["mismatches_detected"] == 1


def test_6_negative_quantities() -> None:
    sales_df = pd.DataFrame(
        [
            _base_sale(transaction_id="T00001", quantity=2),
            _base_sale(transaction_id="T00002", quantity=-5),
            _base_sale(transaction_id="T00003", quantity=0),
            _base_sale(transaction_id="T00004", quantity=1.5),
            _base_sale(transaction_id="T00005", quantity="invalid"),
        ]
    )
    cleaned, rejected, _, _ = cleaning.clean_sales(
        sales_df, pd.Series(["C0001"]), pd.Series(["P0001"]), pd.Series(["S001"])
    )
    assert list(cleaned["transaction_id"]) == ["T00001"]
    assert len(rejected) == 4
    assert all("Invalid quantity" in r for r in rejected["rejection_reason"])


def test_7_missing_discount_imputation_rule() -> None:
    sales_df = pd.DataFrame(
        [
            # All other fields valid -> missing discount imputed to 0.00
            _base_sale(transaction_id="T00111", quantity=3, unit_price=24142, discount=None),
            # Invalid quantity + missing discount -> rejected (not imputed)
            _base_sale(transaction_id="T00112", quantity=0, unit_price=1000, discount=None),
        ]
    )
    cleaned, rejected, _, metrics = cleaning.clean_sales(
        sales_df, pd.Series(["C0001"]), pd.Series(["P0001"]), pd.Series(["S001"])
    )
    assert list(cleaned["transaction_id"]) == ["T00111"]
    assert cleaned.loc[0, "discount"] == 0.0
    assert cleaned.loc[0, "gross_sales"] == Decimal("72426.00")
    assert cleaned.loc[0, "net_sales"] == Decimal("72426.00")
    assert metrics["imputed_discounts_count"] == 1
    assert metrics["imputed_discount_transactions"] == ["T00111"]
    assert list(rejected["transaction_id"]) == ["T00112"]
    assert "Invalid quantity" in rejected.loc[0, "rejection_reason"]
    assert "Invalid discount" in rejected.loc[0, "rejection_reason"]


def test_8_excessive_and_negative_discounts() -> None:
    sales_df = pd.DataFrame(
        [
            _base_sale(transaction_id="T00001", quantity=2, unit_price=500, discount=1000),
            _base_sale(transaction_id="T00002", quantity=2, unit_price=500, discount=-20),
            _base_sale(transaction_id="T00003", quantity=2, unit_price=500, discount=1001),
        ]
    )
    cleaned, rejected, _, _ = cleaning.clean_sales(
        sales_df, pd.Series(["C0001"]), pd.Series(["P0001"]), pd.Series(["S001"])
    )
    assert list(cleaned["transaction_id"]) == ["T00001"]
    assert cleaned.loc[0, "net_sales"] == Decimal("0.00")
    assert list(rejected["transaction_id"]) == ["T00002", "T00003"]
    assert all("Invalid discount" in r for r in rejected["rejection_reason"])


def test_9_invalid_and_mixed_transaction_dates() -> None:
    sales_df = pd.DataFrame(
        [
            _base_sale(transaction_id="T00001", transaction_date="2025-05-01"),
            _base_sale(transaction_id="T00002", product_id="P0002", transaction_date="25-05-2025"),
            _base_sale(transaction_id="T00003", product_id="P0003", transaction_date="12/25/2025"),
            _base_sale(transaction_id="T00004", transaction_date="31-02-2025"),
            _base_sale(transaction_id="T00005", transaction_date=None),
        ]
    )
    cleaned, rejected, _, _ = cleaning.clean_sales(
        sales_df,
        pd.Series(["C0001"]),
        pd.Series(["P0001", "P0002", "P0003"]),
        pd.Series(["S001"]),
    )
    assert list(cleaned["transaction_date"]) == [
        "2025-05-01",
        "2025-05-25",
        "2025-12-25",
    ]
    assert list(rejected["transaction_id"]) == ["T00004", "T00005"]
    assert all("Invalid transaction date" in r for r in rejected["rejection_reason"])


def test_10_foreign_key_validation() -> None:
    sales_df = pd.DataFrame(
        [
            _base_sale(transaction_id="T00001"),
            _base_sale(transaction_id="T00002", customer_id=None),
            _base_sale(transaction_id="T00003", product_id="P9999"),
            _base_sale(transaction_id="T00004", store_id="S999"),
        ]
    )
    cleaned, rejected, _, _ = cleaning.clean_sales(
        sales_df, pd.Series(["C0001"]), pd.Series(["P0001"]), pd.Series(["S001"])
    )
    assert list(cleaned["transaction_id"]) == ["T00001"]
    assert len(rejected) == 3
    assert "Invalid customer ID" in rejected.loc[0, "rejection_reason"]
    assert "Invalid product ID" in rejected.loc[1, "rejection_reason"]
    assert "Invalid store ID" in rejected.loc[2, "rejection_reason"]


def test_11_duplicate_transaction_lines_and_multi_product_grain() -> None:
    sales_df = pd.DataFrame(
        [
            _base_sale(transaction_id="T00001", product_id="P0001"),
            # Same transaction_id, different product_id -> MUST be retained
            _base_sale(transaction_id="T00001", product_id="P0002"),
            # Exact duplicate (with whitespace difference) -> rejected
            _base_sale(transaction_id=" t00001 ", product_id=" p0001 "),
            # Conflicting duplicate (T00001, P0002) -> rejected
            _base_sale(transaction_id="T00001", product_id="P0002", quantity=5),
        ]
    )
    cleaned, rejected, dup_audit, metrics = cleaning.clean_sales(
        sales_df,
        pd.Series(["C0001"]),
        pd.Series(["P0001", "P0002"]),
        pd.Series(["S001"]),
    )
    assert len(cleaned) == 2
    assert list(cleaned["transaction_id"]) == ["T00001", "T00001"]
    assert list(cleaned["product_id"]) == ["P0001", "P0002"]
    assert len(rejected) == 2
    assert metrics["duplicates_rejected"] == 2
    assert len(dup_audit) == 2


def test_12_net_sales_and_historical_price_preservation() -> None:
    sales_df = pd.DataFrame(
        [
            _base_sale(
                transaction_id="T00001",
                product_id="P0001",
                quantity=2,
                unit_price=1200.50,
                discount=100.25,
            )
        ]
    )
    # Master product price differs (1500 vs historical sale 1200.50) -> preserved & flagged
    cleaned, rejected, _, metrics = cleaning.clean_sales(
        sales_df,
        pd.Series(["C0001"]),
        pd.Series(["P0001"]),
        pd.Series(["S001"]),
        product_price_map={"P0001": 1500.0},
    )
    assert len(rejected) == 0
    assert cleaned.loc[0, "unit_price"] == 1200.50
    assert cleaned.loc[0, "gross_sales"] == Decimal("2401.00")
    assert cleaned.loc[0, "net_sales"] == Decimal("2300.75")
    assert metrics["historical_price_differences_count"] == 1


def test_13_record_count_reconciliation(tmp_path: Path) -> None:
    outputs = cleaning.run_cleaning_pipeline(
        raw_dir=REPO_ROOT / "data" / "raw",
        clean_dir=tmp_path / "cleaned",
        reject_dir=tmp_path / "rejected",
        report_dir=tmp_path / "documentation",
        reference_date=REF_DATE,
    )
    summary = outputs.summary_df.set_index("Dataset")
    assert (
        summary.loc["customers", "Original Records"],
        summary.loc["customers", "Cleaned Records"],
        summary.loc["customers", "Rejected Records"],
    ) == (1000, 998, 2)
    assert (
        summary.loc["products", "Original Records"],
        summary.loc["products", "Cleaned Records"],
        summary.loc["products", "Rejected Records"],
    ) == (200, 198, 2)
    assert (
        summary.loc["stores", "Original Records"],
        summary.loc["stores", "Cleaned Records"],
        summary.loc["stores", "Rejected Records"],
    ) == (20, 20, 0)
    assert (
        summary.loc["sales", "Original Records"],
        summary.loc["sales", "Cleaned Records"],
        summary.loc["sales", "Rejected Records"],
    ) == (10000, 9986, 14)


def test_14_cleaned_output_files_and_formatted_excel(tmp_path: Path) -> None:
    clean_dir = tmp_path / "cleaned"
    reject_dir = tmp_path / "rejected"
    report_dir = tmp_path / "documentation"

    cleaning.run_cleaning_pipeline(
        raw_dir=REPO_ROOT / "data" / "raw",
        clean_dir=clean_dir,
        reject_dir=reject_dir,
        report_dir=report_dir,
        reference_date=REF_DATE,
    )

    for fname in (
        "cleaned_customers.csv",
        "cleaned_products.csv",
        "cleaned_stores.csv",
        "cleaned_sales.csv",
    ):
        assert (clean_dir / fname).exists()

    for fname in (
        "rejected_customers.csv",
        "rejected_products.csv",
        "rejected_stores.csv",
        "rejected_sales.csv",
    ):
        assert (reject_dir / fname).exists()

    assert (report_dir / "invalid_customer_emails.csv").exists()
    assert (report_dir / "duplicate_record_audit.csv").exists()
    summary_json = json.loads((report_dir / "cleaning_summary.json").read_text(encoding="utf-8"))
    assert summary_json["sales_business_rules"]["imputed_discount_transactions"] == ["T00111"]

    wb = openpyxl.load_workbook(report_dir / "data_cleaning_report.xlsx")
    assert wb.sheetnames == [
        "Cleaning Summary",
        "Rejection Reason Breakdown",
        "Transformation Rules",
        "Validation Checks",
        "Dataset Record Counts",
    ]
    ws = wb["Cleaning Summary"]
    assert "Retail Sales Data Warehouse" in str(ws["A1"].value)
    assert ws.column_dimensions["A"].width >= 14
