-- ============================================================================
-- Member 2 Dim_Date Coverage & Analytical Validation Queries (MySQL 8.0)
-- ============================================================================

USE retail_sales_dwh;

-- 1. Date dimension span, total rows, and gap detection
SELECT
    MIN(full_date) AS min_date,
    MAX(full_date) AS max_date,
    COUNT(*) AS total_date_rows,
    DATEDIFF(MAX(full_date), MIN(full_date)) + 1 AS expected_contiguous_days,
    (DATEDIFF(MAX(full_date), MIN(full_date)) + 1) - COUNT(*) AS missing_days
FROM Dim_Date;

-- 2. Verify every Fact_Sales date_key resolves to Dim_Date
SELECT
    COUNT(*) AS orphan_date_keys
FROM Fact_Sales f
LEFT JOIN Dim_Date d ON f.date_key = d.date_key
WHERE d.date_key IS NULL;

-- 3. Verify whether customer registration dates are covered by Dim_Date
SELECT
    COUNT(*) AS total_customers,
    SUM(CASE WHEN d.date_key IS NULL THEN 1 ELSE 0 END) AS registration_dates_outside_dim_date
FROM Dim_Customer c
LEFT JOIN Dim_Date d ON c.registration_date = d.full_date;

-- 4. Daily, Monthly, Quarterly, and Yearly analytical rollups
SELECT
    d.year,
    d.quarter,
    d.month,
    d.month_name,
    COUNT(f.sales_key) AS line_items,
    SUM(f.quantity) AS total_units,
    ROUND(SUM(f.net_sales), 2) AS total_net_sales
FROM Fact_Sales f
JOIN Dim_Date d ON f.date_key = d.date_key
GROUP BY d.year, d.quarter, d.month, d.month_name
ORDER BY d.year, d.month;
