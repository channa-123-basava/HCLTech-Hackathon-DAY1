
USE retail_sales_dwh;

-- 1. Customer Dimension
CREATE TABLE IF NOT EXISTS Dim_Customer (
    customer_key INT AUTO_INCREMENT PRIMARY KEY,
    customer_id VARCHAR(10) NOT NULL UNIQUE,
    customer_name VARCHAR(100),
    email VARCHAR(150),
    city VARCHAR(100),
    state VARCHAR(100),
    registration_date DATE
) ENGINE=InnoDB;

-- 2. Product Dimension
CREATE TABLE IF NOT EXISTS Dim_Product (
    product_key INT AUTO_INCREMENT PRIMARY KEY,
    product_id VARCHAR(10) NOT NULL UNIQUE,
    product_name VARCHAR(100),
    category VARCHAR(100),
    unit_price DECIMAL(12,2),
    supplier_name VARCHAR(100)
) ENGINE=InnoDB;

-- 3. Store Dimension
CREATE TABLE IF NOT EXISTS Dim_Store (
    store_key INT AUTO_INCREMENT PRIMARY KEY,
    store_id VARCHAR(10) NOT NULL UNIQUE,
    store_name VARCHAR(100),
    city VARCHAR(100),
    state VARCHAR(100),
    store_manager VARCHAR(100)
) ENGINE=InnoDB;

-- 4. Date Dimension
CREATE TABLE IF NOT EXISTS Dim_Date (
    date_key INT PRIMARY KEY,
    full_date DATE NOT NULL UNIQUE,
    day INT NOT NULL,
    month INT NOT NULL,
    month_name VARCHAR(20) NOT NULL,
    quarter INT NOT NULL,
    year INT NOT NULL
) ENGINE=InnoDB;

-- 5. Sales Fact Table
CREATE TABLE IF NOT EXISTS Fact_Sales (
    sales_key BIGINT AUTO_INCREMENT PRIMARY KEY,
    transaction_id VARCHAR(20) NOT NULL UNIQUE,

    customer_key INT NOT NULL,
    product_key INT NOT NULL,
    store_key INT NOT NULL,
    date_key INT NOT NULL,

    quantity INT NOT NULL,
    unit_price DECIMAL(12,2) NOT NULL,
    discount DECIMAL(12,2) NOT NULL DEFAULT 0,
    payment_mode VARCHAR(50),
    net_sales DECIMAL(14,2) NOT NULL,

    CONSTRAINT fk_sales_customer
        FOREIGN KEY (customer_key)
        REFERENCES Dim_Customer(customer_key),

    CONSTRAINT fk_sales_product
        FOREIGN KEY (product_key)
        REFERENCES Dim_Product(product_key),

    CONSTRAINT fk_sales_store
        FOREIGN KEY (store_key)
        REFERENCES Dim_Store(store_key),

    CONSTRAINT fk_sales_date
        FOREIGN KEY (date_key)
        REFERENCES Dim_Date(date_key),

    INDEX idx_sales_customer (customer_key),
    INDEX idx_sales_product (product_key),
    INDEX idx_sales_store (store_key),
    INDEX idx_sales_date (date_key)
) ENGINE=InnoDB;
