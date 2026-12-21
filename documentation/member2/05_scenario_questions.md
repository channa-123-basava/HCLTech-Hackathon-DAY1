# Member 2 — Five Assigned Scenario-Based Technical Questions (Q3, Q4, Q5, Q7, Q10)

Repository: `HCLTech-Hackathon-DAY1` | Canonical DB: `retail_sales_dwh` | Member 2 Proposed Enhancements: `database/member2/`

---

## Q3 — A new product category is introduced. What changes are required in the existing data warehouse?

### 1. Scenario
The retail business expands its merchandise catalog and introduces a brand-new product category (for example, `"Home Decor"` or `"Sports & Fitness"`) in upcoming `products.csv` and `sales.csv` feeds.

### 2. Problem
In poorly designed schemas that hard-code product categories into `ENUM(...)` definitions or separate fixed lookup code tables, adding a new product category breaks DDL imports, fails check constraints, or requires downtime to run schema changes before new sales can load.

### 3. Simple Explanation
In our Star Schema (`Dim_Product`), `category` is stored as a flexible descriptive text attribute (`VARCHAR(100)`) inside the product dimension table rather than as a rigid `ENUM`. When a new category arrives, **no database table structure changes (`ALTER TABLE`) are needed**. New products carrying the new category simply insert into `Dim_Product`, receive surrogate `product_key` IDs, and immediately appear in sales reports grouped by `Dim_Product.category`.

### 4. Technical Approach
1. **Database Schema (`database/create_tables.sql` & `database/member2/proposed_schema_migration.sql`):** `Dim_Product.category` is `VARCHAR(100) NOT NULL` with index `idx_dim_product_category`, so new string categories require zero DDL migrations.
2. **Python Cleaning (`python/cleaning.py`):** `clean_products()` trims whitespace, collapses spaces, applies title casing, and fills missing categories as `"Uncategorized"`. Any optional category governance list logs new categories for review without silently discarding valid products.
3. **Loader & Foreign Keys:** `Dim_Product` loads before `Fact_Sales` via idempotent upsert (`ON DUPLICATE KEY UPDATE`), ensuring all incoming sales for products in the new category resolve valid `product_key` foreign keys.
4. **BI & Validation:** Re-run `database/member2/validation.sql` and check that category totals reconcile to total `Fact_Sales.net_sales` (and update any hard-coded BI dashboard slicers if used).

### 5. SQL / Python Implementation

**Python (non-blocking category governance audit in ETL):**
```python
KNOWN_CATEGORIES = {
    "Electronics",
    "Clothing",
    "Grocery",
    "Furniture",
    "Appliances",
    "Uncategorized",
}

def detect_new_categories(products_df: pd.DataFrame) -> list[str]:
    present = set(products_df["category"].dropna().unique())
    return sorted(present - KNOWN_CATEGORIES)
```

**MySQL (upsert new category product & query category revenue):**
```sql
INSERT INTO Dim_Product (product_id, product_name, category, unit_price, supplier_name)
VALUES ('P0201', 'Ceramic Vase 201', 'Home Decor', 2499.00, 'Supplier_21')
ON DUPLICATE KEY UPDATE
    product_name  = VALUES(product_name),
    category      = VALUES(category),
    unit_price    = VALUES(unit_price),
    supplier_name = VALUES(supplier_name);

SELECT p.category, COUNT(f.sales_key) AS items_sold, ROUND(SUM(f.net_sales), 2) AS net_sales
FROM Fact_Sales f
JOIN Dim_Product p ON f.product_key = p.product_key
GROUP BY p.category
ORDER BY net_sales DESC;
```

### 6. Sample Input
- Raw `products.csv` row: `P0201,  ceramic vase 201 , home decor , 2499, Supplier_21`
- Raw `sales.csv` row: `T10001,C0001,P0201,S001,2026-01-10,2,2499,0.0,UPI`

