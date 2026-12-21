
# Retail Sales Data Warehouse Design

## HCLTech Hackathon - Day 01

**Role:** Member 3 - Data Warehouse Design & MySQL Integration

**Database:** retail_sales_dwh

---

## 1. Project Objective

The objective of this module is to design and implement a structured retail sales data warehouse using MySQL.

The data warehouse integrates cleaned datasets provided by Member 2 and prepares them for business analytics, reporting, and visualization by Member 4.

## 2. Technologies Used

| Technology | Purpose |
|---|---|
| Python | ETL implementation |
| Pandas | Data processing |
| MySQL Server 8.0 | Data warehouse storage |
| MySQL Connector/Python | Python-MySQL integration |
| MySQL Workbench | Database management and validation |
| Matplotlib | Architecture diagram generation |
| GitHub | Version control and collaboration |
| VS Code | Development environment |

## 3. Data Warehouse Architecture

The data warehouse follows a Star Schema architecture consisting of one central fact table and four dimension tables.

![Retail Sales Data Warehouse Architecture](architecture.png)

## 4. Source Datasets

The cleaned datasets provided by Member 2 are stored in the `data/cleaned/` directory.

| Dataset | Records |
|---|---:|
| cleaned_customers.csv | 998 |
| cleaned_products.csv | 198 |
| cleaned_stores.csv | 20 |
| cleaned_sales.csv | 9985 |
| Total | 11191 |

## 5. Database Design

Database Name: `retail_sales_dwh`

### 5.1 Dim_Customer

Stores customer-related information.

| Column | Description |
|---|---|
| customer_key | Primary key and surrogate key |
| customer_id | Unique customer identifier |
| customer_name | Customer name |
| email | Customer email address |
| city | Customer city |
| state | Customer state |
| registration_date | Customer registration date |

### 5.2 Dim_Product

Stores product-related information.

| Column | Description |
|---|---|
| product_key | Primary key and surrogate key |
| product_id | Unique product identifier |
| product_name | Product name |
| category | Product category |
| unit_price | Product unit price |
| supplier_name | Supplier name |

### 5.3 Dim_Store

Stores retail store information.

| Column | Description |
|---|---|
| store_key | Primary key and surrogate key |
| store_id | Unique store identifier |
| store_name | Store name |
| city | Store city |
| state | Store state |
| store_manager | Store manager name |

### 5.4 Dim_Date

Supports time-based sales analysis.

| Column | Description |
|---|---|
| date_key | Primary key |
| full_date | Calendar date |
| day | Day of the month |
| month | Month number |
| month_name | Month name |
| quarter | Calendar quarter |
| year | Calendar year |

### 5.5 Fact_Sales

Stores retail sales transactions and connects all dimension tables.

| Column | Description |
|---|---|
| sales_key | Primary key |
| transaction_id | Unique transaction identifier |
| customer_key | Foreign key referencing Dim_Customer |
| product_key | Foreign key referencing Dim_Product |
| store_key | Foreign key referencing Dim_Store |
| date_key | Foreign key referencing Dim_Date |
| quantity | Quantity purchased |
| unit_price | Transaction unit price |
| discount | Applied discount |
| payment_mode | Payment method |
| net_sales | Net sales amount |

## 6. Primary and Foreign Key Relationships

| Fact Table Foreign Key | Referenced Primary Key | Relationship |
|---|---|---|
| customer_key | Dim_Customer.customer_key | Many-to-One |
| product_key | Dim_Product.product_key | Many-to-One |
| store_key | Dim_Store.store_key | Many-to-One |
| date_key | Dim_Date.date_key | Many-to-One |

These relationships maintain referential integrity and support efficient analytical queries.

## 7. ETL Pipeline

The ETL pipeline is implemented in Python using Pandas and MySQL Connector.

### Extract

- Read cleaned customer data.
- Read cleaned product data.
- Read cleaned store data.
- Read cleaned sales data.

