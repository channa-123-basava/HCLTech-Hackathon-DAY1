\# Member 4 – SQL Analytics and Data Validation



\## Individual Details



\- \*\*Name:\*\* Nimmanapalli Ukesh Reddy

\- \*\*USN:\*\* 23BTRCT091

\- \*\*Department:\*\* CSE

\- \*\*Project:\*\* Retail Sales Data Warehouse Development

\- \*\*Role:\*\* SQL Analytics and Data Validation



\## 1. Responsibilities



\- Inspection of raw, cleaned and rejected datasets.

\- Data quality and integrity validation using Python.

\- Business analytics using Pandas and MySQL.

\- Integration and verification of the MySQL data warehouse.

\- Development and execution of 15 SQL business analytics queries.

\- Execution of 12 SQL validation query groups.

\- Preparation of testing reports and execution evidence.



\## 2. Technologies Used



\- Python

\- Pandas

\- MySQL 8.0

\- MySQL Connector

\- Git and GitHub

\- Windows Command Prompt



\## 3. Dataset Reconciliation



| Dataset | Raw | Cleaned | Rejected |

|---|---:|---:|---:|

| Customers | 1000 | 998 | 2 |

| Products | 200 | 198 | 2 |

| Stores | 20 | 20 | 0 |

| Sales | 10000 | 9985 | 15 |

| Total | 11220 | 11201 | 19 |



\## 4. Business Analytics Results



| Metric | Result |

|---|---|

| Total revenue | 741,399,194.45 |

| Total transactions | 9,985 |

| Total quantity sold | 29,876 |

| Total discount | 59,458,730.55 |

| Average transaction value | 74,251.30 |

| Highest-selling product | Mixer 2 |

| Highest-value customer | Sanjay 465 |

| Highest-revenue store | Retail Store 6 |

| Highest-revenue category | Electronics |

| Highest-revenue month | November 2025 |

| Customers without purchases | 50 |

| Products never sold | 10 |

| Above-average purchasing customers | 437 |



\## 5. Testing and Validation



| Testing activity | Result |

|---|---|

| Python data validation | 22 passed, 1 failed |

| Python business analytics | 15 analyses completed |

| SQL business analytics | 15 queries executed successfully |

| SQL validation | 24 passed, 1 warning |

| Invalid foreign keys | 0 |

| Duplicate transactions | 0 |

| Incorrect net sales | 0 |

| Revenue reconciliation difference | 0.00 |

| Unexplained sales record loss | 0 |



\## 6. Issues and Resolutions



\### Missing Customer Emails



Two customer records contained missing email addresses. These records were retained because email is nullable and the missing values do not invalidate sales relationships.



\### Rejected Sales Records



Fifteen invalid sales records were excluded during the team's data cleaning process. All remaining 9,985 records were loaded into the warehouse.



\### Revenue Validation



Revenue was independently calculated using Python and SQL. Both implementations produced identical total revenue.



\## 7. Known Limitations



\- Two missing customer email addresses remain.

\- The current unique transaction ID constraint restricts multi-product transactions sharing the same transaction ID.

\- Source-to-target SQL reconciliation uses previously inspected CSV record counts.

\- Above-average customer analysis considers customers who made purchases.

\- Some validation evidence images were rendered from actual SQL output rather than captured directly from the application window.



\## 8. Individual Deliverables



\- validation/inspect\_datasets.py

\- validation/data\_validation.py

\- validation/business\_analytics.py

\- database/business\_analytics.sql

\- database/data\_validation.sql

\- documentation/member4\_dataset\_inspection.txt

\- documentation/member4\_validation\_report.txt

\- documentation/member4\_validation\_results.csv

\- documentation/member4\_business\_analytics.txt

\- documentation/member4\_sql\_analytics\_results.txt

\- documentation/member4\_sql\_validation\_results.txt

\- documentation/member4\_analytics/

\- documentation/screenshots/member4/



\## 9. Conclusion



Successfully completed the assigned SQL analytics and data validation responsibilities. All 15 SQL business queries executed successfully, and critical warehouse integrity checks passed. Python and MySQL revenue calculations reconciled exactly, demonstrating consistency between the cleaned datasets and the loaded data warehouse.

