-- ============================================================================
-- Member 2 Comprehensive Data Warehouse Validation Script (MySQL 8.0)
-- Compatible with canonical retail_sales_dwh (checks structure, keys, integrity,
-- arithmetic, and multi-product transaction support).
-- ============================================================================

USE retail_sales_dwh;

-- 1. Table Record Counts
SELECT 'Dim_Customer' AS table_name, COUNT(*) AS row_count FROM Dim_Customer
UNION ALL
SELECT 'Dim_Product', COUNT(*) FROM Dim_Product
UNION ALL
SELECT 'Dim_Store', COUNT(*) FROM Dim_Store
UNION ALL
SELECT 'Dim_Date', COUNT(*) FROM Dim_Date
UNION ALL
SELECT 'Fact_Sales', COUNT(*) FROM Fact_Sales;

-- 2. Duplicate Business Key Checks (Expected: 0)
SELECT 'Duplicate Dim_Customer.customer_id' AS check_name, COUNT(*) AS violations
FROM (SELECT customer_id FROM Dim_Customer GROUP BY customer_id HAVING COUNT(*) > 1) c
UNION ALL
SELECT 'Duplicate Dim_Product.product_id', COUNT(*)
FROM (SELECT product_id FROM Dim_Product GROUP BY product_id HAVING COUNT(*) > 1) p
UNION ALL
SELECT 'Duplicate Dim_Store.store_id', COUNT(*)
FROM (SELECT store_id FROM Dim_Store GROUP BY store_id HAVING COUNT(*) > 1) s
UNION ALL
SELECT 'Duplicate Fact_Sales (transaction_id, product_key)', COUNT(*)
FROM (SELECT transaction_id, product_key FROM Fact_Sales GROUP BY transaction_id, product_key HAVING COUNT(*) > 1) f;

-- 3. Referential Integrity / Orphan Foreign Keys (Expected: 0)
SELECT
    (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Customer c ON f.customer_key = c.customer_key WHERE c.customer_key IS NULL) AS orphan_customers,
    (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Product p ON f.product_key = p.product_key WHERE p.product_key IS NULL) AS orphan_products,
    (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Store s ON f.store_key = s.store_key WHERE s.store_key IS NULL) AS orphan_stores,
    (SELECT COUNT(*) FROM Fact_Sales f LEFT JOIN Dim_Date d ON f.date_key = d.date_key WHERE d.date_key IS NULL) AS orphan_dates;

-- 4. Financial & Domain Bounds Reconciliation
SELECT
    COUNT(*) AS total_fact_rows,
    SUM(CASE WHEN quantity <= 0 THEN 1 ELSE 0 END) AS invalid_qty_rows,
    SUM(CASE WHEN unit_price <= 0 THEN 1 ELSE 0 END) AS invalid_price_rows,
    SUM(CASE WHEN discount < 0 OR discount > ROUND(quantity * unit_price, 2) THEN 1 ELSE 0 END) AS invalid_discount_rows,
    SUM(CASE WHEN ABS(net_sales - ROUND((quantity * unit_price) - discount, 2)) > 0.001 THEN 1 ELSE 0 END) AS net_sales_mismatches,
    ROUND(SUM(quantity * unit_price), 2) AS calculated_gross_sales,
    ROUND(SUM(discount), 2) AS total_discount,
    ROUND(SUM(net_sales), 2) AS total_net_sales
FROM Fact_Sales;

-- 5. Multi-Product Transaction Basket Support Check
SELECT
    COUNT(*) AS multi_product_transactions
FROM (
    SELECT transaction_id
    FROM Fact_Sales
    GROUP BY transaction_id
    HAVING COUNT(*) > 1
) tx;
