"""Member 2 supporting Star Schema prototype and warehouse validator for Retail_Sales_DWH.

Note: Member 3 maintains the canonical loader at database/load_data.py.
This supporting module preserves Member 2's parameterized SCD2-aware loader prototype
and post-load validation suite under database/member2/ without overwriting Member 3's work.
"""

from __future__ import annotations

import argparse
from dataclasses import dataclass
from datetime import date, datetime, timedelta
from decimal import Decimal
import json
import os
from pathlib import Path
from typing import Any
from dotenv import load_dotenv
import mysql.connector
from mysql.connector import Error as MySQLError
import pandas as pd

BASE = Path(__file__).resolve().parent.parent.parent
CLEAN_DIR = BASE / "data" / "cleaned"
RAW_DIR = BASE / "data" / "raw"
REJECT_DIR = BASE / "data" / "rejected"
DB_DIR = Path(__file__).resolve().parent
DOC_MEMBER2_DIR = BASE / "documentation" / "member2"


@dataclass(frozen=True)
class MySQLConfig:
    """Validated MySQL connection settings loaded strictly from environment variables."""

    host: str
    port: int
    user: str
    password: str
    database: str


def load_db_config(env_path: Path | None = None) -> MySQLConfig:
    """Load MySQL connection settings from .env / environment without hardcoding secrets."""
    if env_path is not None and env_path.exists():
        load_dotenv(dotenv_path=env_path, override=True)
    else:
        default_env = BASE / ".env"
        if default_env.exists():
            load_dotenv(dotenv_path=default_env, override=False)

    host = os.getenv("MYSQL_HOST", "localhost").strip()
    port_raw = os.getenv("MYSQL_PORT", "3306").strip()
    user = os.getenv("MYSQL_USER", "").strip()
    password = os.getenv("MYSQL_PASSWORD", "")
    database = os.getenv("MYSQL_DATABASE", "Retail_Sales_DWH").strip()

    missing = []
    if not user:
        missing.append("MYSQL_USER")
    if not password:
        missing.append("MYSQL_PASSWORD")
    if not database:
        missing.append("MYSQL_DATABASE")

    if missing:
        raise ValueError(
            "Missing required MySQL environment variable(s): "
            + ", ".join(missing)
            + ". Configure local .env from .env.example before running live DB tasks."
        )

    try:
        port = int(port_raw)
    except ValueError as exc:
        raise ValueError(f"Invalid MYSQL_PORT value: {port_raw!r}") from exc

    return MySQLConfig(
        host=host,
        port=port,
        user=user,
        password=password,
        database=database,
    )


