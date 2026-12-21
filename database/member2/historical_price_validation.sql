-- ============================================================================
-- Member 2 Historical Unit Price Preservation Validation Queries (MySQL 8.0)
-- Works with Member 3's canonical column (unit_price) or migrated (unit_price_at_sale).
-- Replace column name unit_price <-> unit_price_at_sale if inspecting migrated table.
-- ============================================================================

USE retail_sales_dwh;

-- 1. Verify every Fact_Sales row stores a positive billed unit price
SELECT
    COUNT(*) AS total_sales_lines,
    SUM(CASE WHEN unit_price <= 0 OR unit_price IS NULL THEN 1 ELSE 0 END) AS invalid_sale_price_rows
FROM Fact_Sales;

-- 2. Compare transaction billed price vs current Dim_Product master price
--    Non-zero variances are EXPECTED and VALID whenever product catalog prices change over time.
SELECT
    COUNT(*) AS total_joined_rows,
    SUM(CASE WHEN f.unit_price = p.unit_price THEN 1 ELSE 0 END) AS matching_master_price_rows,
    SUM(CASE WHEN f.unit_price <> p.unit_price THEN 1 ELSE 0 END) AS historical_price_variance_rows
FROM Fact_Sales f
JOIN Dim_Product p ON f.product_key = p.product_key;

-- 3. Inspect any transactions with historical price differences (> 20% flagged suspicious)
SELECT
    f.transaction_id,
    d.full_date,
    p.product_id,
    p.product_name,
    f.unit_price AS sale_unit_price,
    p.unit_price AS current_master_price,
    ROUND(((f.unit_price - p.unit_price) / p.unit_price) * 100, 2) AS pct_difference,
    CASE
        WHEN ABS((f.unit_price - p.unit_price) / p.unit_price) > 0.20 THEN 'REVIEW_SUSPICIOUS'
        ELSE 'HISTORICAL_VARIANCE'
    END AS review_flag
FROM Fact_Sales f
JOIN Dim_Product p ON f.product_key = p.product_key
JOIN Dim_Date d ON f.date_key = d.date_key
WHERE f.unit_price <> p.unit_price
ORDER BY ABS(f.unit_price - p.unit_price) DESC
LIMIT 50;

-- 4. Verify net_sales reflects historical transaction price, not Dim_Product.unit_price
SELECT
    COUNT(*) AS rows_deviating_from_billed_arithmetic
FROM Fact_Sales
WHERE ABS(net_sales - ROUND((quantity * unit_price) - discount, 2)) > 0.001;