### Transform

- Convert missing values into SQL-compatible NULL values.
- Prepare dimension records.
- Generate the date dimension.
- Map business identifiers to surrogate keys.
- Prepare sales records with foreign keys.

### Load

- Establish a MySQL database connection.
- Populate customer, product, store, and date dimensions.
- Retrieve dimension surrogate keys.
- Populate the Fact_Sales table.
- Commit database transactions.
- Verify loaded record counts.
- Close the database connection.

## 8. Data Loading Results

| Table | Records Loaded | Status |
|---|---:|---|
| Dim_Customer | 998 | Success |
| Dim_Product | 198 | Success |
| Dim_Store | 20 | Success |
| Dim_Date | 730 | Success |
| Fact_Sales | 9985 | Success |
| Total | 11931 | Success |

## 9. Data Validation

The following validations were performed:

- Duplicate transaction ID validation.
- Sales data missing-value validation.
- Customer reference validation.
- Product reference validation.
- Store reference validation.
- Database record count verification.
- Foreign key relationship verification.

### Foreign Key Validation Query

```sql
SELECT
    COUNT(*) AS total_sales,
    COUNT(c.customer_key) AS valid_customers,
    COUNT(p.product_key) AS valid_products,
    COUNT(s.store_key) AS valid_stores,
    COUNT(d.date_key) AS valid_dates
FROM Fact_Sales f
LEFT JOIN Dim_Customer c
    ON f.customer_key = c.customer_key
LEFT JOIN Dim_Product p
    ON f.product_key = p.product_key
LEFT JOIN Dim_Store s
    ON f.store_key = s.store_key
LEFT JOIN Dim_Date d
    ON f.date_key = d.date_key;
```

### Validation Results

| Validation | Result |
|---|---:|
| Total sales transactions | 9985 |
| Valid customer references | 9985 |
| Valid product references | 9985 |
| Valid store references | 9985 |
| Valid date references | 9985 |
| Invalid foreign key references | 0 |

All sales transactions are correctly linked to their corresponding dimension records.

## 10. Member 3 Deliverables

| File | Purpose |
|---|---|
| database/create_tables.sql | Database and table creation |
| database/load_data.py | Python ETL and MySQL integration |
| database/generate_architecture.py | Architecture diagram generation |
| documentation/architecture.png | Data warehouse architecture diagram |
| documentation/database_design.md | Database design documentation |

## 11. Execution Instructions

### Install Python Dependencies

```bash
python -m pip install pandas mysql-connector-python matplotlib
```

### Create Database and Tables

Execute `database/create_tables.sql` using MySQL Workbench.

### Configure MySQL Connection

Configure the local MySQL connection credentials required by the ETL script.

Do not commit database passwords to GitHub.

### Load Data

From the project root directory, execute:

```bash
python database/load_data.py
```

### Generate Architecture Diagram

```bash
python database/generate_architecture.py
```

## 12. Handoff to Member 4

The data warehouse is ready for analytics and reporting.

Database connection information:

| Parameter | Value |
|---|---|
| Host | localhost |
| Port | 3306 |
| Database | retail_sales_dwh |
| Database Engine | MySQL |

Available tables:

- Dim_Customer
- Dim_Product
- Dim_Store
- Dim_Date
- Fact_Sales

Member 4 can use the data warehouse for:

- Sales performance analysis.
- Customer segmentation.
- Product category analysis.
- Store performance analysis.
- Monthly and yearly sales trends.
- Revenue analysis.
- Business intelligence dashboards.

Team members using a separate MySQL instance must create the schema and execute the ETL script locally before performing analytics.

## 13. Conclusion

The retail sales data warehouse has been successfully designed, implemented, populated, and validated.

A total of 11,931 records have been loaded into five tables, including 9,985 sales transactions.

All sales transactions have valid foreign key relationships with their corresponding dimension tables.

The data warehouse is ready for the next stage of business analytics and reporting.