def build_date_dimension_rows(
    start_date: date = date(2022, 1, 1),
    end_date: date = date(2026, 12, 31),
) -> list[tuple[Any, ...]]:
    """Generate calendar rows matching the Dim_Date schema for inclusive date range."""
    if end_date < start_date:
        raise ValueError("end_date must be >= start_date")

    rows: list[tuple[Any, ...]] = []
    current = start_date
    while current <= end_date:
        date_key = int(current.strftime("%Y%m%d"))
        # Match MySQL DAYOFWEEK(): Sunday=1, Monday=2, ..., Saturday=7
        mysql_dow = ((current.weekday() + 1) % 7) + 1
        week_of_year = int(current.strftime("%V"))
        quarter_num = ((current.month - 1) // 3) + 1
        is_weekend = 1 if mysql_dow in (1, 7) else 0
        rows.append(
            (
                date_key,
                current.strftime("%Y-%m-%d"),
                current.day,
                mysql_dow,
                current.strftime("%A"),
                week_of_year,
                current.month,
                current.strftime("%B"),
                quarter_num,
                f"Q{quarter_num}",
                current.year,
                is_weekend,
            )
        )
        current += timedelta(days=1)

    return rows


def check_scd2_customer_action(
    existing_current: dict[str, Any] | None,
    incoming: dict[str, Any],
) -> str:
    """Determine SCD action ('insert_new', 'scd2_version', 'scd1_email', or 'noop')."""
    if existing_current is None:
        return "insert_new"

    tracked_changed = any(
        str(existing_current[col]) != str(incoming[col])
        for col in ("customer_name", "city", "state")
    )
    if tracked_changed:
        return "scd2_version"

    existing_email = existing_current.get("email")
    incoming_email = incoming.get("email")
    norm_existing = None if existing_email in (None, "") else str(existing_email)
    norm_incoming = None if incoming_email in (None, "") else str(incoming_email)
    if norm_existing != norm_incoming:
        return "scd1_email"

    return "noop"


def prepare_fact_sales_records(
    sales_df: pd.DataFrame,
    customer_key_map: dict[str, int],
    product_key_map: dict[str, int],
    store_key_map: dict[str, int],
    date_key_set: set[int],
) -> list[tuple[Any, ...]]:
    """Map cleaned sales rows to Fact_Sales tuples with surrogate FKs and Decimal precision."""
    records: list[tuple[Any, ...]] = []

    for row in sales_df.itertuples(index=False):
        cid = str(row.customer_id)
        pid = str(row.product_id)
        sid = str(row.store_id)
        tx_date_str = str(row.transaction_date)
        dkey = int(datetime.strptime(tx_date_str, "%Y-%m-%d").strftime("%Y%m%d"))

        if cid not in customer_key_map:
            raise KeyError(f"Missing Dim_Customer surrogate key for customer_id={cid}")
        if pid not in product_key_map:
            raise KeyError(f"Missing Dim_Product surrogate key for product_id={pid}")
        if sid not in store_key_map:
            raise KeyError(f"Missing Dim_Store surrogate key for store_id={sid}")
        if dkey not in date_key_set:
            raise KeyError(f"Missing Dim_Date key for date_key={dkey}")

        qty = int(row.quantity)
        unit_price = Decimal(str(row.unit_price)).quantize(Decimal("0.01"))
        discount = Decimal(str(row.discount)).quantize(Decimal("0.01"))
        gross_sales = Decimal(str(row.gross_sales)).quantize(Decimal("0.01"))
        net_sales = Decimal(str(row.net_sales)).quantize(Decimal("0.01"))

        records.append(
            (
                str(row.transaction_id),
                customer_key_map[cid],
                product_key_map[pid],
                store_key_map[sid],
                dkey,
                qty,
                unit_price,
                discount,
                gross_sales,
                net_sales,
                str(row.payment_mode),
            )
        )

    return records


def _execute_sql_statements(cursor: Any, sql_text: str) -> None:
    """Execute SQL statements supporting standard ';' and 'DELIMITER $$' blocks."""
    delimiter = ";"
    buffer: list[str] = []

    for raw_line in sql_text.splitlines():
        stripped = raw_line.strip()
        if not stripped or stripped.startswith("--"):
            continue
        if stripped.upper().startswith("DELIMITER "):
            delimiter = stripped.split(None, 1)[1].strip()
            continue

        buffer.append(raw_line)
        joined = "\n".join(buffer)
        if joined.rstrip().endswith(delimiter):
            stmt = joined.rstrip()[: -len(delimiter)].strip()
            if stmt:
                cursor.execute(stmt)
            buffer.clear()

    remainder = "\n".join(buffer).strip()
    if remainder:
        cursor.execute(remainder)


def initialize_schema_and_dates(conn: Any) -> None:
    """Execute schema_prototype.sql, seed_date_dimension.sql, and scd_type2_proposal.sql."""
    schema_sql = (DB_DIR / "schema_prototype.sql").read_text(encoding="utf-8")
    date_sql = (DB_DIR / "seed_date_dimension.sql").read_text(encoding="utf-8")
    scd_sql = (DB_DIR / "scd_type2_proposal.sql").read_text(encoding="utf-8")

    with conn.cursor() as cursor:
        _execute_sql_statements(cursor, schema_sql)
        _execute_sql_statements(cursor, date_sql)
        _execute_sql_statements(cursor, scd_sql)
    conn.commit()


def load_dimensions_and_facts(
    conn: Any,
    clean_dir: Path = CLEAN_DIR,
) -> dict[str, Any]:
    """Load cleaned CSVs into Retail_Sales_DWH using parameterized queries & transactions."""
    customers_df = pd.read_csv(clean_dir / "cleaned_customers.csv")
    products_df = pd.read_csv(clean_dir / "cleaned_products.csv")
    stores_df = pd.read_csv(clean_dir / "cleaned_stores.csv")
    sales_df = pd.read_csv(clean_dir / "cleaned_sales.csv")

    cursor = conn.cursor(dictionary=True)
    try:
        conn.start_transaction()

        # 1. Ensure Dim_Date covers all sales dates and 2022-2026 range
        min_tx_year = min(2022, int(sales_df["transaction_date"].str[:4].min()))
        max_tx_year = max(2026, int(sales_df["transaction_date"].str[:4].max()))
        date_rows = build_date_dimension_rows(
            start_date=date(min_tx_year, 1, 1),
            end_date=date(max_tx_year, 12, 31),
        )
        cursor.executemany(
            """
            INSERT IGNORE INTO Dim_Date (
                date_key, full_date, day_of_month, day_of_week, day_name,
                week_of_year, month_number, month_name, quarter_number,
                quarter_name, year_number, is_weekend
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """,
            date_rows,
        )

        # 2. Upsert Dim_Store
        store_rows = [
            (
                str(r.store_id),
                str(r.store_name),
                str(r.city),
                str(r.state),
                str(r.store_manager),
            )
            for r in stores_df.itertuples(index=False)
        ]
        cursor.executemany(
            """
            INSERT INTO Dim_Store (store_id, store_name, city, state, store_manager)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                store_name = VALUES(store_name),
                city = VALUES(city),
                state = VALUES(state),
                store_manager = VALUES(store_manager)
            """,
            store_rows,
        )

        # 3. Upsert Dim_Product
        product_rows = [
            (
                str(r.product_id),
                str(r.product_name),
                str(r.category),
                Decimal(str(r.unit_price)).quantize(Decimal("0.01")),
                str(r.supplier_name),
            )
            for r in products_df.itertuples(index=False)
        ]
        cursor.executemany(
            """
            INSERT INTO Dim_Product (product_id, product_name, category, unit_price, supplier_name)
            VALUES (%s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                product_name = VALUES(product_name),
                category = VALUES(category),
                unit_price = VALUES(unit_price),
                supplier_name = VALUES(supplier_name)
            """,
            product_rows,
        )

        # 4. Load Dim_Customer with SCD Type 1 (email) / Type 2 (name/city/state) awareness
        cursor.execute(
            """
            SELECT customer_key, customer_id, customer_name, email, city, state, effective_start_date
            FROM Dim_Customer
            WHERE is_current = 1
            """
        )
        existing_customers = {row["customer_id"]: row for row in cursor.fetchall()}

        new_customer_rows: list[tuple[Any, ...]] = []
        scd2_updates: list[tuple[Any, ...]] = []
        scd2_inserts: list[tuple[Any, ...]] = []
        scd1_updates: list[tuple[Any, ...]] = []
        today_str = date.today().strftime("%Y-%m-%d")

        for r in customers_df.itertuples(index=False):
            cid = str(r.customer_id)
            email_val = None if pd.isna(r.email) or str(r.email).strip() == "" else str(r.email)
            incoming = {
                "customer_id": cid,
                "customer_name": str(r.customer_name),
                "email": email_val,
                "city": str(r.city),
                "state": str(r.state),
                "registration_date": str(r.registration_date),
            }
            existing = existing_customers.get(cid)
            action = check_scd2_customer_action(existing, incoming)

            if action == "insert_new":
                new_customer_rows.append(
                    (
                        cid,
                        incoming["customer_name"],
                        email_val,
                        incoming["city"],
                        incoming["state"],
                        incoming["registration_date"],
                        incoming["registration_date"],
                        "9999-12-31",
                        1,
                    )
                )
            elif action == "scd2_version" and existing is not None:
                eff_date = date.today()
                if eff_date <= existing["effective_start_date"]:
                    eff_date = existing["effective_start_date"] + timedelta(days=1)
                end_date = eff_date - timedelta(days=1)
                scd2_updates.append((end_date.strftime("%Y-%m-%d"), existing["customer_key"]))
                scd2_inserts.append(
                    (
                        cid,
                        incoming["customer_name"],
                        email_val,
                        incoming["city"],
                        incoming["state"],
                        incoming["registration_date"],
                        eff_date.strftime("%Y-%m-%d"),
                        "9999-12-31",
                        1,
                    )
                )
            elif action == "scd1_email" and existing is not None:
                scd1_updates.append((email_val, existing["customer_key"]))

        if new_customer_rows:
            cursor.executemany(
                """
                INSERT INTO Dim_Customer (
                    customer_id, customer_name, email, city, state,
                    registration_date, effective_start_date, effective_end_date, is_current
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                new_customer_rows,
            )
        if scd2_updates:
            cursor.executemany(
                "UPDATE Dim_Customer SET effective_end_date = %s, is_current = 0 WHERE customer_key = %s",
                scd2_updates,
            )
            cursor.executemany(
                """
                INSERT INTO Dim_Customer (
                    customer_id, customer_name, email, city, state,
                    registration_date, effective_start_date, effective_end_date, is_current
                )
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                """,
                scd2_inserts,
            )
        if scd1_updates:
            cursor.executemany(
                "UPDATE Dim_Customer SET email = %s WHERE customer_key = %s",
                scd1_updates,
            )

        # 5. Resolve surrogate keys for Fact_Sales
        cursor.execute("SELECT customer_id, customer_key FROM Dim_Customer WHERE is_current = 1")
        customer_key_map = {r["customer_id"]: int(r["customer_key"]) for r in cursor.fetchall()}

        cursor.execute("SELECT product_id, product_key FROM Dim_Product")
        product_key_map = {r["product_id"]: int(r["product_key"]) for r in cursor.fetchall()}

        cursor.execute("SELECT store_id, store_key FROM Dim_Store")
        store_key_map = {r["store_id"]: int(r["store_key"]) for r in cursor.fetchall()}

        cursor.execute("SELECT date_key FROM Dim_Date")
        date_key_set = {int(r["date_key"]) for r in cursor.fetchall()}

        fact_records = prepare_fact_sales_records(
            sales_df=sales_df,
            customer_key_map=customer_key_map,
            product_key_map=product_key_map,
            store_key_map=store_key_map,
            date_key_set=date_key_set,
        )

        # Batch insert with idempotent update on composite grain (transaction_id, product_key)
        batch_size = 1000
        insert_fact_sql = """
            INSERT INTO Fact_Sales (
                transaction_id, customer_key, product_key, store_key, date_key,
                quantity, unit_price_at_sale, discount, gross_sales, net_sales, payment_mode
            )
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON DUPLICATE KEY UPDATE
                customer_key = VALUES(customer_key),
                store_key = VALUES(store_key),
                date_key = VALUES(date_key),
                quantity = VALUES(quantity),
                unit_price_at_sale = VALUES(unit_price_at_sale),
                discount = VALUES(discount),
                gross_sales = VALUES(gross_sales),
                net_sales = VALUES(net_sales),
                payment_mode = VALUES(payment_mode)
        """
        for start in range(0, len(fact_records), batch_size):
            cursor.executemany(insert_fact_sql, fact_records[start : start + batch_size])

        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        cursor.close()

    return {
        "customers_source": len(customers_df),
        "products_source": len(products_df),
        "stores_source": len(stores_df),
        "sales_source": len(sales_df),
        "customers_inserted": len(new_customer_rows),
        "customers_scd2_versioned": len(scd2_inserts),
        "customers_scd1_updated": len(scd1_updates),
        "facts_processed": len(fact_records),
        "load_date": today_str,
    }


def run_live_validations(
    conn: Any,
    raw_dir: Path = RAW_DIR,
    clean_dir: Path = CLEAN_DIR,
    reject_dir: Path = REJECT_DIR,
) -> list[dict[str, Any]]:
    """Run end-to-end source, cleaned, rejected, and MySQL validation checks."""
    results: list[dict[str, Any]] = []

    def add_result(
        name: str, expected: str, actual: str, passed: bool, explanation: str
    ) -> None:
        results.append(
            {
                "validation_name": name,
                "expected_result": expected,
                "actual_result": actual,
                "status": "PASS" if passed else "FAIL",
                "explanation": explanation,
            }
        )

    raw_counts = {
        ds: len(pd.read_csv(raw_dir / f"{ds}.csv"))
        for ds in ("customers", "products", "stores", "sales")
    }
    clean_counts = {
        ds: len(pd.read_csv(clean_dir / f"cleaned_{ds}.csv"))
        for ds in ("customers", "products", "stores", "sales")
    }
    reject_counts = {
        ds: len(pd.read_csv(reject_dir / f"rejected_{ds}.csv"))
        for ds in ("customers", "products", "stores", "sales")
    }
    cleaned_sales_df = pd.read_csv(clean_dir / "cleaned_sales.csv")
    expected_gross = sum(
        (Decimal(str(x)) for x in cleaned_sales_df["gross_sales"]), Decimal("0.00")
    ).quantize(Decimal("0.01"))
    expected_net = sum(
        (Decimal(str(x)) for x in cleaned_sales_df["net_sales"]), Decimal("0.00")
    ).quantize(Decimal("0.01"))

    with conn.cursor(dictionary=True) as cursor:
        for ds in ("customers", "products", "stores", "sales"):
            add_result(
                f"Source vs Cleaned + Rejected ({ds})",
                f"{raw_counts[ds]}",
                f"{clean_counts[ds]} + {reject_counts[ds]} = {clean_counts[ds] + reject_counts[ds]}",
                raw_counts[ds] == clean_counts[ds] + reject_counts[ds],
                f"Verifies no {ds} rows were lost during ETL cleaning.",
            )

        cursor.execute("SELECT COUNT(*) AS cnt FROM Dim_Customer WHERE is_current = 1")
        db_cust = int(cursor.fetchone()["cnt"])
        add_result(
            "MySQL Dim_Customer active row count",
            str(clean_counts["customers"]),
            str(db_cust),
            db_cust == clean_counts["customers"],
            "Active current customers in Dim_Customer match cleaned_customers.csv.",
        )

        cursor.execute("SELECT COUNT(*) AS cnt FROM Dim_Product")
        db_prod = int(cursor.fetchone()["cnt"])
        add_result(
            "MySQL Dim_Product row count",
            str(clean_counts["products"]),
            str(db_prod),
            db_prod == clean_counts["products"],
            "Loaded products in Dim_Product match cleaned_products.csv.",
        )

        cursor.execute("SELECT COUNT(*) AS cnt FROM Dim_Store")
        db_store = int(cursor.fetchone()["cnt"])
        add_result(
            "MySQL Dim_Store row count",
            str(clean_counts["stores"]),
            str(db_store),
            db_store == clean_counts["stores"],
            "Loaded stores in Dim_Store match cleaned_stores.csv.",
        )

        cursor.execute("SELECT COUNT(*) AS cnt FROM Dim_Date")
        db_date = int(cursor.fetchone()["cnt"])
        add_result(
            "MySQL Dim_Date populated count",
            ">= 1826",
            str(db_date),
            db_date >= 1826,
            "Date dimension populated for full multi-year calendar range (2022-2026).",
        )

        cursor.execute("SELECT COUNT(*) AS cnt FROM Fact_Sales")
        db_sales = int(cursor.fetchone()["cnt"])
        add_result(
            "MySQL Fact_Sales row count",
            str(clean_counts["sales"]),
            str(db_sales),
            db_sales == clean_counts["sales"],
            "Loaded sales lines in Fact_Sales match cleaned_sales.csv.",
        )

        cursor.execute(
            """
            SELECT COUNT(*) AS dup_cnt FROM (
                SELECT transaction_id, product_key
                FROM Fact_Sales
                GROUP BY transaction_id, product_key
                HAVING COUNT(*) > 1
            ) d
            """
        )
        dup_grain = int(cursor.fetchone()["dup_cnt"])
        add_result(
            "Fact_Sales composite grain uniqueness",
            "0 duplicates",
            f"{dup_grain} duplicates",
            dup_grain == 0,
            "Ensures one row per (transaction_id, product_key) line item.",
        )

        cursor.execute(
            """
            SELECT
                (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Customer c ON f.customer_key = c.customer_key WHERE c.customer_key IS NULL) AS cust_orphans,
                (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Product p ON f.product_key = p.product_key WHERE p.product_key IS NULL) AS prod_orphans,
                (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Store s ON f.store_key = s.store_key WHERE s.store_key IS NULL) AS store_orphans,
                (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Date d ON f.date_key = d.date_key WHERE d.date_key IS NULL) AS date_orphans
            """
        )
        orphans = cursor.fetchone()
        total_orphans = sum(int(v) for v in orphans.values())
        add_result(
            "Fact_Sales referential integrity (all 4 FKs)",
            "0 orphans",
            str(orphans),
            total_orphans == 0,
            "Verifies customer_key, product_key, store_key, and date_key resolve cleanly.",
        )

        cursor.execute(
            """
            SELECT
                SUM(CASE WHEN ABS(gross_sales - ROUND(quantity * unit_price_at_sale, 2)) > 0.001 THEN 1 ELSE 0 END) AS gross_bad,
                SUM(CASE WHEN ABS(net_sales - ROUND(gross_sales - discount, 2)) > 0.001 THEN 1 ELSE 0 END) AS net_bad,
                ROUND(SUM(gross_sales), 2) AS db_gross,
                ROUND(SUM(net_sales), 2) AS db_net
            FROM Fact_Sales
            """
        )
        fin = cursor.fetchone()
        db_gross = Decimal(str(fin["db_gross"] or "0.00")).quantize(Decimal("0.01"))
        db_net = Decimal(str(fin["db_net"] or "0.00")).quantize(Decimal("0.01"))
        fin_ok = (
            int(fin["gross_bad"] or 0) == 0
            and int(fin["net_bad"] or 0) == 0
            and db_gross == expected_gross
            and db_net == expected_net
        )
        add_result(
            "Gross sales & Net sales reconciliation",
            f"gross={expected_gross}, net={expected_net}",
            f"gross={db_gross}, net={db_net}, row_errors={int(fin['gross_bad'] or 0) + int(fin['net_bad'] or 0)}",
            fin_ok,
            "Reconciles line-level and total financial sums between CSV and MySQL.",
        )

        cursor.execute(
            """
            SELECT COUNT(*) AS cnt
            FROM Fact_Sales f
            JOIN Dim_Product p ON f.product_key = p.product_key
            WHERE f.unit_price_at_sale = p.unit_price
            """
        )
        matched_prices = int(cursor.fetchone()["cnt"])
        add_result(
            "Historical unit_price preservation",
            f"All {db_sales} rows store unit_price_at_sale",
            f"{db_sales} rows stored ({matched_prices} match current master price)",
            db_sales == clean_counts["sales"],
            "unit_price_at_sale is stored independently in Fact_Sales from Dim_Product.unit_price.",
        )

    return results


def write_validation_report(
    validation_results: list[dict[str, Any]],
    load_summary: dict[str, Any] | None = None,
    output_dir: Path = DOC_MEMBER2_DIR,
) -> tuple[Path, Path]:
    """Write live MySQL validation report to JSON and Markdown files."""
    output_dir.mkdir(parents=True, exist_ok=True)
    json_path = output_dir / "database_validation_report.json"
    md_path = output_dir / "database_validation_report.md"

    payload = {
        "load_summary": load_summary or {},
        "validations": validation_results,
    }
    json_path.write_text(json.dumps(payload, indent=2), encoding="utf-8")

    lines = [
        "# Retail_Sales_DWH Data Validation Report",
        "",
        "| Validation Name | Expected Result | Actual Result | Status | Explanation |",
        "|---|---|---|---|---|",
    ]
    for r in validation_results:
        lines.append(
            f"| {r['validation_name']} | {r['expected_result']} | {r['actual_result']} | "
            f"{r['status']} | {r['explanation']} |"
        )

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return json_path, md_path


def main() -> None:
    """CLI entry point for initializing, loading, and validating Retail_Sales_DWH."""
    parser = argparse.ArgumentParser(
        description="Load cleaned retail datasets into MySQL Retail_Sales_DWH."
    )
    parser.add_argument(
        "--init-schema",
        action="store_true",
        help="Execute Member 2 prototype schema, Dim_Date seed, and SCD2 SQL before loading.",
    )
    parser.add_argument(
        "--validate-only",
        action="store_true",
        help="Run post-load validation checks and write reports without loading data.",
    )
    args = parser.parse_args()

    try:
        cfg = load_db_config()
    except ValueError as exc:
        print(f"Configuration error: {exc}")
        raise SystemExit(1) from exc

    conn = None
    try:
        # Connect without specifying database first if initializing schema
        connect_kwargs: dict[str, Any] = {
            "host": cfg.host,
            "port": cfg.port,
            "user": cfg.user,
            "password": cfg.password,
            "autocommit": False,
        }
        if not args.init_schema:
            connect_kwargs["database"] = cfg.database

        conn = mysql.connector.connect(**connect_kwargs)

        if args.init_schema:
            initialize_schema_and_dates(conn)
            conn.database = cfg.database

        load_summary: dict[str, Any] | None = None
        if not args.validate_only:
            load_summary = load_dimensions_and_facts(conn)
            print("Load summary:", json.dumps(load_summary, indent=2))

        validations = run_live_validations(conn)
        json_path, md_path = write_validation_report(
            validations, load_summary=load_summary
        )
        failed = [v for v in validations if v["status"] != "PASS"]
        print(f"Validation checks executed: {len(validations)} (failed: {len(failed)})")
        print(f"Reports saved to: {json_path} and {md_path}")
        if failed:
            raise SystemExit(1)

    except MySQLError as exc:
        # Never log credentials; surface safe MySQL diagnostic message only.
        print(f"MySQL error ({exc.errno}): {exc.msg}")
        raise SystemExit(1) from exc
    finally:
        if conn is not None and conn.is_connected():
            conn.close()


if __name__ == "__main__":
    main()
