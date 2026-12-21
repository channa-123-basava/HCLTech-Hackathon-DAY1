# Member 2 — Data Warehouse Integration Gap Report

**Author:** Siddiq (Member 2 — Data Cleaning, Transformation & Warehouse Enhancements)  
**Comparison Scope:** Member 3 canonical implementation (`origin/main` commit `03b4359`) vs. Hackathon Star Schema & Data Quality Requirements

---

## 1. Canonical Member 3 Files Inspected (Untouched)

- `database/create_database.sql`
- `database/create_tables.sql`
- `database/load_data.py`
- `database/generate_architecture.py`
- `documentation/database_design.md`
- `documentation/architecture.png`

All six canonical Member 3 files remain unmodified. Member 2 enhancements, proposed migrations, and validation queries are isolated cleanly under `database/member2/`.

---

## 2. Schema & Pipeline Comparison Matrix

| Component | Member 3 Canonical (`create_tables.sql` / `load_data.py`) | Hackathon / Member 2 Target Requirement | Risk / Impact | Proposed Resolution |
|---|---|---|---|---|
| **Database Name** | `retail_sales_dwh` | `Retail_Sales_DWH` (identical on Windows MySQL with `lower_case_table_names=1`) | Running prototype DDL on same server could collide with existing Member 3 tables | Never drop/reset shared DB; apply safe `ALTER TABLE` migration after team review or validate against isolated schema |
| **Dim_Customer (SCD Type 2)** | `customer_id VARCHAR(10) UNIQUE`; no `effective_start_date`, `effective_end_date`, `is_current` | Surrogate `customer_key`, business `customer_id` (non-unique), plus `effective_start_date`, `effective_end_date`, `is_current` | Cannot retain historical customer versions; `UNIQUE(customer_id)` blocks inserting new SCD2 rows | Drop `UNIQUE(customer_id)`, widen `VARCHAR`, add SCD2 columns + `(customer_id, effective_start_date)` unique key + `sp_upsert_customer_scd2` |
| **Dim_Product** | `product_id VARCHAR(10) UNIQUE`, nullable `product_name`/`category`/`unit_price`/`supplier_name`, no category index | `NOT NULL` validated attributes, `CHECK (unit_price > 0)`, `idx_dim_product_category` | Allows unvalidated nulls or non-positive catalog prices if loaded manually | Add `NOT NULL` constraints, `CHECK (unit_price > 0)`, and category index via migration |
| **Dim_Store** | `store_id VARCHAR(10) UNIQUE`, nullable fields, no geography index | `NOT NULL` store attributes + `idx_dim_store_location (state, city)` | Slow store/state rollup filtering at scale | Add `NOT NULL` constraints and `(state, city)` composite index |
| **Dim_Date** | `day, month, month_name, quarter, year`; populated only for `sales.min()..max()` (`730` rows, `2024-01-01`..`2025-12-30`) | Full calendar attributes (`day_of_week`, `day_name`, `week_of_year`, `quarter_name`, `is_weekend`) covering `2022`–`2026` (`1,826` rows) | Missing 2022–2023 customer registration dates and `2025-12-31`; lacks weekend/weekday flags | Extend `Dim_Date` columns and backfill via `seed_date_dimension.sql` |
| **Fact_Sales Grain (`transaction_id`)** | **`transaction_id VARCHAR(20) NOT NULL UNIQUE`** | **One row per product line in a transaction**; `transaction_id` MUST NOT be unique alone | **CRITICAL BLOCKER:** Rejects any multi-product basket sharing one `transaction_id` | Drop `UNIQUE` constraint on `transaction_id`; retain `sales_key` surrogate PK and index `(transaction_id, product_key)` |
| **Fact_Sales Financial Columns** | Names column `unit_price`; **omits `gross_sales`**; loads Python `float()` values | `unit_price_at_sale DECIMAL(12, 2)`, `gross_sales DECIMAL(14, 2)`, `net_sales DECIMAL(14, 2)` | Missing `gross_sales` column in DB; `float` conversion risks rounding drift | Rename/add `unit_price_at_sale` + `gross_sales`, backfill `ROUND(quantity * unit_price_at_sale, 2)`, bind via `Decimal` |
| **Fact_Sales Constraints & Indexes** | FKs present; lacks `CHECK` constraints and `(date_key, store_key)` composite index | `CHECK` constraints on `quantity > 0`, `unit_price_at_sale > 0`, `discount >= 0`, `net_sales >= 0` + composite indexes | Invalid manual inserts or slow date+store analytical scans | Add `CHECK` constraints and `idx_fact_sales_date_store`, `idx_fact_sales_payment` |
| **Cleaned Input Counts & Contract** | Member 3 doc cites `9,985` `cleaned_sales.csv` rows (before `T00111` discount rule) and `10` columns | Member 2 updated `cleaned_sales.csv` has **`9,986` rows** (`T00111` discount imputed `0.00`) and **`11` columns** (`gross_sales` added) | Member 3's `load_data.py` uses `itertuples()` by column name so extra `gross_sales` does not crash it, though `gross_sales` is ignored until table migration; `load_data.py` also uses interactive `getpass()` & `user="root"` | Update shared loader (with Member 3 approval) to read `.env` credentials, load `gross_sales`, use `Decimal`, and support `T00111` (`9,986` rows) |

---

## 3. Fact_Sales Composite Uniqueness Verification Note

Before proposing any composite uniqueness key on `Fact_Sales`, we verified the actual source data in `data/cleaned/cleaned_sales.csv`:
- **Total rows:** `9,986`
- **Unique `(transaction_id, product_id)` combinations:** `9,986` (`0` duplicates)
- **Design recommendation:** Use `sales_key BIGINT AUTO_INCREMENT PRIMARY KEY` as the surrogate key. A unique index on `(transaction_id, product_key)` accurately reflects the current source data's one-SKU-per-transaction-line grain, while a **non-unique** composite index `INDEX (transaction_id, product_key)` should be used if future POS receipts ever allow two separate line items for the same SKU (requiring a `line_number` column).

---

## 4. Safe Integration Recommendation (Requires Team / Member 3 Approval)

1. Keep Member 3's canonical `database/create_tables.sql` and `database/load_data.py` untouched on `day01/member2-etl-warehouse`.
2. Review [`proposed_schema_migration.sql`](proposed_schema_migration.sql) and [`scd_type2_proposal.sql`](scd_type2_proposal.sql) with Member 3 and the Team Leader before applying `ALTER TABLE` statements to the shared `retail_sales_dwh` database.
3. Adopt `.env`-based credential configuration (`.env.example`) in the shared loader rather than interactive `root` password prompts.