### 7. Expected Output
- `cleaned_products.csv`: `P0201,ceramic vase 201,Home Decor,2499,Supplier_21`
- `Dim_Product`: row assigned surrogate `product_key` (e.g., `199`) with `category = 'Home Decor'`.
- `Fact_Sales`: `T10001` loads cleanly referencing `product_key = 199`; category revenue query includes `"Home Decor"` (`net_sales = 4998.00`).

### 8. Real-World Example
Before the Diwali festive season, a retail chain launches a `"Home Decor"` line (lamps, wall clocks, vases) across 20 stores. Because `Dim_Product.category` accepts new text values and `clean_products()` standardizes casing automatically, category sales appear on executive dashboards on Day 1 without a DBA maintenance window.

### 9. Advantages and Limitations
- **Advantages:** Zero schema downtime; backward-compatible with historical sales; automatic inclusion in `GROUP BY p.category` reports.
- **Limitations:** Free-text `VARCHAR` without validation can allow typos (e.g., `"Home Decore"`) unless ETL standardization/mapping or a governance alert (`detect_new_categories`) catches unexpected spellings.

### 10. What I Should Explain During the HCL Evaluation
- Emphasize that dimensional modeling isolates descriptive attributes like `category` inside `Dim_Product`, avoiding `ENUM` lock-in.
- Explain that no `ALTER TABLE` is needed, only loading `Dim_Product` prior to `Fact_Sales` and reviewing any ETL category standardization maps or BI slicer filters.

---

## Q4 — Explain Slowly Changing Dimension Type 1 and Type 2. Demonstrate how previous and current customer information is maintained.

### 1. Scenario
Customer records change over time—for instance, customer `C0001` corrects a typo in her email address, and later relocates from `Mysuru, Karnataka` to `Bengaluru, Karnataka`.

### 2. Problem
In Member 3's canonical `Dim_Customer` (`database/create_tables.sql`), `customer_id` has a `UNIQUE` constraint and no versioning columns. Overwriting `city` or `state` in place erases history and retroactively moves 2024 Mysuru sales into Bengaluru's revenue reports; conversely, trying to insert a second row for `C0001` fails with a duplicate-key error.

### 3. Simple Explanation
- **SCD Type 1 (Overwrite in Place):** Replaces the old attribute directly on the existing row without keeping history—ideal for typo fixes or non-analytical fields like `email`.
- **SCD Type 2 (Add Versioned Row):** Keeps complete history. When tracked fields (`customer_name`, `city`, `state`) change, we mark the existing active row as expired (`effective_end_date = change_date - 1 day`, `is_current = 0`) and insert a new row (`customer_key` auto-incremented, `effective_start_date = change_date`, `effective_end_date = '9999-12-31'`, `is_current = 1`). Historical `Fact_Sales` rows keep their old surrogate `customer_key`, preserving past city/state accuracy.

### 4. Technical Approach
1. **Schema Migration (`database/member2/proposed_schema_migration.sql`):** Drop `UNIQUE` on `customer_id`, add `effective_start_date`, `effective_end_date`, `is_current`, add `UNIQUE (customer_id, effective_start_date)`, and index `(customer_id, is_current)`.
2. **Hybrid Change Detection (`database/member2/member2_load_prototype.py` & `scd_type2_proposal.sql`):**
   - Compare incoming active attributes against `WHERE customer_id = ? AND is_current = 1`.
   - Email-only change -> **SCD Type 1** `UPDATE`.
   - `customer_name` / `city` / `state` change -> **SCD Type 2** atomic transaction (`UPDATE` old row + `INSERT` new active row).

### 5. SQL / Python Implementation

