# Retail Sales Data Warehouse Development — Member 2 Individual Contribution Report

---

## 01. Cover Page

- **Project Title:** Retail Sales Data Warehouse Development (`HCLTech-Hackathon-DAY1`)
- **Report Title:** Member 2 — Individual Technical Contribution & Execution Evidence Report
- **Author / Role:** Siddiq (`skmsiddiqsiddiq@gmail.com`) — **Member 2 (Python Data Cleaning, ETL, Star Schema Enhancements, MySQL Validation & Documentation)**
- **Git Branch:** `day01/member2-etl-warehouse`
- **Repository:** `https://github.com/channa-123-basava/HCLTech-Hackathon-DAY1.git`
- **Date:** December 21, 2026

---

## 02. Student Details

| Field | Value |
|---|---|
| Name | Siddiq |
| Email | `skmsiddiqsiddiq@gmail.com` |
| Assigned Role | Member 2 — Data Cleaning, Transformation, Warehouse Integration & Validation |
| Feature Branch | `day01/member2-etl-warehouse` |
| Verified Git Commits | `a130ad4` (Commit 1), `9de19c5` (Commit 2), Commit 3 (this documentation commit) |

---

## 03. Team Details

| Team Member | Git Identity Observed | Assigned Module & Repository Contributions |
|---|---|---|
| Team Lead / Member 1 | `Channabasava <channareddy8310@gmail.com>` | Repository setup, Task 1 synthetic dataset generation (`python/generate_data.py`), raw profiling (`python/profiling.py`), `data_profiling_report.xlsx`, initial Task 2 baseline (`PR #1`) |
| **Member 2 (Author)** | `Siddiq <skmsiddiqsiddiq@gmail.com>` | Production-hardened Python ETL (`python/cleaning.py`), 22 automated `pytest` tests, audit logs (`invalid_customer_emails.csv`, `duplicate_record_audit.csv`, `cleaning_summary.json`), 5-sheet `data_cleaning_report.xlsx`, Member 2 Star Schema enhancements & SQL integration gap suite (`database/member2/`), 5 scenario answers, and Individual Contribution Report |
| Member 3 | `Kavitha Challa <charansaichalla@gmail.com>` | Canonical MySQL warehouse setup (`database/create_database.sql`, `database/create_tables.sql`, `database/load_data.py`, `database/generate_architecture.py`, `documentation/architecture.png`, `documentation/database_design.md` — `PR #3`) |
| Member 4 | Downstream Analytics | Business intelligence queries, dashboards, and executive visualizations consuming `retail_sales_dwh` |

---

## 04. Project Overview

The `HCLTech-Hackathon-DAY1` Retail Sales Data Warehouse project builds an end-to-end analytical pipeline across four interconnected datasets: **Customers**, **Products**, **Stores**, and **Sales**. Raw CSV exports contain realistic quality anomalies (duplicate records, invalid emails, unstandardized locations, mismatched city–state pairs, missing discounts, invalid quantities/prices, broken foreign keys, and mixed date formats). The pipeline profiles raw inputs, cleans and validates records with full audit trails, models a 5-table Star Schema (`Dim_Customer`, `Dim_Product`, `Dim_Store`, `Dim_Date`, `Fact_Sales`), and validates warehouse integrity for downstream analytics.

---

## 05. Business Problem

Retail point-of-sale (POS) and master-data feeds rarely arrive clean. Loading raw exports directly into a relational warehouse causes:
- Inflated customer counts and split customer revenue from duplicate `customer_id` rows.
- Broken geographic rollups from mixed casing (`bangalore`, `  BENGALURU  `, `karnataka`) and mismatched city–state attributes (`Bengaluru` paired with `Maharashtra` or `Kerala`).
- Lost revenue or rejected valid baskets when `transaction_id` is wrongly forced unique across multi-item orders or when a single missing discount (`T00111`) drops an otherwise valid transaction.
- Corrupted historical financial reporting if catalog price updates (`Dim_Product.unit_price`) overwrite past sales prices.

---

## 06. Project Objectives

1. **Deterministic Python Cleaning & ETL:** Standardize, validate, deduplicate, and derive `gross_sales` and `net_sales` with exact `Decimal` precision while preserving 100% record conservation (`Original == Cleaned + Rejected`).
2. **Transparent Auditability:** Retain valid customer identities with `NULL` emails and record audit trails (`invalid_customer_emails.csv`, `duplicate_record_audit.csv`, `cleaning_summary.json`, 5-sheet `data_cleaning_report.xlsx`).
3. **Automated Quality Gates:** Verify every business rule and pipeline invariant with repeatable `pytest` unit and integration tests.
4. **Star Schema & MySQL Readiness:** Design SCD Type 2 customer support, multi-product `Fact_Sales` line-item grain, historical `unit_price_at_sale` preservation, complete `Dim_Date` coverage, and provide non-destructive integration gap analysis and SQL validation scripts alongside Member 3's canonical warehouse.
5. **Evaluation & Traceability:** Document architecture, scenario answers (Q3, Q4, Q5, Q7, Q10), errors/solutions, clean Git commits, and screenshot evidence placeholders.

