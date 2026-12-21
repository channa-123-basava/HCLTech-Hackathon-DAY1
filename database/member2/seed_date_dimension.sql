-- ============================================================================
-- Seed Dim_Date for Retail_Sales_DWH (2022-01-01 to 2026-12-31)
-- Covers customer registration dates (2022-2023), sales dates (2024-2025),
-- and current operational reporting year (2026).
-- ============================================================================

USE Retail_Sales_DWH;

SET SESSION cte_max_recursion_depth = 5000;

INSERT IGNORE INTO Dim_Date (
    date_key,
    full_date,
    day_of_month,
    day_of_week,
    day_name,
    week_of_year,
    month_number,
    month_name,
    quarter_number,
    quarter_name,
    year_number,
    is_weekend
)
WITH RECURSIVE date_series AS (
    SELECT DATE('2022-01-01') AS dt
    UNION ALL
    SELECT DATE_ADD(dt, INTERVAL 1 DAY)
    FROM date_series
    WHERE dt < DATE('2026-12-31')
)
SELECT
    CAST(DATE_FORMAT(dt, '%Y%m%d') AS UNSIGNED) AS date_key,
    dt                                          AS full_date,
    DAY(dt)                                     AS day_of_month,
    DAYOFWEEK(dt)                               AS day_of_week,
    DAYNAME(dt)                                 AS day_name,
    WEEK(dt, 3)                                 AS week_of_year,
    MONTH(dt)                                   AS month_number,
    MONTHNAME(dt)                               AS month_name,
    QUARTER(dt)                                 AS quarter_number,
    CONCAT('Q', QUARTER(dt))                    AS quarter_name,
    YEAR(dt)                                    AS year_number,
    CASE WHEN DAYOFWEEK(dt) IN (1, 7) THEN 1 ELSE 0 END AS is_weekend
FROM date_series;
