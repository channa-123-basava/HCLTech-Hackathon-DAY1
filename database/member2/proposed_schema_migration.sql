-- ============================================================================
-- Member 2 Proposed Non-Destructive Schema Migration for retail_sales_dwh
-- Purpose: Align Member 3's canonical retail_sales_dwh tables with full
--          hackathon requirements WITHOUT dropping or truncating existing data.
-- IMPORTANT: Do NOT run against shared tables without Member 3 / Team Lead approval.
-- ============================================================================

USE retail_sales_dwh;

-- ----------------------------------------------------------------------------
-- 1. Upgrade Dim_Customer to support Slowly Changing Dimension Type 2
-- ----------------------------------------------------------------------------
ALTER TABLE Dim_Customer
    DROP INDEX customer_id,
    MODIFY COLUMN customer_id VARCHAR(20) NOT NULL,
    MODIFY COLUMN customer_name VARCHAR(150) NOT NULL,
    MODIFY COLUMN email VARCHAR(255) NULL,
    MODIFY COLUMN city VARCHAR(100) NOT NULL,
    MODIFY COLUMN state VARCHAR(100) NOT NULL,
    MODIFY COLUMN registration_date DATE NOT NULL,
    ADD COLUMN effective_start_date DATE NULL AFTER registration_date,
    ADD COLUMN effective_end_date DATE NOT NULL DEFAULT '9999-12-31' AFTER effective_start_date,
    ADD COLUMN is_current TINYINT(1) NOT NULL DEFAULT 1 AFTER effective_end_date;

-- Backfill effective_start_date safely from registration_date on existing rows
UPDATE Dim_Customer
SET effective_start_date = registration_date
WHERE effective_start_date IS NULL;

ALTER TABLE Dim_Customer
    MODIFY COLUMN effective_start_date DATE NOT NULL,
    ADD UNIQUE KEY uq_dim_customer_biz_effective (customer_id, effective_start_date),
    ADD INDEX idx_dim_customer_id_current (customer_id, is_current),
    ADD INDEX idx_dim_customer_location (state, city),
    ADD CONSTRAINT chk_dim_customer_dates CHECK (effective_end_date >= effective_start_date),
    ADD CONSTRAINT chk_dim_customer_current CHECK (is_current IN (0, 1));

-- ----------------------------------------------------------------------------
-- 2. Harden Dim_Product & Dim_Store types, constraints, and indexes
-- ----------------------------------------------------------------------------
ALTER TABLE Dim_Product
    MODIFY COLUMN product_id VARCHAR(20) NOT NULL,
    MODIFY COLUMN product_name VARCHAR(200) NOT NULL,
    MODIFY COLUMN category VARCHAR(100) NOT NULL,
    MODIFY COLUMN unit_price DECIMAL(12, 2) NOT NULL,
    MODIFY COLUMN supplier_name VARCHAR(150) NOT NULL,
    ADD INDEX idx_dim_product_category (category),
    ADD CONSTRAINT chk_dim_product_price CHECK (unit_price > 0);

ALTER TABLE Dim_Store
    MODIFY COLUMN store_id VARCHAR(20) NOT NULL,
    MODIFY COLUMN store_name VARCHAR(150) NOT NULL,
    MODIFY COLUMN city VARCHAR(100) NOT NULL,
    MODIFY COLUMN state VARCHAR(100) NOT NULL,
    MODIFY COLUMN store_manager VARCHAR(150) NOT NULL,
    ADD INDEX idx_dim_store_location (state, city);

-- ----------------------------------------------------------------------------
-- 3. Extend Dim_Date with weekday/weekend & analytical hierarchy attributes
-- ----------------------------------------------------------------------------
ALTER TABLE Dim_Date
    ADD COLUMN day_of_week TINYINT NULL AFTER day,
    ADD COLUMN day_name VARCHAR(15) NULL AFTER day_of_week,
    ADD COLUMN week_of_year TINYINT NULL AFTER day_name,
    ADD COLUMN quarter_name VARCHAR(6) NULL AFTER quarter,
    ADD COLUMN is_weekend TINYINT(1) NULL AFTER year;

UPDATE Dim_Date
SET
    day_of_week  = DAYOFWEEK(full_date),
    day_name     = DAYNAME(full_date),
    week_of_year = WEEK(full_date, 3),
    quarter_name = CONCAT('Q', quarter),
    is_weekend   = CASE WHEN DAYOFWEEK(full_date) IN (1, 7) THEN 1 ELSE 0 END
WHERE day_name IS NULL;

ALTER TABLE Dim_Date
    MODIFY COLUMN day_of_week TINYINT NOT NULL,
    MODIFY COLUMN day_name VARCHAR(15) NOT NULL,
    MODIFY COLUMN week_of_year TINYINT NOT NULL,
    MODIFY COLUMN quarter_name VARCHAR(6) NOT NULL,
    MODIFY COLUMN is_weekend TINYINT(1) NOT NULL,
    ADD INDEX idx_dim_date_ymq (year, quarter, month),
    ADD CONSTRAINT chk_dim_date_weekend CHECK (is_weekend IN (0, 1));

-- ----------------------------------------------------------------------------
-- 4. Upgrade Fact_Sales: Remove blocking transaction_id UNIQUE constraint,
--    preserve historical unit_price_at_sale, add gross_sales & CHECK rules.
-- ----------------------------------------------------------------------------
ALTER TABLE Fact_Sales
    DROP INDEX transaction_id,
    CHANGE COLUMN unit_price unit_price_at_sale DECIMAL(12, 2) NOT NULL,
    ADD COLUMN gross_sales DECIMAL(14, 2) NULL AFTER discount,
    MODIFY COLUMN payment_mode VARCHAR(50) NOT NULL;

UPDATE Fact_Sales
SET gross_sales = ROUND(quantity * unit_price_at_sale, 2)
WHERE gross_sales IS NULL;

ALTER TABLE Fact_Sales
    MODIFY COLUMN gross_sales DECIMAL(14, 2) NOT NULL,
    ADD INDEX idx_fact_sales_tx_product (transaction_id, product_key),
    ADD INDEX idx_fact_sales_date_store (date_key, store_key),
    ADD INDEX idx_fact_sales_payment (payment_mode),
    ADD CONSTRAINT chk_fact_sales_qty CHECK (quantity > 0),
    ADD CONSTRAINT chk_fact_sales_price CHECK (unit_price_at_sale > 0),
    ADD CONSTRAINT chk_fact_sales_discount CHECK (discount >= 0 AND discount <= gross_sales),
    ADD CONSTRAINT chk_fact_sales_net CHECK (net_sales >= 0);