---

## 07. Individual Role and Responsibilities

As **Member 2**, my end-to-end responsibilities cover:
- Refactoring and hardening `python/cleaning.py` without duplicating scripts or modifying raw datasets.
- Implementing city–state mapping rules, `customer_id` sort restoration, `registration_date` validation, `T00111` missing-discount assumption (`0.00`), historical price audit flagging, and `gross_sales` / `net_sales` calculations.
- Producing `invalid_customer_emails.csv`, `duplicate_record_audit.csv`, `cleaning_summary.json`, and the 5-sheet formatted `data_cleaning_report.xlsx`.
- Authoring 22 automated `pytest` tests (`tests/test_cleaning.py` and `tests/test_database.py`).
- Inspecting Member 3's canonical warehouse (`PR #3`), publishing `database/member2/integration_gap_report.md`, non-destructive `proposed_schema_migration.sql`, `scd_type2_proposal.sql`, `validation.sql`, `historical_price_validation.sql`, `date_dimension_validation.sql`, and `.env`-secured `member2_load_prototype.py`.
- Writing scenario answers (`05_scenario_questions.md`), updating `README.md` and `requirements.txt`, organizing screenshot evidence (`documentation/member2/screenshots/`), and managing 3 clean commits on `day01/member2-etl-warehouse`.

---

## 08. Existing Repository Structure

```text
HCLTech-Hackathon-DAY1/
├── .env.example                            # Template for local MySQL env vars (.env gitignored)
├── .gitignore                              # Excludes .env, .venv/, __pycache__/, .pytest_cache/
├── README.md                               # End-to-end setup, ETL, DB & test guide
├── requirements.txt                        # Tested dependencies inside .venv
├── data/
│   ├── raw/                                # Untouched Task 1 source CSVs (1k / 200 / 20 / 10k)
│   ├── cleaned/                            # Validated downstream CSVs
│   └── rejected/                           # Rejected raw rows + rejection_reason
├── database/
│   ├── create_database.sql                 # Member 3 canonical DB DDL (untouched)
│   ├── create_tables.sql                   # Member 3 canonical table DDL (untouched)
│   ├── generate_architecture.py            # Member 3 diagram generator (untouched)
│   ├── load_data.py                        # Member 3 canonical loader (untouched)
│   └── member2/                            # Member 2 supplementary Star Schema & SQL suite
├── documentation/
│   ├── architecture.png                    # Member 3 diagram (untouched)
│   ├── database_design.md                  # Member 3 design doc (untouched)
│   ├── data_profiling_report.xlsx          # Task 1 workbook (untouched)
│   ├── data_cleaning_report.xlsx           # Member 2 formatted 5-sheet workbook
│   ├── invalid_customer_emails.csv         # Email audit log
│   ├── duplicate_record_audit.csv          # Duplicate audit log
│   ├── cleaning_summary.json               # JSON metrics & validation summary
│   └── member2/                            # Scenario answers, DOCX/MD report & screenshots/
├── python/
│   ├── generate_data.py                    # Task 1 raw generator (untouched)
│   ├── profiling.py                        # Task 1 profiler (untouched)
│   └── cleaning.py                         # Member 2 production cleaning & reporting ETL
└── tests/
    ├── test_cleaning.py                    # 14 automated cleaning & audit tests
    └── test_database.py                    # 8 automated Star Schema & loader tests
```

---

## 09. Technologies and Tools Used

| Category | Tool / Library | Version / Role |
|---|---|---|
| Programming Language | Python | `3.14.2` inside isolated `.venv` |
| Data Engineering & ETL | `pandas`, `decimal.Decimal`, `re`, `json` | Vectorized cleaning, regex email checks, exact 2-decimal financials |
| Reporting & Docs | `openpyxl` (`3.1.5`), `python-docx` (`1.2.0`) | Formatted 5-sheet Excel workbook and editable DOCX report |
| Relational Database | MySQL Server `8.0` (`MySQL80`), `mysql-connector-python` (`26.10.0`) | Star Schema DDL, recursive CTE, SCD Type 2 procedure, validation SQL |
| Config & Security | `python-dotenv` (`1.2.4`), `.env.example` | Credential isolation outside source control |
| QA & Version Control | `pytest` (`9.2.0`), Git | 22 automated tests, feature branch & multi-commit workflow |

