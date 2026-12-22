
USE retail_sales_dwh;

-- =====================================================
-- RETAIL SALES DATA WAREHOUSE
-- Member 4: SQL Data Validation
-- Author: Nimmanapalli Ukesh Reddy
-- =====================================================


-- V1. Warehouse record count verification

SELECT 'Dim_Customer' AS table_name,
       COUNT(*) AS actual_count,
       998 AS expected_count,
       IF(COUNT(*) = 998, 'PASS', 'FAIL') AS status
FROM Dim_Customer

UNION ALL

SELECT 'Dim_Product', COUNT(*), 198,
       IF(COUNT(*) = 198, 'PASS', 'FAIL')
FROM Dim_Product

UNION ALL

SELECT 'Dim_Store', COUNT(*), 20,
       IF(COUNT(*) = 20, 'PASS', 'FAIL')
FROM Dim_Store

UNION ALL

SELECT 'Dim_Date', COUNT(*), 730,
       IF(COUNT(*) = 730, 'PASS', 'FAIL')
FROM Dim_Date

UNION ALL

SELECT 'Fact_Sales', COUNT(*), 9985,
       IF(COUNT(*) = 9985, 'PASS', 'FAIL')
FROM Fact_Sales;


-- V2. Duplicate transaction ID validation

SELECT
    COUNT(*) AS total_records,
    COUNT(DISTINCT transaction_id) AS unique_transactions,
    COUNT(*) - COUNT(DISTINCT transaction_id)
        AS duplicate_transactions,
    IF(COUNT(*) = COUNT(DISTINCT transaction_id),
       'PASS', 'FAIL') AS status
FROM Fact_Sales;


-- V3. Duplicate dimension business IDs

SELECT 'Customer ID' AS validation,
       COUNT(*) - COUNT(DISTINCT customer_id) AS duplicates
FROM Dim_Customer

UNION ALL

SELECT 'Product ID',
       COUNT(*) - COUNT(DISTINCT product_id)
FROM Dim_Product

UNION ALL

SELECT 'Store ID',
       COUNT(*) - COUNT(DISTINCT store_id)
FROM Dim_Store

UNION ALL

SELECT 'Date Key',
       COUNT(*) - COUNT(DISTINCT date_key)
FROM Dim_Date;


-- V4. Foreign key integrity validation

SELECT 'Customer reference' AS validation,
       COUNT(*) AS invalid_records,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS status
FROM Fact_Sales f
LEFT JOIN Dim_Customer c
    ON f.customer_key = c.customer_key
WHERE c.customer_key IS NULL

UNION ALL

SELECT 'Product reference', COUNT(*),
       IF(COUNT(*) = 0, 'PASS', 'FAIL')
FROM Fact_Sales f
LEFT JOIN Dim_Product p
    ON f.product_key = p.product_key
WHERE p.product_key IS NULL

UNION ALL

SELECT 'Store reference', COUNT(*),
       IF(COUNT(*) = 0, 'PASS', 'FAIL')
FROM Fact_Sales f
LEFT JOIN Dim_Store s
    ON f.store_key = s.store_key
WHERE s.store_key IS NULL

UNION ALL

SELECT 'Date reference', COUNT(*),
       IF(COUNT(*) = 0, 'PASS', 'FAIL')
FROM Fact_Sales f
LEFT JOIN Dim_Date d
    ON f.date_key = d.date_key
WHERE d.date_key IS NULL;


-- V5. Invalid numerical values

SELECT 'Invalid quantity' AS validation,
       COUNT(*) AS invalid_records,
       IF(COUNT(*) = 0, 'PASS', 'FAIL') AS status
FROM Fact_Sales
WHERE quantity <= 0

UNION ALL

SELECT 'Invalid unit price', COUNT(*),
       IF(COUNT(*) = 0, 'PASS', 'FAIL')
FROM Fact_Sales
WHERE unit_price <= 0

