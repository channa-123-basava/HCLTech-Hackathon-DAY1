# Member 2 Supplementary Database Files (`database/member2/`)

Member 3 maintains the canonical warehouse creation and loading files in `database/` (`create_database.sql`, `create_tables.sql`, `generate_architecture.py`, `load_data.py`). To avoid overwriting Member 3's contributions or introducing a competing production loader, all Member 2 warehouse enhancements, gap analyses, proposed migrations, and validation scripts live here under `database/member2/`.

## Contents

| File | Purpose |
|---|---|
| `integration_gap_report.md` | Detailed gap analysis comparing Member 3's canonical `retail_sales_dwh` schema against hackathon requirements (SCD Type 2, `Fact_Sales` grain, `gross_sales`, `Dim_Date` coverage, `.env` credentials) |
| `proposed_schema_migration.sql` | Non-destructive `ALTER TABLE` proposal (requires Member 3 / Team Lead approval before running against shared tables) |
| `schema_prototype.sql` | Standalone Member 2 Star Schema DDL reference (`Retail_Sales_DWH`) |
| `seed_date_dimension.sql` | Recursive CTE `Dim_Date` population script (`2022-01-01` to `2026-12-31`) |
| `scd_type2_proposal.sql` | `sp_upsert_customer_scd2` stored procedure demonstrating SCD Type 1 (email) and Type 2 (`customer_name`, `city`, `state`) updates |
| `member2_load_prototype.py` | Supporting Member 2 loader prototype & automated live DB validation reporter (uses `.env`, never hardcodes credentials) |
| `validation.sql` | Core warehouse count, FK, duplicate, domain, and financial arithmetic checks |
| `historical_price_validation.sql` | Verifies historical `unit_price` preservation vs `Dim_Product.unit_price` |
| `date_dimension_validation.sql` | Verifies `Dim_Date` range continuity and daily/monthly/quarterly/yearly rollups |