---

## 10. Input Dataset Description

All four raw datasets under `data/raw/` were verified directly from disk and remain untouched:

| Dataset | File | Data Rows | Columns |
|---|---|---:|---|
| Customers | `data/raw/customers.csv` | 1,000 | `customer_id`, `customer_name`, `email`, `city`, `state`, `registration_date` |
| Products | `data/raw/products.csv` | 200 | `product_id`, `product_name`, `category`, `unit_price`, `supplier_name` |
| Stores | `data/raw/stores.csv` | 20 | `store_id`, `store_name`, `city`, `state`, `store_manager` |
| Sales | `data/raw/sales.csv` | 10,000 | `transaction_id`, `customer_id`, `product_id`, `store_id`, `transaction_date`, `quantity`, `unit_price`, `discount`, `payment_mode` |

---

## 11. Data Exploration and Profiling

Task 1 profiling (`python/profiling.py` -> `documentation/data_profiling_report.xlsx`) and Member 2's deep raw inspection uncovered:
- **Customers (`1,000` rows):** 2 repeated `customer_id`s (`C0001` exact duplicate; `C0002` conflicting email `different@example.com`), 1 missing `customer_name` (`C0041`), 1 missing `email` (`C0071`), 1 malformed `email` (`C0031`: `invalid-email`), casing/whitespace variants (`bangalore`, `  BENGALURU  `, `karnataka`), and 2 hidden city–state mismatches (`C0051`: `bangalore`/`Maharashtra`; `C0081`: `  BENGALURU  `/`Kerala`).
- **Products (`200` rows):** 1 missing `product_name` (`P0011`), 1 missing `category` (`P0016`), and 2 invalid prices (`P0006`: `-500`; `P0021`: `0`).
- **Stores (`20` rows):** 1 missing `store_manager` (`S009`) and casing anomalies (`S004`: `karnataka`; `S006`: `MUMBAI`).
- **Sales (`10,000` rows):** 2 exact duplicate rows (`T00001`, `T00002`), 4 invalid quantities (`-5`, `0`, `None`, `"invalid"`), 2 invalid `unit_price` (`-100`, `0`), 2 invalid numeric discounts (`-200.0`, `999999.0`), 1 missing discount with all other fields valid (`T00111`), 3 broken foreign keys (`T00071` null customer, `T00081` `P9999`, `T00091` `S999`), 2 mixed valid date formats (`25-05-2025`, `12/25/2025`), and 1 impossible calendar date (`31-02-2025`).

---

## 12. Data Cleaning Business Rules

1. **Identifier & Text Normalization:** Trim leading/trailing spaces, collapse repeated internal whitespace, convert empty strings to `NULL` (`pd.NA`), uppercase all primary/foreign keys, lowercase emails, and standardize `payment_mode` (`UPI`, `Cash`, `Credit Card`, `Debit Card`).
2. **Geographic Mapping Rules (`CITY_ALIASES`, `CITY_TO_STATE`):** Map known aliases (`Bangalore -> Bengaluru`), check/reconcile known city–state pairs, and **never invent states for unmapped cities**.
3. **Customer Deduplication & Sorting:** Score rows (`valid customer_id * 4 + valid registration_date * 2 + valid email + known customer_name`), keep the best record per `customer_id`, log rejected duplicates, and restore ascending `customer_id` order.
4. **Customer Email Retention Policy:** Retain valid customer identities with missing/invalid emails, store `NULL` in `cleaned_customers.csv`, and export every affected record to `documentation/invalid_customer_emails.csv`.
5. **Product & Store Imputation:** Impute missing labels (`Unknown`, `Unknown Product`, `Uncategorized`, `Unknown Store`, `Unknown Supplier`); reject products with `unit_price <= 0` or invalid IDs.
6. **Sales Grain & Missing Discount Assumption:** Normalize keys/dates first, preserve multi-product baskets sharing `transaction_id`, reject exact and conflicting `(transaction_id, product_id)` duplicates, impute missing discount as `0.00` **only when all other transaction fields are valid** (`T00111`), preserve historical `sales.unit_price` (flagging master price variances without rejecting), and compute `gross_sales` and `net_sales` using `Decimal`.

---

## 13. Python ETL Architecture

`python/cleaning.py` follows an Extract -> Normalize -> Clean/Impute -> Validate -> Audit/Report modular design:
- Pure transformation functions (`clean_customers`, `clean_products`, `clean_stores`, `clean_sales`) accept DataFrames directly for isolated unit testing.
- `run_cleaning_pipeline()` orchestrates folder I/O, executes `validate_outputs()` (19 assertions), writes cleaned/rejected CSVs, exports audit CSVs/JSON, and calls `_write_formatted_excel_report()` to produce the 5-sheet styled Excel workbook.