UNION ALL

SELECT 'Invalid discount', COUNT(*),
       IF(COUNT(*) = 0, 'PASS', 'FAIL')
FROM Fact_Sales
WHERE discount < 0
   OR discount > quantity * unit_price

UNION ALL

SELECT 'Negative net sales', COUNT(*),
       IF(COUNT(*) = 0, 'PASS', 'FAIL')
FROM Fact_Sales
WHERE net_sales < 0;


-- V6. Net sales calculation validation

SELECT
    COUNT(*) AS incorrect_net_sales,
    IF(COUNT(*) = 0, 'PASS', 'FAIL') AS status
FROM Fact_Sales
WHERE net_sales <>
      ROUND(quantity * unit_price - discount, 2);


-- V7. Revenue reconciliation

SELECT
    ROUND(SUM(net_sales), 2) AS stored_revenue,
    ROUND(SUM(quantity * unit_price - discount), 2)
        AS calculated_revenue,
    ROUND(
        SUM(net_sales) -
        SUM(quantity * unit_price - discount), 2
    ) AS revenue_difference,
    IF(
        SUM(net_sales) =
        SUM(quantity * unit_price - discount),
        'PASS', 'FAIL'
    ) AS status
FROM Fact_Sales;


-- V8. Source-to-target reconciliation
-- Raw and rejected counts obtained from CSV inspection.

SELECT
    10000 AS raw_sales_records,
    15 AS rejected_sales_records,
    9985 AS expected_cleaned_records,
    COUNT(*) AS loaded_fact_records,
    10000 - 15 - COUNT(*) AS unexplained_difference,
    IF(COUNT(*) = 10000 - 15,
       'PASS', 'FAIL') AS status
FROM Fact_Sales;


-- V9. Missing customer emails

SELECT
    COUNT(*) AS missing_customer_emails,
    IF(COUNT(*) = 0, 'PASS', 'WARNING') AS status
FROM Dim_Customer
WHERE email IS NULL OR TRIM(email) = '';


-- V10. Transaction date range validation

SELECT
    MIN(d.full_date) AS earliest_transaction,
    MAX(d.full_date) AS latest_transaction,
    COUNT(DISTINCT f.date_key) AS active_sales_dates,
    IF(
        MIN(d.full_date) = '2024-01-01'
        AND MAX(d.full_date) = '2025-12-30',
        'PASS', 'FAIL'
    ) AS status
FROM Fact_Sales f
JOIN Dim_Date d
    ON f.date_key = d.date_key;


-- V11. Final warehouse KPI reconciliation

SELECT
    COUNT(*) AS fact_records,
    COUNT(DISTINCT transaction_id) AS transactions,
    SUM(quantity) AS total_quantity,
    ROUND(SUM(discount), 2) AS total_discount,
    ROUND(SUM(net_sales), 2) AS total_revenue,
    IF(
        COUNT(*) = 9985
        AND COUNT(DISTINCT transaction_id) = 9985
        AND SUM(quantity) = 29876
        AND SUM(discount) = 59458730.55
        AND SUM(net_sales) = 741399194.45,
        'PASS', 'FAIL'
    ) AS status
FROM Fact_Sales;


-- V12. Duplicate transaction line validation

SELECT
    COUNT(*) AS duplicate_line_groups,
    IF(COUNT(*) = 0, 'PASS', 'FAIL') AS status
FROM (
    SELECT
        transaction_id,
        customer_key,
        product_key,
        store_key,
        date_key,
        quantity,
        unit_price,
        discount,
        payment_mode,
        net_sales
    FROM Fact_Sales
    GROUP BY
        transaction_id,
        customer_key,
        product_key,
        store_key,
        date_key,
        quantity,
        unit_price,
        discount,
        payment_mode,
        net_sales
    HAVING COUNT(*) > 1
) duplicate_lines;


-- END OF SQL DATA VALIDATION
