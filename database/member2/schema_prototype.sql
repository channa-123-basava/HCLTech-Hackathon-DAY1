-- ============================================================================
-- Retail Sales Data Warehouse (Star Schema) - MySQL 8.0 DDL
-- Database: Retail_Sales_DWH
-- Fact Grain: One row per product line within a sales transaction
--             Unique grain key: (transaction_id, product_key)
-- ============================================================================

CREATE DATABASE IF NOT EXISTS Retail_Sales_DWH
    CHARACTER SET utf8mb4
    COLLATE utf8mb4_unicode_ci;

USE Retail_Sales_DWH;

-- ----------------------------------------------------------------------------
-- 1. Dim_Customer (Supports Slowly Changing Dimension Type 2)
--    customer_id is NOT unique by itself because historical versions exist.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Customer (
    customer_key          INT           NOT NULL AUTO_INCREMENT,
    customer_id           VARCHAR(20)   NOT NULL,
    customer_name         VARCHAR(150)  NOT NULL,
    email                 VARCHAR(255)  NULL,
    city                  VARCHAR(100)  NOT NULL,
    state                 VARCHAR(100)  NOT NULL,
    registration_date     DATE          NOT NULL,
    effective_start_date  DATE          NOT NULL,
    effective_end_date    DATE          NOT NULL DEFAULT '9999-12-31',
    is_current            TINYINT(1)    NOT NULL DEFAULT 1,
    created_at            TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (customer_key),
    UNIQUE KEY uq_dim_customer_biz_effective (customer_id, effective_start_date),
    INDEX idx_dim_customer_id_current (customer_id, is_current),
    INDEX idx_dim_customer_location (state, city),
    CONSTRAINT chk_dim_customer_dates CHECK (effective_end_date >= effective_start_date),
    CONSTRAINT chk_dim_customer_current CHECK (is_current IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 2. Dim_Product
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Product (
    product_key    INT            NOT NULL AUTO_INCREMENT,
    product_id     VARCHAR(20)    NOT NULL,
    product_name   VARCHAR(200)   NOT NULL,
    category       VARCHAR(100)   NOT NULL,
    unit_price     DECIMAL(12, 2) NOT NULL,
    supplier_name  VARCHAR(150)   NOT NULL,
    created_at     TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (product_key),
    UNIQUE KEY uq_dim_product_id (product_id),
    INDEX idx_dim_product_category (category),
    CONSTRAINT chk_dim_product_price CHECK (unit_price > 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 3. Dim_Store
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Store (
    store_key      INT           NOT NULL AUTO_INCREMENT,
    store_id       VARCHAR(20)   NOT NULL,
    store_name     VARCHAR(150)  NOT NULL,
    city           VARCHAR(100)  NOT NULL,
    state          VARCHAR(100)  NOT NULL,
    store_manager  VARCHAR(150)  NOT NULL,
    created_at     TIMESTAMP     NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (store_key),
    UNIQUE KEY uq_dim_store_id (store_id),
    INDEX idx_dim_store_location (state, city)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 4. Dim_Date (Smart integer surrogate key YYYYMMDD)
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Dim_Date (
    date_key       INT          NOT NULL,
    full_date      DATE         NOT NULL,
    day_of_month   TINYINT      NOT NULL,
    day_of_week    TINYINT      NOT NULL,
    day_name       VARCHAR(15)  NOT NULL,
    week_of_year   TINYINT      NOT NULL,
    month_number   TINYINT      NOT NULL,
    month_name     VARCHAR(15)  NOT NULL,
    quarter_number TINYINT      NOT NULL,
    quarter_name   VARCHAR(6)   NOT NULL,
    year_number    SMALLINT     NOT NULL,
    is_weekend     TINYINT(1)   NOT NULL,
    PRIMARY KEY (date_key),
    UNIQUE KEY uq_dim_date_full_date (full_date),
    INDEX idx_dim_date_ymq (year_number, quarter_number, month_number),
    CONSTRAINT chk_dim_date_month CHECK (month_number BETWEEN 1 AND 12),
    CONSTRAINT chk_dim_date_quarter CHECK (quarter_number BETWEEN 1 AND 4),
    CONSTRAINT chk_dim_date_weekend CHECK (is_weekend IN (0, 1))
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- ----------------------------------------------------------------------------
-- 5. Fact_Sales
--    Grain: One row per product line in a sales transaction.
--    transaction_id can repeat across different product_key lines.
--    Verified on cleaned_sales.csv (9,986 rows): (transaction_id, product_id)
--    uniquely identifies each source line (0 duplicates). If future POS feeds
--    allow duplicate SKUs on one receipt, replace uq_fact_sales_grain with a
--    non-unique index and add a line_number column.
-- ----------------------------------------------------------------------------
CREATE TABLE IF NOT EXISTS Fact_Sales (
    sales_key           BIGINT         NOT NULL AUTO_INCREMENT,
    transaction_id      VARCHAR(20)    NOT NULL,
    customer_key        INT            NOT NULL,
    product_key         INT            NOT NULL,
    store_key           INT            NOT NULL,
    date_key            INT            NOT NULL,
    quantity            INT            NOT NULL,
    unit_price_at_sale  DECIMAL(12, 2) NOT NULL,
    discount            DECIMAL(12, 2) NOT NULL DEFAULT 0.00,
    gross_sales         DECIMAL(14, 2) NOT NULL,
    net_sales           DECIMAL(14, 2) NOT NULL,
    payment_mode        VARCHAR(50)    NOT NULL,
    created_at          TIMESTAMP      NOT NULL DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (sales_key),
    UNIQUE KEY uq_fact_sales_grain (transaction_id, product_key),
    INDEX idx_fact_sales_date (date_key),
    INDEX idx_fact_sales_customer (customer_key),
    INDEX idx_fact_sales_product (product_key),
    INDEX idx_fact_sales_store (store_key),
    INDEX idx_fact_sales_date_store (date_key, store_key),
    INDEX idx_fact_sales_payment (payment_mode),
    CONSTRAINT fk_fact_sales_customer
        FOREIGN KEY (customer_key) REFERENCES Dim_Customer(customer_key)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_fact_sales_product
        FOREIGN KEY (product_key) REFERENCES Dim_Product(product_key)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_fact_sales_store
        FOREIGN KEY (store_key) REFERENCES Dim_Store(store_key)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT fk_fact_sales_date
        FOREIGN KEY (date_key) REFERENCES Dim_Date(date_key)
        ON UPDATE RESTRICT ON DELETE RESTRICT,
    CONSTRAINT chk_fact_sales_qty CHECK (quantity > 0),
    CONSTRAINT chk_fact_sales_price CHECK (unit_price_at_sale > 0),
    CONSTRAINT chk_fact_sales_discount CHECK (discount >= 0 AND discount <= gross_sales),
    CONSTRAINT chk_fact_sales_net CHECK (net_sales >= 0)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