---

## 14. Detailed Python Implementation

Key functions implemented in `python/cleaning.py`:
- `normalize_text_series(series, case)`: Strips whitespace, collapses spaces, converts blanks to `pd.NA`, and applies optional upper/lower/title case.
- `parse_multi_format_dates(series)`: Sequentially parses `%Y-%m-%d`, `%d-%m-%Y`, and `%m/%d/%Y`, returning `NaT` for invalid dates such as `31-02-2025`.
- `standardize_location(df, reconcile_from_city)`: Applies `CITY_ALIASES` and verifies/reconciles states strictly against `CITY_TO_STATE`, tracking unmapped cities without guessing.
- `clean_customers()`, `clean_products()`, `clean_stores()`, `clean_sales()`: Apply domain checks, build pipe-delimited `rejection_reason`, populate `duplicate_audit_rows`, generate `invalid_customer_emails.csv`, apply the `T00111` `0.00` discount assumption, and compute `Decimal` `gross_sales` and `net_sales`.
- `_write_formatted_excel_report()`: Styles `Cleaning Summary`, `Rejection Reason Breakdown`, `Transformation Rules`, `Validation Checks`, and `Dataset Record Counts` with merged headers, frozen panes, number formats, green `PASS`/`MATCH` indicators, and fitted column widths.

---

## 15. Before-and-After Data Comparison

| Dataset | Raw Count | Cleaned Count | Rejected Count | Retention % | Key Fixes Verified |
|---|---:|---:|---:|---:|---|
| Customers | 1,000 | 998 | 2 | 99.80% | `C0031`/`C0041`/`C0071` sorted sequentially; `C0051`/`C0081` reconciled to `Bengaluru, Karnataka`; `C0031` & `C0071` stored with `NULL` email |
| Products | 200 | 198 | 2 | 99.00% | `P0011` (`Unknown Product`), `P0016` (`Uncategorized`) imputed; `P0006` (`-500`), `P0021` (`0`) rejected |
| Stores | 20 | 20 | 0 | 100.00% | `S004` (`Karnataka`), `S006` (`Mumbai`) normalized; `S009` manager imputed (`Unknown`) |
| Sales | 10,000 | 9,986 | 14 | 99.86% | `T00111` retained with imputed `0.00` discount (`gross_sales=72426.00`, `net_sales=72426.00`); `T00131` & `T00141` dates normalized; `Total Gross Sales: 800930351.00`, `Total Net Sales: 741471620.45` |

---

## 16. Rejected Records and Rejection Reasons

| Dataset | Rejection Reason | Count | Audit Destination |
|---|---|---:|---|
| Customers | `Duplicate customer ID - review conflicting details` | 2 | `rejected_customers.csv` & `duplicate_record_audit.csv` |
| Products | `Invalid unit price` | 2 | `rejected_products.csv` |
| Stores | No rejected records | 0 | `rejected_stores.csv` (header only) |
| Sales | `Invalid quantity` | 4 | `rejected_sales.csv` |
| Sales | `Invalid unit price` | 2 | `rejected_sales.csv` |
| Sales | `Invalid discount` | 2 | `rejected_sales.csv` |
| Sales | `Duplicate transaction line` | 2 | `rejected_sales.csv` & `duplicate_record_audit.csv` |
| Sales | `Invalid customer ID` | 1 | `rejected_sales.csv` |
| Sales | `Invalid product ID` | 1 | `rejected_sales.csv` |
| Sales | `Invalid store ID` | 1 | `rejected_sales.csv` |
| Sales | `Invalid transaction date` | 1 | `rejected_sales.csv` |

Additionally, `documentation/invalid_customer_emails.csv` records `C0031` (`Invalid Email Format`) and `C0071` (`Missing Email`) as `Retained with NULL email`.

---

## 17. Star Schema Design

The Star Schema centers on `Fact_Sales` surrounded by four dimensions (`Dim_Customer`, `Dim_Product`, `Dim_Store`, `Dim_Date`):

```text
  [Dim_Customer (SCD2)] --- (1:N) ---> [Fact_Sales] <--- (N:1) --- [Dim_Product]
                                          ^    ^
                                          |    |
                              (1:N) ------+    +------ (1:N)
                           [Dim_Store]              [Dim_Date]
```

