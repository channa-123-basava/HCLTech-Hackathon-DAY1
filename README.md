# HCLTech-Hackathon-DAY1 — Retail Sales Data Warehouse

End-to-end Retail Sales Data Profiling, Python ETL Cleaning, Star Schema Design, MySQL 8.0 Data Warehouse Integration, Validation, and Automated Testing (`Member 2` contribution on branch `day01/member2-etl-warehouse`).

---

## Table of Contents

1. [Business Problem](#business-problem)
2. [Project Objective](#project-objective)
3. [Architecture](#architecture)
4. [Technology Stack](#technology-stack)
5. [Dataset Descriptions](#dataset-descriptions)
6. [Directory Structure](#directory-structure)
7. [Python Environment Setup](#python-environment-setup)
8. [ETL Execution Commands](#etl-execution-commands)
9. [Database Setup & MySQL Configuration](#database-setup--mysql-configuration)
10. [Database Loading](#database-loading)
11. [Testing](#testing)
12. [Validation](#validation)
13. [Dashboard](#Dashboard)
14. [Report Locations](#report-locations)

---

## Business Problem

Retail POS and master data exports (`customers.csv`, `products.csv`, `stores.csv`, `sales.csv`) frequently contain real-world data quality defects—duplicate customer and transaction lines, invalid/missing emails, unstandardized city and state casing, mismatched city–state pairs, negative/zero quantities and prices, excessive or missing discounts, mixed date formats, and broken foreign keys. Loading raw files directly into analytical tables produces wrong revenue totals and broken dashboards.

---

## Project Objective

Build a reproducible, auditable, end-to-end retail data engineering pipeline that:
1. Profiles raw CSV files (`Task 1`).
2. Cleans, normalizes, deduplicates, reconciles, and validates records with full rejection and audit trails (`Task 2 — Member 2`).
3. Models data into a 5-table **Star Schema** (`Dim_Customer`, `Dim_Product`, `Dim_Store`, `Dim_Date`, `Fact_Sales`) preserving historical prices and supporting multi-product transactions and SCD Type 2.
4. Integrates cleanly with Member 3's canonical warehouse (`database/create_tables.sql`, `database/load_data.py`) via non-destructive migration proposals and SQL validation scripts (`database/member2/`).

---

## Architecture

```mermaid
flowchart LR
    A["data/raw/<br/>customers, products, stores, sales"] --> B["python/profiling.py"]
    B --> C["documentation/data_profiling_report.xlsx"]
    A --> D["python/cleaning.py"]
    D --> E["data/cleaned/<br/>cleaned_*.csv"]
    D --> F["data/rejected/<br/>rejected_*.csv"]
    D --> G["documentation/<br/>data_cleaning_report.xlsx (5 sheets)<br/>invalid_customer_emails.csv<br/>duplicate_record_audit.csv<br/>cleaning_summary.json"]
    E --> H["database/load_data.py (Member 3 Canonical)"]
    E --> I["database/member2/<br/>Migration, SCD2 & Validation SQL"]
    H --> J["MySQL 8: retail_sales_dwh"]
    I -. validates & enhances .-> J
```

---

## Technology Stack

- **Language:** Python 3.14 (compatible with Python 3.10+)
- **ETL & Excel/Word Reporting:** `pandas`, `openpyxl`, `python-docx`, `decimal.Decimal`
- **Database & Integration:** MySQL Server 8.0, `mysql-connector-python`, `python-dotenv`
- **Testing & Version Control:** `pytest`, Git / GitHub

---

## Dataset Descriptions

Verified raw record counts in `data/raw/` (preserved unmodified):

| Dataset | File | Raw Records | Cleaned | Rejected | Key Rules Applied |
|---|---|---:|---:|---:|---|
| Customers | `customers.csv` | 1,000 | 998 | 2 | Deduplicate by quality score, restore ascending `customer_id`, validate `registration_date`, reconcile city/state, keep valid customers with `NULL` email and log to `invalid_customer_emails.csv` |
| Products | `products.csv` | 200 | 198 | 2 | Impute missing `product_name`/`category`, reject `unit_price <= 0` (`P0006`, `P0021`) |
| Stores | `stores.csv` | 20 | 20 | 0 | Normalize city/state, check `CITY_TO_STATE` without inventing unmapped geography, impute missing `store_manager` |
| Sales | `sales.csv` | 10,000 | 9,986 | 14 | Preserve multi-product lines sharing `transaction_id`, impute `T00111` missing discount as `0.00` (all other fields valid), preserve historical `unit_price`, derive `gross_sales` & `net_sales` (`Decimal`) |

---

## Directory Structure

```text
HCLTech-Hackathon-DAY1/
├── .env.example                            # MySQL env var template (.env is gitignored)
├── .gitignore
├── README.md
├── requirements.txt
├── data/
│   ├── raw/                                # Original untouched CSVs
│   ├── cleaned/                            # Cleaned master & fact CSVs
│   └── rejected/                           # Rejected rows with rejection_reason
├── database/
│   ├── create_database.sql                 # Member 3 canonical DB creation
│   ├── create_tables.sql                   # Member 3 canonical DDL
│   ├── generate_architecture.py            # Member 3 diagram generator
│   ├── load_data.py                        # Member 3 canonical loader
│   └── member2/                            # Member 2 supplementary warehouse work
│       ├── README.md
│       ├── integration_gap_report.md       # Canonical vs hackathon gap analysis
│       ├── proposed_schema_migration.sql   # Safe non-destructive ALTER proposals
│       ├── schema_prototype.sql            # Member 2 Star Schema DDL reference
│       ├── seed_date_dimension.sql         # Recursive CTE Dim_Date (2022-2026)
│       ├── scd_type2_proposal.sql          # SCD Type 1 & Type 2 stored procedure
│       ├── member2_load_prototype.py       # Prototype loader & live validator
│       ├── validation.sql                  # Core count, FK & arithmetic checks
│       ├── historical_price_validation.sql # Historical unit_price verification
│       └── date_dimension_validation.sql   # Dim_Date continuity & rollup checks
├── documentation/
│   ├── architecture.png                    # Member 3 architecture diagram
│   ├── database_design.md                  # Member 3 warehouse design doc
│   ├── data_profiling_report.xlsx          # Task 1 profiling workbook
│   ├── data_cleaning_report.xlsx           # Task 2 5-sheet workbook
│   ├── invalid_customer_emails.csv         # Email audit log (C0031, C0071)
│   ├── duplicate_record_audit.csv          # Duplicate audit log (4 rows)
│   ├── cleaning_summary.json               # Machine-readable cleaning summary
│   └── member2/
│       ├── 05_scenario_questions.md        # Detailed Q3, Q4, Q5, Q7, Q10 answers
│       ├── Member2_Day01_Individual_Contribution_Report.md
│       ├── Member2_Day01_Individual_Contribution_Report.docx
│       ├── SCREENSHOT_CHECKLIST.md
│       └── screenshots/                    # 14 numbered evidence folders
├── python/
│   ├── generate_data.py                    # Task 1 raw generator (guarded)
│   ├── profiling.py                        # Task 1 raw profiler
│   └── cleaning.py                         # Task 2 Member 2 cleaning & reporting ETL
└── tests/
    ├── test_cleaning.py                    # 14 cleaning & audit tests
    └── test_database.py                    # 8 Star Schema, grain & loader tests
```

---

## Python Environment Setup

1. Create and activate the virtual environment:
   ```powershell
   python -m venv .venv
   .\.venv\Scripts\Activate.ps1
   ```
   ```bash
   python3 -m venv .venv
   source .venv/bin/activate
   ```
2. Install required packages inside `.venv`:
   ```bash
   pip install -r requirements.txt
   ```

---

## ETL Execution Commands

1. **Task 1 — Raw Data Profiling:**
   ```powershell
   .\.venv\Scripts\python.exe python\profiling.py
   ```
2. **Task 2 — Python Data Cleaning, Transformation & Audit Reports:**
   ```powershell
   .\.venv\Scripts\python.exe python\cleaning.py
   ```
   Verified totals: `Total Gross Sales: 800930351.00`, `Total Net Sales: 741471620.45`, `Imputed Missing Discounts: ['T00111']`.

---

## Database Setup & MySQL Configuration

1. Inspect Member 3's canonical scripts (`database/create_database.sql`, `database/create_tables.sql`) and Member 2's gap analysis ([`database/member2/integration_gap_report.md`](database/member2/integration_gap_report.md)).
2. Create a local `.env` file (never committed; ignored by `.gitignore`) from `.env.example`:
   ```env
   MYSQL_HOST=localhost
   MYSQL_PORT=3306
   MYSQL_USER=your_mysql_username
   MYSQL_PASSWORD=your_mysql_password
   MYSQL_DATABASE=Retail_Sales_DWH
   ```

---

## Database Loading

- **Canonical loader (Member 3):** `python database/load_data.py` (uses interactive `getpass()` into `retail_sales_dwh`).
- **Member 2 validation & prototype helper (`.env`-driven):**
  - Review [`database/member2/proposed_schema_migration.sql`](database/member2/proposed_schema_migration.sql) with the team before running any schema changes on shared databases.
  - Execute live validation against configured `.env` database:
    ```powershell
    .\.venv\Scripts\python.exe database\member2\member2_load_prototype.py --validate-only
    ```

---

## Testing

Run the entire automated test suite (`14` cleaning tests + `8` Star Schema/warehouse helper tests):

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```

Latest verified result: **`22 passed in 2.17s`**.

---

## Validation

- **Python ETL Validation (`validate_outputs` in `python/cleaning.py`):** 19 automated post-cleaning assertions (`PASS`) recorded inside `documentation/cleaning_summary.json` and `documentation/data_cleaning_report.xlsx` (`Validation Checks` sheet).
- **SQL Warehouse Validation (`database/member2/`):**
  - [`validation.sql`](database/member2/validation.sql) — row counts, duplicate business keys, orphan FKs, `gross_sales` / `net_sales` reconciliation, multi-product baskets.
  - [`historical_price_validation.sql`](database/member2/historical_price_validation.sql) — historical selling price preservation check.
  - [`date_dimension_validation.sql`](database/member2/date_dimension_validation.sql) — contiguous date range & daily/monthly/quarterly/yearly rollups.
  *(Note: Live MySQL execution awaits local `.env` configuration and team schema alignment.)*

---

## Dashboard 

### Business Objective

Develop an interactive Power BI dashboard using the MySQL data warehouse to analyze retail sales performance and support business decision-making.

### Dashboard Screenshots

#### Screenshot 1 – Retail Sales Overview Dashboard

![Retail Sales Overview Dashboard](screenshots/Dashboard1.png)

#### Screenshot 2 – Detailed Sales Analysis Dashboard

![Detailed Sales Analysis Dashboard](screenshots/Dashboard2.png)

## Report Locations

- **Cleaning Workbook (5 sheets):** [`documentation/data_cleaning_report.xlsx`](documentation/data_cleaning_report.xlsx) (`Cleaning Summary`, `Rejection Reason Breakdown`, `Transformation Rules`, `Validation Checks`, `Dataset Record Counts`)
- **Profiling Workbook (3 sheets):** [`documentation/data_profiling_report.xlsx`](documentation/data_profiling_report.xlsx)
- **Audit Logs & JSON Summary:** [`documentation/invalid_customer_emails.csv`](documentation/invalid_customer_emails.csv), [`documentation/duplicate_record_audit.csv`](documentation/duplicate_record_audit.csv), [`documentation/cleaning_summary.json`](documentation/cleaning_summary.json)
- **Integration Gap Report:** [`database/member2/integration_gap_report.md`](database/member2/integration_gap_report.md)
- **Scenario Questions (Q3, Q4, Q5, Q7, Q10):** [`documentation/member2/05_scenario_questions.md`](documentation/member2/05_scenario_questions.md)
- **Individual Contribution Report:** [`documentation/member2/Member2_Day01_Individual_Contribution_Report.docx`](documentation/member2/Member2_Day01_Individual_Contribution_Report.docx) (and `.md`)
- **Screenshot Checklist:** [`documentation/member2/SCREENSHOT_CHECKLIST.md`](documentation/member2/SCREENSHOT_CHECKLIST.md)
