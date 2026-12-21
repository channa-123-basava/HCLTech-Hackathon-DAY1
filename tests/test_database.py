"""Non-credential unit tests for Member 2 Star Schema enhancements and warehouse helpers."""

from __future__ import annotations

from datetime import date
from decimal import Decimal
from pathlib import Path
import sys
import pandas as pd
import pytest

REPO_ROOT = Path(__file__).resolve().parent.parent
CANONICAL_DB_DIR = REPO_ROOT / "database"
MEMBER2_DB_DIR = CANONICAL_DB_DIR / "member2"
if str(MEMBER2_DB_DIR) not in sys.path:
    sys.path.insert(0, str(MEMBER2_DB_DIR))

import member2_load_prototype as m2_db  # noqa: E402


def test_canonical_member3_files_remain_intact() -> None:
    for rel in (
        "database/create_database.sql",
        "database/create_tables.sql",
        "database/generate_architecture.py",
        "database/load_data.py",
        "documentation/architecture.png",
        "documentation/database_design.md",
    ):
        assert (REPO_ROOT / rel).exists(), f"Missing canonical Member 3 file: {rel}"


def test_member2_sql_and_gap_files_structure() -> None:
    schema_sql = (MEMBER2_DB_DIR / "schema_prototype.sql").read_text(encoding="utf-8")
    migration_sql = (MEMBER2_DB_DIR / "proposed_schema_migration.sql").read_text(
        encoding="utf-8"
    )
    seed_sql = (MEMBER2_DB_DIR / "seed_date_dimension.sql").read_text(encoding="utf-8")
    scd_sql = (MEMBER2_DB_DIR / "scd_type2_proposal.sql").read_text(encoding="utf-8")
    val_sql = (MEMBER2_DB_DIR / "validation.sql").read_text(encoding="utf-8")
    hist_sql = (MEMBER2_DB_DIR / "historical_price_validation.sql").read_text(
        encoding="utf-8"
    )
    date_sql = (MEMBER2_DB_DIR / "date_dimension_validation.sql").read_text(
        encoding="utf-8"
    )
    gap_md = (MEMBER2_DB_DIR / "integration_gap_report.md").read_text(encoding="utf-8")

    assert "CREATE DATABASE IF NOT EXISTS Retail_Sales_DWH" in schema_sql
    for table in ("Dim_Customer", "Dim_Product", "Dim_Store", "Dim_Date", "Fact_Sales"):
        assert f"CREATE TABLE IF NOT EXISTS {table}" in schema_sql

    for col in ("effective_start_date", "effective_end_date", "is_current"):
        assert col in schema_sql
        assert col in migration_sql

    assert "UNIQUE KEY uq_fact_sales_grain (transaction_id, product_key)" in schema_sql
    assert "DROP INDEX transaction_id" in migration_sql
    assert "unit_price_at_sale" in migration_sql
    assert "gross_sales" in migration_sql
    assert "WITH RECURSIVE date_series" in seed_sql
    assert "sp_upsert_customer_scd2" in scd_sql
    assert "Fact_Sales" in val_sql
    assert "unit_price <> p.unit_price" in hist_sql
    assert "missing_days" in date_sql
    assert "transaction_id VARCHAR(20) NOT NULL UNIQUE" in gap_md


def test_cleaned_sales_source_line_grain_verified() -> None:
    cleaned_sales = pd.read_csv(REPO_ROOT / "data" / "cleaned" / "cleaned_sales.csv")
    assert len(cleaned_sales) == 9986
    assert not cleaned_sales.duplicated(subset=["transaction_id", "product_id"]).any()


def test_execute_sql_statements_handles_delimiter_blocks() -> None:
    executed: list[str] = []

    class DummyCursor:
        def execute(self, stmt: str) -> None:
            executed.append(stmt)

    scd_sql = (MEMBER2_DB_DIR / "scd_type2_proposal.sql").read_text(encoding="utf-8")
    m2_db._execute_sql_statements(DummyCursor(), scd_sql)
    assert any("USE Retail_Sales_DWH" in s for s in executed)
    assert any("CREATE PROCEDURE sp_upsert_customer_scd2" in s for s in executed)