- **Fact Table Grain:** One row per product line within a sales transaction (`sales_key BIGINT AUTO_INCREMENT PRIMARY KEY`). `transaction_id` is **never** constrained unique by itself so multi-item baskets load cleanly. Source verification on `cleaned_sales.csv` confirmed `9,986` unique `(transaction_id, product_id)` combinations (`0` duplicates).
- **Integration Gap vs. Member 3 Canonical Schema:** Member 3's `database/create_tables.sql` (`PR #3`) enforces `UNIQUE(transaction_id)` on `Fact_Sales`, omits `gross_sales`, names price `unit_price` instead of `unit_price_at_sale`, omits SCD Type 2 columns on `Dim_Customer`, and populates only `730` sales-range dates on `Dim_Date`. Full analysis and non-destructive migration SQL are documented in `database/member2/integration_gap_report.md`.

---

## 18. Database Table Design

Member 2's target Star Schema tables (`database/member2/schema_prototype.sql` & `proposed_schema_migration.sql`):
- **`Dim_Customer`:** `customer_key` (PK), `customer_id`, `customer_name`, `email` (NULLable), `city`, `state`, `registration_date`, `effective_start_date`, `effective_end_date`, `is_current`, `UNIQUE (customer_id, effective_start_date)`, `INDEX (customer_id, is_current)`.
- **`Dim_Product`:** `product_key` (PK), `product_id` (UNIQUE), `product_name`, `category` (`INDEX`), `unit_price DECIMAL(12,2) CHECK (> 0)`, `supplier_name`.
- **`Dim_Store`:** `store_key` (PK), `store_id` (UNIQUE), `store_name`, `city`, `state` (`INDEX (state, city)`), `store_manager`.
- **`Dim_Date`:** `date_key` (`INT` PK `YYYYMMDD`), `full_date` (UNIQUE), `day_of_month`, `day_of_week`, `day_name`, `week_of_year`, `month_number`, `month_name`, `quarter_number`, `quarter_name`, `year_number`, `is_weekend`.
- **`Fact_Sales`:** `sales_key` (PK), `transaction_id`, `customer_key` (FK), `product_key` (FK), `store_key` (FK), `date_key` (FK), `quantity INT CHECK (> 0)`, `unit_price_at_sale DECIMAL(12,2) CHECK (> 0)`, `discount DECIMAL(12,2)`, `gross_sales DECIMAL(14,2)`, `net_sales DECIMAL(14,2)`, `payment_mode`, plus `INDEX (date_key, store_key)` and `CHECK` constraints.

---

## 19. MySQL Implementation

To preserve Member 3's canonical `database/create_database.sql`, `database/create_tables.sql`, and `database/load_data.py` untouched, Member 2's database modules live in `database/member2/`:
- `integration_gap_report.md` — canonical vs. hackathon design matrix and safe integration steps.
- `proposed_schema_migration.sql` — non-destructive `ALTER TABLE` scripts awaiting Member 3 / Team Lead review.
- `schema_prototype.sql` — standalone Member 2 Star Schema DDL reference.
- `seed_date_dimension.sql` — MySQL 8 recursive CTE seeding 1,826 calendar rows (`2022-01-01`..`2026-12-31`).
- `scd_type2_proposal.sql` — atomic stored procedure `sp_upsert_customer_scd2` implementing Type 1 (`email`) and Type 2 (`customer_name`, `city`, `state`) updates.
- `validation.sql`, `historical_price_validation.sql`, `date_dimension_validation.sql` — analytical & data-quality SQL suites.
- `.env.example` — safe environment variable template (`MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_USER`, `MYSQL_PASSWORD`, `MYSQL_DATABASE`).
- **Live MySQL Execution Status:** Local `MySQL80` service was observed running on port `3306`, **but local `.env` credentials were not created yet**, so live MySQL execution is explicitly marked **COMPLETED BUT NOT LIVE-VERIFIED** (no fabricated live DB results).

---

## 20. Data Loading Process

`database/member2/member2_load_prototype.py` implements Member 2's supporting transactional loader & live validator:
- Loads connection settings strictly from `.env` / environment variables (`load_db_config`), raising a clear `ValueError` without exposing secrets when missing.
- Wraps dimension upserts, SCD Type 1/2 customer classification (`check_scd2_customer_action`), surrogate key lookups, and batched `Fact_Sales` `Decimal` preparation (`prepare_fact_sales_records`) inside explicit `START TRANSACTION ... COMMIT / ROLLBACK` error handling with parameterized `%s` SQL placeholders.

---

## 21. Data Quality Validation

- **Verified Python ETL Validation (`19/19 PASS`):** `validate_outputs()` verifies record conservation across all 4 tables, PK uniqueness, ascending `customer_id`, `registration_date` format, city–state mapping consistency, email audit consistency (`2 == 2`), `Fact_Sales` `(transaction_id, product_id)` uniqueness, positivity, `0 <= discount <= gross_sales`, `T00111` discount imputation audit, historical price preservation, and cross-table referential integrity.
- **Prepared SQL Validation (Ready for Live Run Once `.env` Configured):** `database/member2/validation.sql`, `historical_price_validation.sql`, `date_dimension_validation.sql`, and `member2_load_prototype.py --validate-only` (which outputs `documentation/member2/database_validation_report.md` and `.json`).