**MySQL Stored Procedure (`database/member2/scd_type2_proposal.sql`):**
```sql
START TRANSACTION;

-- 1. Expire current version (SCD Type 2)
UPDATE Dim_Customer
SET effective_end_date = DATE_SUB('2025-06-01', INTERVAL 1 DAY),
    is_current = 0
WHERE customer_id = 'C0001'
  AND is_current = 1;

-- 2. Insert new active version
INSERT INTO Dim_Customer (
    customer_id, customer_name, email, city, state,
    registration_date, effective_start_date, effective_end_date, is_current
)
VALUES (
    'C0001', 'Pooja 1', 'pooja1@example.com', 'Bengaluru', 'Karnataka',
    '2022-01-26', '2025-06-01', '9999-12-31', 1
);

COMMIT;
```

**Python decision logic (`database/member2/member2_load_prototype.py`):**
```python
def check_scd2_customer_action(existing_current, incoming) -> str:
    if existing_current is None:
        return "insert_new"
    if any(str(existing_current[c]) != str(incoming[c]) for c in ("customer_name", "city", "state")):
        return "scd2_version"
    if existing_current.get("email") != incoming.get("email"):
        return "scd1_email"
    return "noop"
```

### 6. Sample Input
- Existing `Dim_Customer` active row: `customer_key=1, customer_id='C0001', city='Mysuru', state='Karnataka', effective_start_date='2022-01-26', effective_end_date='9999-12-31', is_current=1`
- Incoming update on `2025-06-01`: `customer_id='C0001', city='Bengaluru', state='Karnataka'`

### 7. Expected Output

| customer_key | customer_id | city | state | effective_start_date | effective_end_date | is_current |
|---:|---|---|---|---|---|---:|
| 1 | C0001 | Mysuru | Karnataka | 2022-01-26 | 2025-05-31 | 0 |
| 999 | C0001 | Bengaluru | Karnataka | 2025-06-01 | 9999-12-31 | 1 |

- Past `Fact_Sales` rows referencing `customer_key = 1` still aggregate under **Mysuru**; new sales reference `customer_key = 999` under **Bengaluru**.

### 8. Real-World Example
If an e-commerce/retail loyalty member moves from Mysuru to Bengaluru in June 2025, finance and regional sales directors need 2024 Mysuru branch revenue to stay attributed to Mysuru, while 2025–2026 orders attribute to Bengaluru.

### 9. Advantages and Limitations
- **Advantages:** Preserves point-in-time historical truth without modifying `Fact_Sales`; separates surrogate key (`customer_key`) from business key (`customer_id`); Type 1 avoids row bloat for minor email corrections.
- **Limitations:** Increases `Dim_Customer` row count over time; ETL fact lookups must filter `WHERE is_current = 1` (or match `transaction_date BETWEEN effective_start_date AND effective_end_date` for late-arriving historical facts).

### 10. What I Should Explain During the HCL Evaluation
- Explain why `customer_key` (surrogate PK) enables multiple rows per `customer_id`, and why Member 3's canonical `UNIQUE(customer_id)` must be dropped via our migration script before running SCD Type 2.
- Contrast Type 1 (overwrite `email`) vs Type 2 (`effective_start_date`, `effective_end_date`, `is_current`) wrapped inside an atomic `START TRANSACTION ... COMMIT`.

---

## Q5 — Design `Dim_Date` for daily, monthly, quarterly and yearly reports.

### 1. Scenario
Business stakeholders run daily store dashboards, monthly sales comparisons, quarterly board reviews, and multi-year trend reports across 2022–2026 data.