def test_env_example_and_credential_guard(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    gitignore = (REPO_ROOT / ".gitignore").read_text(encoding="utf-8")
    assert ".env" in gitignore

    env_example = (REPO_ROOT / ".env.example").read_text(encoding="utf-8")
    assert "MYSQL_PASSWORD=your_mysql_password" in env_example

    monkeypatch.delenv("MYSQL_USER", raising=False)
    monkeypatch.delenv("MYSQL_PASSWORD", raising=False)
    empty_env = tmp_path / ".env.empty"
    empty_env.write_text("MYSQL_HOST=localhost\n", encoding="utf-8")

    with pytest.raises(ValueError, match="MYSQL_USER, MYSQL_PASSWORD"):
        m2_db.load_db_config(env_path=empty_env)

    valid_env = tmp_path / ".env.valid"
    valid_env.write_text(
        "MYSQL_HOST=127.0.0.1\n"
        "MYSQL_PORT=3306\n"
        "MYSQL_USER=dwh_user\n"
        "MYSQL_PASSWORD=placeholder_only\n"
        "MYSQL_DATABASE=Retail_Sales_DWH\n",
        encoding="utf-8",
    )
    cfg = m2_db.load_db_config(env_path=valid_env)
    assert cfg.host == "127.0.0.1"
    assert cfg.port == 3306
    assert cfg.user == "dwh_user"
    assert cfg.database == "Retail_Sales_DWH"


def test_build_date_dimension_rows() -> None:
    rows = m2_db.build_date_dimension_rows(
        start_date=date(2022, 1, 1),
        end_date=date(2026, 12, 31),
    )
    assert len(rows) == 1826
    by_key = {r[0]: r for r in rows}
    assert 20240229 in by_key
    assert by_key[20261220][3] == 1
    assert by_key[20261220][11] == 1
    assert by_key[20261221][3] == 2
    assert by_key[20261221][9] == "Q4"
    assert by_key[20261221][11] == 0


def test_scd2_customer_action_classification() -> None:
    existing = {
        "customer_key": 1,
        "customer_id": "C0001",
        "customer_name": "Pooja 1",
        "email": "pooja1@example.com",
        "city": "Mysuru",
        "state": "Karnataka",
    }
    assert (
        m2_db.check_scd2_customer_action(
            existing,
            {
                "customer_name": "Pooja 1",
                "email": "pooja1@example.com",
                "city": "Mysuru",
                "state": "Karnataka",
            },
        )
        == "noop"
    )
    assert (
        m2_db.check_scd2_customer_action(
            existing,
            {
                "customer_name": "Pooja 1",
                "email": "pooja.new@example.com",
                "city": "Mysuru",
                "state": "Karnataka",
            },
        )
        == "scd1_email"
    )
    assert (
        m2_db.check_scd2_customer_action(
            existing,
            {
                "customer_name": "Pooja 1",
                "email": "pooja1@example.com",
                "city": "Bengaluru",
                "state": "Karnataka",
            },
        )
        == "scd2_version"
    )
    assert m2_db.check_scd2_customer_action(None, existing) == "insert_new"


def test_prepare_fact_sales_records_and_fk_checks() -> None:
    sales_df = pd.DataFrame(
        [
            {
                "transaction_id": "T00001",
                "customer_id": "C0001",
                "product_id": "P0001",
                "store_id": "S001",
                "transaction_date": "2025-01-02",
                "quantity": 2,
                "unit_price": 1500,
                "discount": 150.0,
                "gross_sales": 3000.00,
                "net_sales": 2850.00,
                "payment_mode": "UPI",
            },
            {
                "transaction_id": "T00001",
                "customer_id": "C0001",
                "product_id": "P0002",
                "store_id": "S001",
                "transaction_date": "2025-01-02",
                "quantity": 1,
                "unit_price": 500,
                "discount": 0.0,
                "gross_sales": 500.00,
                "net_sales": 500.00,
                "payment_mode": "UPI",
            },
        ]
    )

    records = m2_db.prepare_fact_sales_records(
        sales_df=sales_df,
        customer_key_map={"C0001": 10},
        product_key_map={"P0001": 20, "P0002": 21},
        store_key_map={"S001": 30},
        date_key_set={20250102},
    )
    assert len(records) == 2
    assert records[0] == (
        "T00001",
        10,
        20,
        30,
        20250102,
        2,
        Decimal("1500.00"),
        Decimal("150.00"),
        Decimal("3000.00"),
        Decimal("2850.00"),
        "UPI",
    )
    assert records[1][2] == 21

    with pytest.raises(KeyError, match="Missing Dim_Product surrogate key"):
        m2_db.prepare_fact_sales_records(
            sales_df=sales_df,
            customer_key_map={"C0001": 10},
            product_key_map={"P0001": 20},
            store_key_map={"S001": 30},
            date_key_set={20250102},
        )