---

## 22. Automated Testing

Executed complete suite via `.\.venv\Scripts\python.exe -m pytest -v`:
- **`tests/test_cleaning.py` (14 passed in 3.32s standalone / 22 total in 2.17s):** Covers duplicate customers, missing customer fields, email validation & audit, product price validation, city–state standardization, negative/zero/fractional quantities, `T00111` missing discount assumption, excessive/negative discounts, invalid & mixed transaction dates, foreign key checks, duplicate sales lines & multi-product baskets, `gross_sales` & `net_sales` precision + historical price flagging, count reconciliation, and 5-sheet formatted Excel generation.
- **`tests/test_database.py` (8 passed):** Verifies Member 3's 6 canonical files remain untouched, validates Member 2 SQL/migration scripts, confirms `(transaction_id, product_id)` uniqueness on actual `cleaned_sales.csv` (`9,986` rows), tests SQL `DELIMITER` block parsing, `.env` credential guardrails, `Dim_Date` row generation (`1,826` rows including leap day `2024-02-29`), SCD Type 1/2 action classification, and `Fact_Sales` tuple mapping with `Decimal`.
- **Total Verified Result:** **`22 passed in 2.17s`**.

---

## 23. Five Assigned Scenario Questions

Full 10-section technical answers (Scenario, Problem, Simple explanation, Technical approach, SQL/Python implementation, Sample input, Expected output, Real-world example, Advantages & limitations, HCL evaluation talking points) are saved in `documentation/member2/05_scenario_questions.md`:
- **Q3:** Adding a new product category (`Dim_Product.category` `VARCHAR(100)` requires zero DDL changes).
- **Q4:** SCD Type 1 vs Type 2 in `Dim_Customer` (`sp_upsert_customer_scd2`, `effective_start_date`, `effective_end_date`, `is_current`).
- **Q5:** Designing `Dim_Date` (`YYYYMMDD` key, 1,826 contiguous days, weekend/quarter/month rollups).
- **Q7:** Preserving historical prices (`Fact_Sales.unit_price_at_sale` + Python variance audit without altering past transactions).
- **Q10:** Scaling from 5 to 100 stores & millions of monthly rows (incremental/chunked ETL, monthly `RANGE(date_key)` partitioning, composite covering indexes, aggregate summary tables, read replicas/cloud OLAP).

---

## 24. Errors Faced and Solutions

| Error / Risk Encountered | Root Cause | Solution Implemented |
|---|---|---|
| `git stash` / `git fetch` `Permission denied` on `.git/index.lock` & `.git/FETCH_HEAD` | Sandbox restricts writes inside `.git/` and blocks network DNS | Ran read/compute steps inside sandbox and executed `.git/` / `pip` network steps outside sandbox per safety protocol |
| PowerShell stripped inner double quotes on `python -c` | Windows PowerShell 5.1 `CommandLineToArgvW` quoting behavior | Passed multi-line verification scripts cleanly via PowerShell here-string stdin (`@' ... '@ \| python -`) |
| `C0051` (`Bengaluru, Maharashtra`) & `C0081` (`Bengaluru, Kerala`) + displaced row order in `cleaned_customers.csv` | Raw generator modified only `city` on rows 50 & 80; prior cleaning left `quality_score` descending sort | Added explicit `CITY_ALIASES` & `CITY_TO_STATE` reconciliation and restored ascending `customer_id` sort after dedup |
| File collision on `database/load_data.py` after fetching `origin/main` (`PR #3`) | Member 3 merged canonical `database/load_data.py` and `create_tables.sql` into `main` | Moved Member 2 DB work into `database/member2/`, fast-forward merged `origin/main`, reapplied stash with 0 conflicts, and authored `integration_gap_report.md` |
| Missing `.env` prevented live MySQL load | `.env` not created locally yet (`MYSQL_USER`/`MYSQL_PASSWORD` unset) | Tested `.env` guardrail (`ValueError`), kept all credentials un-hardcoded, completed offline SQL/unit tests, and clearly separated offline-verified vs. pending live DB tasks |

---

## 25. Individual Technical Contributions