### 2. Problem
Computing `YEAR(date)`, `MONTH(date)`, or `QUARTER(date)` dynamically in SQL `WHERE` and `GROUP BY` clauses prevents index usage on date columns, produces inconsistent week/quarter naming across tools, and fails when customer registration dates (2022–2023) fall outside a sales-only date table (`730` rows in Member 3's current `Dim_Date`).

### 3. Simple Explanation
`Dim_Date` is a dedicated calendar lookup table containing **one pre-computed row per calendar day** keyed by an integer `YYYYMMDD` (`date_key`, e.g., `20250102`). Every date attribute—day, week, month number, month name, quarter, year, and weekend flag—is stored and indexed once so analytical queries perform fast integer joins and clean rollups.

### 4. Technical Approach
- **Key & Grain:** `date_key INT PRIMARY KEY` (`YYYYMMDD`), `full_date DATE UNIQUE`.
- **Attributes (`database/member2/schema_prototype.sql` & `proposed_schema_migration.sql`):** `day_of_month` / `day`, `day_of_week`, `day_name`, `week_of_year`, `month_number` / `month`, `month_name`, `quarter_number` / `quarter`, `quarter_name` (`Q1`–`Q4`), `year_number` / `year`, `is_weekend` (`1`/`0`).
- **Coverage & Indexing:** Seeded continuously from `2022-01-01` through `2026-12-31` (`1,826` days, zero gaps) using a MySQL 8 recursive CTE (`seed_date_dimension.sql`) with composite index `(year, quarter, month)`.

### 5. SQL / Python Implementation

**MySQL Recursive Seeder (`database/member2/seed_date_dimension.sql`):**
```sql
SET SESSION cte_max_recursion_depth = 5000;

WITH RECURSIVE date_series AS (
    SELECT DATE('2022-01-01') AS dt
    UNION ALL
    SELECT DATE_ADD(dt, INTERVAL 1 DAY)
    FROM date_series
    WHERE dt < DATE('2026-12-31')
)
SELECT
    CAST(DATE_FORMAT(dt, '%Y%m%d') AS UNSIGNED) AS date_key,
    dt AS full_date,
    DAY(dt) AS day_of_month,
    DAYOFWEEK(dt) AS day_of_week,
    DAYNAME(dt) AS day_name,
    WEEK(dt, 3) AS week_of_year,
    MONTH(dt) AS month_number,
    MONTHNAME(dt) AS month_name,
    QUARTER(dt) AS quarter_number,
    CONCAT('Q', QUARTER(dt)) AS quarter_name,
    YEAR(dt) AS year_number,
    CASE WHEN DAYOFWEEK(dt) IN (1, 7) THEN 1 ELSE 0 END AS is_weekend
FROM date_series;
```

**Daily / Monthly / Quarterly / Yearly Analysis Query (`database/member2/date_dimension_validation.sql`):**
```sql
SELECT d.year, d.quarter, d.month, d.month_name,
       COUNT(f.sales_key) AS line_items,
       SUM(f.quantity) AS units_sold,
       ROUND(SUM(f.net_sales), 2) AS total_net_sales
FROM Fact_Sales f
JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY d.year, d.quarter, d.month, d.month_name
ORDER BY d.year, d.month;
```

### 6. Sample Input
Calendar dates: `2024-02-29` (Leap day) and `2026-12-21` (Monday).

### 7. Expected Output

| date_key | full_date | day | day_name | week_of_year | month | month_name | quarter | quarter_name | year | is_weekend |
|---:|---|---:|---|---:|---:|---|---:|---|---:|---:|
| 20240229 | 2024-02-29 | 29 | Thursday | 9 | 2 | February | 1 | Q1 | 2024 | 0 |
| 20261221 | 2026-12-21 | 21 | Monday | 52 | 12 | December | 4 | Q4 | 2026 | 0 |

### 8. Real-World Example
Retail leadership compares Q4 2024 vs Q4 2025 holiday performance and checks weekend vs weekday revenue splits across Karnataka and Maharashtra stores. Pre-computed `Dim_Date` columns answer all four grains (daily, monthly, quarterly, yearly) using one uniform table.

### 9. Advantages and Limitations
- **Advantages:** Fast integer join (`INT` `date_key`), eliminates non-sargable date functions, supports fiscal/holiday calendars easily, guarantees continuous dates (detects zero-sales days with `LEFT JOIN`).
- **Limitations:** Must be extended forward periodically (e.g., before 2027 begins) so incoming sales dates never fail FK lookup against `Dim_Date`.

### 10. What I Should Explain During the HCL Evaluation
- Point out that `Member 3`'s current loader generates only `730` dates (`sales.min()..max()`), missing 2022–2023 customer registration dates and weekend attributes, whereas Member 2's `seed_date_dimension.sql` populates `1,826` continuous dates (`2022`–`2026`) with `is_weekend`, `day_name`, `week_of_year`, and `quarter_name`.

---

## Q7 — A product selling price changes during the year. How do you preserve historical sales information without recalculating previous transactions?

### 1. Scenario
Product `P0026` (`Laptop 26`) sold for `22,583.00` in February 2024 (`T00003`, `qty=2`, `discount=2258.30`, `net_sales=42907.70`), and later in 2025 the company updates the catalog price in `Dim_Product` to `25,000.00`.

### 2. Problem
If `Fact_Sales` only stored `quantity` and looked up `Dim_Product.unit_price` dynamically—or if ETL rejected historical sales whenever `sales.unit_price != products.unit_price`—updating `Dim_Product.unit_price` would corrupt or delete audited historical financial totals.

### 3. Simple Explanation
Keep catalog pricing (`Dim_Product.unit_price`) completely separate from billed transaction pricing (`Fact_Sales.unit_price_at_sale`). Every sales line stores the exact unit price, discount, `gross_sales`, and `net_sales` captured at checkout. Updating `Dim_Product.unit_price` only affects future orders and never touches existing `Fact_Sales` rows.

### 4. Technical Approach
1. **Python ETL (`python/cleaning.py`):** `clean_sales()` verifies `unit_price > 0` and checks `product_id` existence, preserves historical `sales.unit_price` without rejecting differences vs `products.unit_price`, and logs any variance (flagging `> 20%` variances as suspicious for review in `cleaning_summary.json`).
2. **Fact Table Design (`database/member2/schema_prototype.sql` & `proposed_schema_migration.sql`):** Stores `unit_price_at_sale DECIMAL(12, 2)`, `discount DECIMAL(12, 2)`, `gross_sales DECIMAL(14, 2)`, and `net_sales DECIMAL(14, 2)` directly on `Fact_Sales` with `ON UPDATE RESTRICT` FKs and zero price cascade triggers.
3. **Validation (`database/member2/historical_price_validation.sql`):** Verifies `net_sales = (quantity * unit_price_at_sale) - discount` independently of `Dim_Product.unit_price`.

### 5. SQL / Python Implementation

**MySQL Price Update + Historical Audit Query:**
```sql
-- Catalog price increases in Dim_Product for future transactions
UPDATE Dim_Product
SET unit_price = 25000.00
WHERE product_id = 'P0026';

-- Historical Fact_Sales retains billed price (22583.00) and net_sales (42907.70)
SELECT
    f.transaction_id,
    d.full_date,
    p.product_id,
    f.unit_price_at_sale AS historical_sale_price,
    p.unit_price         AS current_master_price,
    (p.unit_price - f.unit_price_at_sale) AS master_price_delta,
    f.net_sales
FROM Fact_Sales f
JOIN Dim_Product p ON f.product_key = p.product_key
JOIN Dim_Date d    ON f.date_key = d.date_key
WHERE p.product_id = 'P0026'
ORDER BY d.full_date;
```

### 6. Sample Input
- `Fact_Sales` row (`T00003`, `2024-02-27`): `product_id='P0026'`, `qty=2`, `unit_price_at_sale=22583.00`, `discount=2258.30`, `gross_sales=45166.00`, `net_sales=42907.70`
- `Dim_Product` updated in 2025: `unit_price = 25000.00`
- New 2025 order (`T10001`): `qty=1`, `unit_price_at_sale=25000.00`, `discount=0.00`, `net_sales=25000.00`

### 7. Expected Output

| transaction_id | full_date | product_id | historical_sale_price | current_master_price | master_price_delta | net_sales |
|---|---|---|---:|---:|---:|---:|
| T00003 | 2024-02-27 | P0026 | 22583.00 | 25000.00 | 2417.00 | 42907.70 |
| T10001 | 2025-08-01 | P0026 | 25000.00 | 25000.00 | 0.00 | 25000.00 |

### 8. Real-World Example
Electronics and grocery SKUs change prices due to vendor cost increases, festival markdowns, and regional promotions. Financial statements for Q1 must never change just because Q3 inflation raises a laptop's MRP.

### 9. Advantages and Limitations
- **Advantages:** Guarantee of immutable audited revenue; enables price-elasticity and margin-over-time analysis by comparing `unit_price_at_sale` against current `Dim_Product.unit_price`.
- **Limitations:** Slightly wider `Fact_Sales` row (`unit_price_at_sale` + `gross_sales` stored per line), and genuine POS pricing bugs must be flagged via variance thresholds (`>20%`) rather than naive equality rejections.

### 10. What I Should Explain During the HCL Evaluation
- Emphasize that fact tables record **historical events**, not live lookups.
- Highlight both our Python rule (preserve `sales.unit_price`, flag variances for audit review) and our MySQL design (`unit_price_at_sale`, `gross_sales`, `net_sales` stored with `DECIMAL` precision).

---

## Q10 — The company expands from 5 stores to 100 stores and expects millions of monthly transactions. How would you scale the data warehouse?

### 1. Scenario
The retail business scales from a small footprint (5–20 stores, 10,000 lines) to 100 stores processing millions of sales lines every month (tens of millions of rows per year).

### 2. Problem
Full-table `pd.read_csv()` loads in Python memory, row-by-row foreign-key dictionary mapping, unpartitioned MySQL InnoDB tables, and ad-hoc BI scans over unindexed millions of rows will cause out-of-memory failures, multi-hour batch windows, lock contention, and slow dashboards.

### 3. Simple Explanation
We scale across five layers while keeping the same Star Schema model:
1. **Incremental ETL:** Process only new/changed daily slices (by timestamp/watermark) instead of reloading all history.
2. **Chunked / Distributed Processing:** Stream CSV/Parquet batches using `pandas` chunking, `Polars`, or `PySpark`, and bulk-load into MySQL staging tables (`LOAD DATA INFILE`) instead of slow single-row inserts.
3. **Monthly Table Partitioning:** Split `Fact_Sales` by `date_key` (`RANGE` monthly partitions) so queries scan only relevant months (partition pruning) and old partitions archive cheaply.
4. **Covering Composite Indexes & Pre-Aggregated Marts:** Index `(date_key, store_key)` and `(date_key, product_key)`, and maintain pre-aggregated daily summary tables for dashboards.
5. **Read Replicas / Columnar Warehouse Migration:** Route heavy BI analytics to MySQL read replicas or migrate analytical storage to a columnar cloud warehouse (BigQuery, Snowflake, Redshift) as data grows toward hundreds of millions of rows.

### 4. Technical Approach
- **Partitioning in MySQL 8:** Partition `Fact_Sales` by `RANGE (date_key)` (monthly partitions `p202501`, `p202502`, ...). MySQL requires the partition column (`date_key`) to be part of every `PRIMARY KEY` / `UNIQUE KEY` (`PRIMARY KEY (sales_key, date_key)`).
- **Indexing & Memory:** Configure `innodb_buffer_pool_size` (~70% RAM on dedicated DB host), keep composite covering indexes aligned to query predicates, and drop redundant low-selectivity indexes.
- **Staging + Bulk Upsert:** Load daily increments into an unindexed staging table via `LOAD DATA INFILE` (or parallel chunked batches), validate FK keys in SQL set-based joins, and `INSERT INTO Fact_Sales SELECT ...`.
- **Summary Tables:** Refresh `Agg_Daily_Store_Sales` incrementally after each ETL run so executive KPI queries hit ~36,500 rows/year (100 stores x 365 days) rather than scanning 60M+ raw lines.

### 5. SQL / Python Implementation

**Partitioned MySQL 8 `Fact_Sales` DDL:**
```sql
CREATE TABLE Fact_Sales_Partitioned (
    sales_key          BIGINT         NOT NULL AUTO_INCREMENT,
    transaction_id     VARCHAR(20)    NOT NULL,
    customer_key       INT            NOT NULL,
    product_key        INT            NOT NULL,
    store_key          INT            NOT NULL,
    date_key           INT            NOT NULL,
    quantity           INT            NOT NULL,
    unit_price_at_sale DECIMAL(12, 2) NOT NULL,
    discount           DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    gross_sales        DECIMAL(14, 2) NOT NULL,
    net_sales          DECIMAL(14, 2) NOT NULL,
    payment_mode       VARCHAR(50)    NOT NULL,
    PRIMARY KEY (sales_key, date_key),
    INDEX idx_part_tx_prod (transaction_id, product_key),
    INDEX idx_part_date_store (date_key, store_key),
    INDEX idx_part_date_prod (date_key, product_key)
)
PARTITION BY RANGE (date_key) (
    PARTITION p202501 VALUES LESS THAN (20250201),
    PARTITION p202502 VALUES LESS THAN (20250301),
    PARTITION p202503 VALUES LESS THAN (20250401),
    PARTITION p_future VALUES LESS THAN MAXVALUE
);
```

**Chunked Incremental Python ETL Pattern:**
```python
def stream_clean_and_stage(csv_path: Path, last_watermark: str, chunk_size: int = 50_000) -> int:
    processed = 0
    for chunk in pd.read_csv(csv_path, chunksize=chunk_size):
        incremental = chunk[chunk["transaction_date"] > last_watermark]
        if not incremental.empty:
            # Clean, validate, and bulk-insert batch into staging / Fact_Sales
            processed += len(incremental)
    return processed
```

### 6. Sample Input
- 100 stores x ~1,650 transaction lines/store/day ≈ 5,000,000 lines/month (60M lines/year).
- Executive query filtering February 2025: `WHERE date_key BETWEEN 20250201 AND 20250228`.

### 7. Expected Output
- **Partition Pruning (`EXPLAIN`):** Reads only partition `p202502` (~5M rows instead of 60M rows -> ~91% I/O reduction).
- **ETL Throughput:** Daily incremental batch (~167k lines/day) runs in bounded memory using chunked streaming instead of reloading 60M rows.
- **Dashboard Latency:** Daily store KPI dashboard queries `Agg_Daily_Store_Sales` in sub-second latency.

### 8. Real-World Example
During festival peak sales across 100 stores, regional managers monitor hourly/daily store revenue while nightly ETL ingests millions of POS lines. Partitioning, read replicas, incremental loading, and daily aggregate tables keep BI dashboards responsive without stalling POS ingestion.

### 9. Advantages and Limitations
- **Advantages:** Linear batch scalability, fast partition pruning and data archival (`DROP PARTITION`), bounded Python memory, and sub-second dashboard responses via aggregates.
- **Limitations:** MySQL partitioned tables do not support foreign-key constraints directly on partitioned child tables (referential integrity must be enforced in the ETL/staging validation step), and beyond ~500M–1B rows, migrating analytics to a columnar OLAP engine (Snowflake/BigQuery/Redshift) is superior to single-node MySQL.

### 10. What I Should Explain During the HCL Evaluation
- Present a clear 4-pillar scaling plan: **Incremental/Chunked ETL** (watermark + PySpark/Polars + `LOAD DATA INFILE`), **Partitioning** (`RANGE (date_key)` + MySQL's `date_key` PK rule & FK trade-off), **Indexing & Aggregates** (covering `(date_key, store_key)` + `Agg_Daily_Store_Sales`), and **Read Replicas / Columnar Cloud DWH** for long-term growth.