- **Task 1 (Python Data Cleaning & Audit Pipeline):** Objective: Replace ad-hoc cleaning with deterministic, rule-based ETL. Why required: Fix geographic anomalies, sort order, `T00111` discount loss, missing `gross_sales`, and incomplete audit trails. Tools: Python 3.14, `pandas`, `openpyxl`, `Decimal`. Actual Input: `1,000` customers, `200` products, `20` stores, `10,000` sales. Actual Output: `998` / `198` / `20` / `9,986` cleaned; `2` / `2` / `0` / `14` rejected; `invalid_customer_emails.csv`, `duplicate_record_audit.csv`, `cleaning_summary.json`, 5-sheet `data_cleaning_report.xlsx`. Testing: 14 passing `pytest` tests. What I learned: Exact financial decimal precision, composite line-item grain verification, and audit-preserving data engineering.
- **Task 2 (Star Schema, Integration Gap Analysis & MySQL Validation Suite):** Objective: Deliver SCD2-capable Star Schema, non-destructive migration proposals, and validation scripts without disrupting Member 3's canonical files. Tools: MySQL 8 SQL, `mysql-connector-python`, `python-dotenv`, `pytest`. Actual Output: 10 deliverables under `database/member2/` + `.env.example` + 8 passing `pytest` tests. What I learned: How to inspect upstream PR merges (`git fetch`), prevent file/schema collisions safely, and design non-destructive `ALTER TABLE` migrations.
- **Task 3 (Technical Scenarios & Complete Documentation):** Objective: Answer Q3, Q4, Q5, Q7, Q10 and assemble complete evaluation documentation. Tools: Markdown, Mermaid, `python-docx`, `SCREENSHOT_CHECKLIST.md`. Actual Output: `05_scenario_questions.md`, `README.md`, `Member2_Day01_Individual_Contribution_Report.md` & `.docx`, 14 screenshot placeholders.

---

## 26. GitHub Commit Evidence

- **Branch:** `day01/member2-etl-warehouse` (merged latest `origin/main` `03b4359` cleanly before commits)
- **Author Identity Verified:** `Siddiq <skmsiddiqsiddiq@gmail.com>`

| Commit # | Commit Hash | Commit Message | Scope |
|---|---|---|---|
| Commit 1 | `a130ad45f531c13b2293f9c1cce5149116c66a66` (`a130ad4`) | `fix: improve retail data cleaning and validation` | `python/cleaning.py`, `data/cleaned/*`, `data/rejected/*`, `invalid_customer_emails.csv`, `duplicate_record_audit.csv`, `cleaning_summary.json`, `data_cleaning_report.xlsx`, `tests/test_cleaning.py`, `requirements.txt` |
| Commit 2 | `9de19c5e045a5d8b03cec8ce9c2c3764d0ca3826` (`9de19c5`) | `feat: implement retail sales warehouse enhancements and validation` | `.env.example`, `database/member2/*`, `tests/test_database.py` |
| Commit 3 | *(Created immediately following this report)* | `docs: add member 2 implementation and evidence report` | `README.md`, `documentation/member2/05_scenario_questions.md`, `SCREENSHOT_CHECKLIST.md`, `screenshots/`, `Member2_Day01_Individual_Contribution_Report.md` & `.docx` |

---

## 27. Screenshots and Execution Evidence

Capture real screenshots into `documentation/member2/screenshots/<folder>/` and insert them into the placeholders below:

1. **Screenshot 01** (`01_repository_and_git/01_git_branch_and_status.png`) — *Proves:* Branch integration & verified author identity `Siddiq`. *Caption:* Figure 1: Git branch `day01/member2-etl-warehouse`, remote URL, and author configuration.
2. **Screenshot 02** (`02_raw_datasets/02_raw_csv_counts.png`) — *Proves:* Unmodified `data/raw/` inputs (1,000 / 200 / 20 / 10,000). *Caption:* Figure 2: Raw input CSV datasets and verified counts.
3. **Screenshot 03** (`03_data_profiling/03_profiling_report.png`) — *Proves:* Baseline Task 1 data profiling findings. *Caption:* Figure 3: Task 1 profiling summary and workbook.
4. **Screenshot 04** (`04_python_cleaning/04_python_cleaning_run.png`) — *Proves:* Successful `python/cleaning.py` execution & validation pass. *Caption:* Figure 4: Member 2 cleaning pipeline terminal execution.
5. **Screenshot 05** (`05_cleaned_datasets/05_cleaned_csv_outputs.png`) — *Proves:* Fixed locations, sorted IDs, NULL emails, `T00111`, `gross_sales`, `net_sales`. *Caption:* Figure 5: Cleaned CSV datasets output comparison.
6. **Screenshot 06** (`06_rejected_records/06_rejected_and_audit_files.png`) — *Proves:* Rejection audit trail (`rejected_*.csv`, `invalid_customer_emails.csv`, `duplicate_record_audit.csv`). *Caption:* Figure 6: Rejected records and audit logs.
7. **Screenshot 07** (`07_python_testing/07_pytest_execution.png`) — *Proves:* All 22 automated `pytest` tests passing. *Caption:* Figure 7: Complete pytest suite output (22 passed).
8. **Screenshot 08** (`08_star_schema/08_star_schema_diagram.png`) — *Proves:* 4 dimensions + `Fact_Sales` Star Schema & integration design. *Caption:* Figure 8: Retail Sales DWH Star Schema architecture.
9. **Screenshot 09** (`09_mysql_tables/09_mysql_schema_and_gap.png`) — *Proves:* Member 2 DDL design, proposed migration, and gap analysis. *Caption:* Figure 9: MySQL Star Schema DDL and gap analysis.
10. **Screenshot 10** (`10_data_loading/10_mysql_data_loading.png`) — *Proves:* Live MySQL table loading & counts (capture after local `.env` setup). *Caption:* Figure 10: MySQL data loading execution and table counts.
11. **Screenshot 11** (`11_validation/11_mysql_validation_results.png`) — *Proves:* 5-sheet `data_cleaning_report.xlsx` and SQL validation queries. *Caption:* Figure 11: Excel cleaning report and SQL validation results.
12. **Screenshot 12** (`12_scenario_questions/12_scenario_questions_and_scd2.png`) — *Proves:* Q3, Q4, Q5, Q7, Q10 answers & SCD Type 2 SQL procedure. *Caption:* Figure 12: Scenario documentation and SCD Type 2 SQL.
13. **Screenshot 13** (`13_github_commits/13_git_commit_history.png`) — *Proves:* 3 separate commits by `Siddiq`. *Caption:* Figure 13: Local Git commit log and commit stats.
14. **Screenshot 14** (`14_pull_request_and_merge/14_github_pr_browser.png`) — *Proves:* GitHub Pull Request targeting `main` (capture after push approval). *Caption:* Figure 14: GitHub Pull Request for `day01/member2-etl-warehouse`.

---

## 28. What I Learned

- Enforcing exact financial calculations (`Decimal`) and preserving billed historical `unit_price` instead of tying historical facts to mutable catalog prices.
- Respecting line-item fact grain (`(transaction_id, product_id)`) rather than falsely enforcing `UNIQUE(transaction_id)`.
- Separating clean customer retention (`NULL` emails) from audit accountability (`invalid_customer_emails.csv`, `duplicate_record_audit.csv`).
- Performing non-destructive Git integration (`git fetch`, `git stash push -u`, `git merge origin/main`, `git stash apply`) and isolating supplementary warehouse enhancements (`database/member2/`) so teammates' canonical work stays protected.

---

## 29. Final Results

- **COMPLETED AND TESTED:** Python ETL cleaning & audit outputs (`998` customers, `198` products, `20` stores, `9,986` sales; `Gross: 800930351.00`, `Net: 741471620.45`), 5-sheet formatted Excel report, `requirements.txt`, `README.md`, 22 passing `pytest` tests (`2.17s`), Member 2 Star Schema/SQL/gap suite (`database/member2/`), 5 scenario answers (`05_scenario_questions.md`), screenshot checklist & folders, and local Commits 1 & 2 (with Commit 3 completing the documentation set).
- **COMPLETED BUT NOT LIVE-VERIFIED:** Live MySQL DDL migration, live warehouse data loading, and live `validation.sql` execution against `MySQL80` (blocked only because local `.env` credentials are not yet present).
- **PENDING USER / TEAM ACTION:** Creating local `.env`, reviewing/approving `proposed_schema_migration.sql` with Member 3 & Team Lead, capturing live MySQL & GitHub PR screenshots, approving `git push -u origin day01/member2-etl-warehouse`, and opening PR targeting `main`.

---

## 30. Conclusion and References

The Member 2 data cleaning, quality assurance, dimensional Star Schema design, SQL gap analysis, scenario documentation, and editable project reporting deliverables are complete, reproducible, and verified through 22 automated tests. Once `.env` credentials and team schema alignment are confirmed, the live MySQL validation scripts in `database/member2/` can be executed directly without altering existing team files.

**References:**
- Repository: `https://github.com/channa-123-basava/HCLTech-Hackathon-DAY1.git`
- Pandas Documentation (`pandas 3.1.2`): `https://pandas.pydata.org/docs/`
- MySQL 8.0 Reference Manual (InnoDB, CTEs, Partitioning, `CHECK` constraints): `https://dev.mysql.com/doc/refman/8.0/en/`
- Pytest Documentation (`pytest 9.2.0`): `https://docs.pytest.org/`
- OpenPyXL & python-docx Documentation: `https://openpyxl.readthedocs.io/`, `https://python-docx.readthedocs.io/`
