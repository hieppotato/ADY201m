# GROUP PROJECT REPORT
## Olist E-Commerce Analytics

* **Course:** ADY201m  
* **Class:** AI2012  
* **Database:** SQL Server  
* **Date:** 2026-06-06  

---

## TABLE OF CONTENTS

* **[I. PROBLEM UNDERSTANDING AND ANALYTICAL APPROACH](#i-problem-understanding-and-analytical-approach)**
  * [1. Problem Statement](#1-problem-statement)
  * [2. Project Objectives](#2-project-objectives)
  * [3. Analytical Approach](#3-analytical-approach)
* **[II. DATA COLLECTION, EXPLORATION, AND PREPROCESSING](#ii-data-collection-exploration-and-preprocessing)**
  * [1. Data Collection](#1-data-collection)
  * [2. Exploratory Data Analysis (EDA)](#2-exploratory-data-analysis-eda)
  * [3. Data Preprocessing and Cleaning](#3-data-preprocessing-and-cleaning)
* **[III. DATA TRANSFORMATION AND ANALYSIS VIEWS](#iii-data-transformation-and-analysis-views)**
  * [1. Cleaned Views (Database Layer)](#1-cleaned-views-database-layer)
  * [2. Analysis Views (Aggregation Layer)](#2-analysis-views-aggregation-layer)
* **[IV. DETAILED JUPYTER NOTEBOOKS ANALYSIS & INSIGHTS](#iv-detailed-jupyter-notebooks-analysis--insights)**
  * [1. P2_01_EDA.ipynb — Core Business Overview & RFM](#1-p2_01_edainpynb--core-business-overview--rfm)
  * [2. P2_02_customer_map.ipynb — Geospatial Analysis](#2-p2_02_customer_mapipynb--geospatial-analysis)
  * [3. P2_03_payments.ipynb — Revenue & Payments Behaviour](#3-p2_03_paymentsipynb--revenue--payments-behaviour)
* **[V. STREAMLIT DASHBOARD SYSTEM IMPLEMENTATION](#v-streamlit-dashboard-system-implementation)**
  * [1. Database Connection & Offline Map Loading](#1-database-connection--offline-map-loading)
  * [2. User Interface Design & Multi-Page Routing](#2-user-interface-design--multi-page-routing)

---

# I. PROBLEM UNDERSTANDING AND ANALYTICAL APPROACH

*Student Guide: This chapter establishes the foundational baseline and justification for your project. Clearly describe the industry context and the practical real-world problem you are trying to solve.*

## 1. Problem Statement

### Project Context
The project operates within the domain of **E-commerce marketplaces**, focusing on the **Brazilian E-Commerce (Olist)** ecosystem. Olist is a prominent Brazilian SaaS (Software as a Service) platform that connects small and medium-sized local sellers with major e-commerce portals (such as Submarino, Americanas, and Mercado Livre) without those sellers needing to manage complex digital marketing, catalog listing, or logistics setups. 

The dataset contains transaction records from 2016 to 2018, mapping customer demographics, logistics tracking points, payment specifications, product attributes, seller details, and customer feedback. It is a highly multi-tenant marketplace where order fulfillment depends on independent, third-party postal carriers and individual sellers scattered across 23+ different Brazilian states.

```
┌─────────────────┐      ┌───────────────┐      ┌─────────────────┐
│     Sellers     ├─────►│ Olist SaaS    ├─────►│ E-Commerce Port │
│ (Local/Small)   │      │ (Integration) │      │ (Major Portals) │
└─────────────────┘      └───────┬───────┘      └────────┬────────┘
                                 │                       │
                                 ▼                       ▼
                         ┌───────────────┐       ┌───────────────┐
                         │ Third-Party   │       │   Customer    │
                         │ Carriers (Log)│       │  (Purchaser)  │
                         └───────────────┘       └───────────────┘
```

### Business / Real-World Problem Identification
While Olist successfully acts as an intermediary, it faces major operational bottlenecks in the Brazilian retail sector:
1. **Severe Logistics Disparities:** Brazil is geographically vast, and transport infrastructure is highly variable. Orders shipped to remote areas (e.g., northern/northeastern states like Acre, Pará, and Bahia) experience long transit times and high freight costs compared to the economically dominant southeastern states (São Paulo, Rio de Janeiro, Minas Gerais).
2. **High Customer Friction & Low Review Ratings:** Long shipping durations and package delays correlate heavily with low customer satisfaction (1-star and 2-star reviews). Since reviews affect customer acquisition and retention, predicting and reducing negative feedback is critical.
3. **Imbalanced Demand-Supply Dynamics:** The concentration of sellers is heavily skewed towards São Paulo, whereas buyers are more geographically distributed. This geographic misalignment increases transport distances, leading to higher shipping fees and delivery delays.
4. **Varying Payment Preferences:** Customers utilize multiple payment options (Boleto Bancário, Credit Cards with installments, and Vouchers). Boleto, a paper-based cash payment method unique to Brazil, delays transaction authorization, impacting order processing cycles.

### Significance of the Problem
Resolving these challenges delivers substantial business value:
* **Logistic Cost Optimization:** Identifying high-freight zones helps Olist optimize partner networks and recruit sellers in underserved regions, reducing average shipping fees.
* **Customer Retention:** Lowering delivery delays improves review scores, fostering trust and repeat purchases.
* **Marketing Precision:** Segmenting customers using RFM (Recency, Frequency, Monetary) allows targeted marketing, lowering customer acquisition cost (CAC) and maximizing lifetime value (LTV).

---

## 2. Project Objectives

### General Objective
To build a comprehensive SQL Server-powered analytical system combined with interactive Python Jupyter Notebooks and a Streamlit dashboard to evaluate transaction trends, identify operational bottlenecks, and segment customers for decision-support.

### Detailed Objectives
* **Data Profiling & Integration:** Ingest and clean the 9 raw datasets, implementing strict database constraints, primary keys, foreign keys, indices, and corrected data types.
* **Operational Performance Assessment:** Track quarterly product and freight revenue trends, identifying dominant states and regional transaction imbalances.
* **Logistics Analysis:** Quantify logistics performance across Brazilian states, calculating average delivery durations and correlating delays with review scores.
* **Customer Segmentation:** Develop a rule-based RFM framework to classify buyers into actionable categories (Champions, Loyal, Recent, At Risk, Lost) to guide targeted marketing.
* **Interactive Presentation:** Launch a local Streamlit dashboard connecting directly to optimized SQL database views, rendering responsive, offline-capable visualizations.

---

## 3. Analytical Approach

### Type of Analysis
The project adopts a hybrid analytical approach combining three major phases:

```
                  ┌─────────────────────────────────────┐
                  │        DESCRIPTIVE ANALYSIS         │
                  │  (Monthly Trends, State GMV, KPIs)  │
                  └──────────────────┬──────────────────┘
                                     │
                                     ▼
                  ┌─────────────────────────────────────┐
                  │         DIAGNOSTIC ANALYSIS         │
                  │ (Delivery vs Review, Correlation Matrix)│
                  └──────────────────┬──────────────────┘
                                     │
                                     ▼
                  ┌─────────────────────────────────────┐
                  │         PREDICTIVE ANALYSIS         │
                  │     (Customer RFM Segmentation)      │
                  └─────────────────────────────────────┘
```

* **Descriptive Analysis:** Used to summarize historical transaction behavior (monthly order trends, quarterly product vs. freight revenues, payment type distribution, and state-level buyer distributions).
* **Diagnostic Analysis:** Employed to inspect variables affecting customer satisfaction (correlating delivery durations against review scores using boxplots, and calculating correlation coefficients across key order parameters).
* **Predictive Analysis (RFM Segmentation):** Applied to group customers based on purchase recency, purchase frequency, and monetary spending.

### Justification
Analyzing data inside the database using SQL Server views ensures a clear segregation of responsibilities. Big data transformations, date calculations, and aggregations are offloaded to SQL Server, while Python handles interactive plotting (Plotly) and dashboard rendering (Streamlit). This minimizes local memory usage, ensures data consistency, and speeds up dashboard responses.

---

# II. DATA COLLECTION, EXPLORATION, AND PREPROCESSING

*Student Guide: To meet the scale expected for a group project, the selected dataset must be relational (comprising multiple tables linked via foreign keys) to fully leverage SQL, with a substantial size (at least several thousand records).*

## 1. Data Collection

### Data Source
The dataset used is the **Brazilian E-Commerce Public Dataset by Olist**, sourced from Kaggle. It contains anonymized real-world transaction records from September 2016 to September 2018.
* **Dataset URL:** [Kaggle Brazilian E-Commerce Dataset](https://www.kaggle.com/datasets/olistbr/brazilian-ecommerce)

### Database Schema
The database is structured as a relational star-like schema containing 9 tables:

```
                            ┌─────────────────────────┐
                            │  olist_order_reviews    │
                            └────────────┬────────────┘
                                         │ FK (order_id)
                                         ▼
  ┌─────────────────────────┐   FK  ┌─────────────────────────┐  FK   ┌─────────────────────────┐
  │   olist_customers       │◄──────┤     olist_orders        ├──────►│  olist_order_payments   │
  └──────────┬──────────────┘       └────────────┬────────────┘       └─────────────────────────┘
             │ FK (zip_prefix)                   │ FK (order_id)
             ▼                                   ▼
  ┌─────────────────────────┐       ┌─────────────────────────┐
  │   olist_geolocation     │       │   olist_order_items     │
  └──────────▲──────────────┘       └──────┬────────────┬─────┘
             │ FK (zip_prefix)             │            │
             │                             │ FK         │ FK (product_id)
    ┌────────┴──────────────┐              │ (seller_id)▼
    │     olist_sellers     │◄─────────────┘        ┌─────────────────────────┐
    └───────────────────────┘                       │     olist_products      │
                                                    └───────────┬─────────────┘
                                                                │ FK (category)
                                                                ▼
                                                    ┌─────────────────────────┐
                                                    │ product_category_trans  │
                                                    └─────────────────────────┘
```

---

### Data Dictionary

#### Table: `olist_orders_dataset` (99,441 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `order_id` | VARCHAR(50) | **🔑 PK** | Unique 32-character hash identifying the order. |
| `customer_id` | VARCHAR(50) | **🔗 FK** | Link to the customer record for this specific transaction. |
| `order_status` | VARCHAR(50) | — | Current state of the order (`delivered`, `shipped`, `canceled`...). |
| `order_purchase_timestamp` | DATETIME2 | — | Exact date and time the order was placed. |
| `order_approved_at` | DATETIME2 | — | Time the transaction payment was approved. |
| `order_delivered_carrier_date`| DATETIME2 | — | Date the package was handed over to the courier. |
| `order_delivered_customer_date`| DATETIME2| — | Date the package reached the customer. |
| `order_estimated_delivery_date`| DATETIME2| — | Target delivery date committed to the customer. |

#### Table: `olist_customers_dataset` (99,441 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `customer_id` | VARCHAR(50) | **🔑 PK** | Unique ID generated per transaction. |
| `customer_unique_id` | VARCHAR(50) | — | Actual unique ID of the buyer (consistent across multiple purchases). |
| `customer_zip_code_prefix` | VARCHAR(50) | **🔗 FK** | 5-digit zip code linked to Geolocation. |
| `customer_city` | VARCHAR(100) | — | Name of the city where the customer resides. |
| `customer_state` | VARCHAR(10) | — | Two-letter state code of the customer. |

#### Table: `olist_order_items_dataset` (112,650 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `order_id` | VARCHAR(50) | **🔑 PK, 🔗 FK**| Composite PK (Part 1). Identifies the transaction order. |
| `order_item_id` | INT | **🔑 PK** | Composite PK (Part 2). Sequential number of item inside the order. |
| `product_id` | VARCHAR(50) | **🔗 FK** | Link to the Products table. |
| `seller_id` | VARCHAR(50) | **🔗 FK** | Link to the Sellers table. |
| `shipping_limit_date` | DATETIME2 | — | Shipping deadline set for the seller to ship the product. |
| `price` | DECIMAL(10,2)| — | Product listing price in BRL. |
| `freight_value` | DECIMAL(10,2)| — | Freight/shipping fee charged for this specific item in BRL. |

#### Table: `olist_order_payments_dataset` (103,886 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `order_id` | VARCHAR(50) | **🔗 FK** | Links to the order database record. |
| `payment_sequential` | INT | — | Sequence number of the payment (for orders split across methods). |
| `payment_type` | VARCHAR(50) | — | Payment channel used (`credit_card`, `boleto`, `voucher`...). |
| `payment_installments` | INT | — | Number of installments selected (Credit card only). |
| `payment_value` | DECIMAL(10,2)| — | Amount charged for this specific payment record in BRL. |

#### Table: `olist_order_reviews_dataset` (99,224 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `review_id` | VARCHAR(50) | — | Unique identifier of the review feedback. |
| `order_id` | VARCHAR(50) | **🔗 FK** | Links to the order record evaluated. |
| `review_score` | INT | — | Rating score (1 to 5 stars). |
| `review_comment_title` | VARCHAR(200) | — | Title of the customer's comment. |
| `review_comment_message` | VARCHAR(MAX) | — | Message detailing the customer's review. |
| `review_creation_date` | DATETIME2 | — | Date the review survey was created. |
| `review_answer_timestamp` | DATETIME2 | — | Date Olist system recorded/answered the survey. |

#### Table: `olist_products_dataset` (32,951 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `product_id` | VARCHAR(50) | **🔑 PK** | Unique identifier of the product. |
| `product_category_name` | VARCHAR(100) | — | Category name in Portuguese. |
| `product_name_lenght` | INT | — | String length of product name. |
| `product_description_lenght`| INT | — | String length of product description. |
| `product_photos_qty` | INT | — | Number of product catalog photos. |
| `product_weight_g` | INT | — | Product weight in grams. |
| `product_length_cm` | INT | — | Product packaging length in centimeters. |
| `product_height_cm` | INT | — | Product packaging height in centimeters. |
| `product_width_cm` | INT | — | Product packaging width in centimeters. |

#### Table: `olist_sellers_dataset` (3,095 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `seller_id` | VARCHAR(50) | **🔑 PK** | Unique identifier of the seller. |
| `seller_zip_code_prefix` | VARCHAR(50) | **🔗 FK** | 5-digit zip code linked to Geolocation. |
| `seller_city` | VARCHAR(100) | — | City name of the seller. |
| `seller_state` | VARCHAR(10) | — | Two-letter state code of the seller. |

#### Table: `olist_geolocation_dataset` (19,177 rows after deduplication)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `geolocation_zip_code_prefix`| VARCHAR(50) | **🔑 PK** | Unique 5-digit postal code. |
| `geolocation_lat` | FLOAT | — | Latitude coordinate of postal prefix. |
| `geolocation_lng` | FLOAT | — | Longitude coordinate of postal prefix. |
| `geolocation_city` | VARCHAR(100) | — | City name mapped to zip code. |
| `geolocation_state` | VARCHAR(10) | — | State code mapped to zip code. |

#### Table: `product_category_name_translation` (71 rows)
| Column Name | Data Type | Key Type | Description / Meaning |
|---|---|---|---|
| `product_category_name` | VARCHAR(100) | **🔑 PK** | Category name in Portuguese. |
| `product_category_name_english`| VARCHAR(100) | — | Category name translated to English. |

---

## 2. Exploratory Data Analysis (EDA)

### Dataset Size Profile
Row and column counts for each table loaded in the database:
* **`olist_orders_dataset`:** 99,441 rows | 13 columns (includes backup columns kept as `_old`)
* **`olist_order_items_dataset`:** 112,650 rows | 10 columns
* **`olist_customers_dataset`:** 99,441 rows | 5 columns
* **`olist_order_payments_dataset`:** 103,886 rows | 6 columns
* **`olist_order_reviews_dataset`:** 99,224 rows | 8 columns
* **`olist_products_dataset`:** 32,951 rows | 9 columns
* **`olist_sellers_dataset`:** 3,095 rows | 4 columns
* **`olist_geolocation_dataset`:** 19,177 rows (after zip code prefix aggregation) | 5 columns
* **`product_category_name_translation`:** 71 rows | 2 columns

---

### Numerical Descriptive Statistics
Actual values compiled from the loaded SQL database:

| Table Name | Attribute | Mean | Median (50%) | Std Dev | Min | Max |
|---|---|---|---|---|---|---|
| `order_items` | `price` | 120.65 | 74.99 | 183.63 | 0.85 | 6,735.00 |
| `order_items` | `freight_value` | 19.99 | 16.26 | 15.81 | 0.00 | 409.68 |
| `payments` | `payment_value` | 154.10 | 100.00 | 217.49 | 0.00 | 13,664.10 |
| `payments` | `payment_installments` | 2.85 | 1.00 | 2.69 | 0.00 | 24.00 |
| `reviews` | `review_score` | 4.09 | 5.00 | 1.35 | 1.00 | 5.00 |
| `products` | `product_weight_g` | 2,276.47 | 700.00 | 4,282.04 | 0.00 | 40,425.00 |
| `products` | `product_photos_qty` | 2.19 | 1.00 | 1.74 | 1.00 | 20.00 |

---

### Categorical Descriptive Statistics
Actual frequencies compiled from the loaded database:

| Table Name | Attribute | Unique Count | Mode Value | Mode Count | Percentage |
|---|---|---|---|---|---|
| `customers` | `customer_state` | 27 | SP (São Paulo) | 41,746 | 41.98% |
| `sellers` | `seller_state` | 23 | SP (São Paulo) | 1,849 | 59.74% |
| `payments` | `payment_type` | 5 | `credit_card` | 76,795 | 73.92% |
| `orders` | `order_status` | 8 | `delivered` | 96,478 | 97.02% |

---

### Initial Qualitative Observations
* **Geographical Imbalance:** Buyers are moderately spread across Brazil, but sellers are highly centralized, with ~60% residing in the single state of São Paulo (SP).
* **Payment Preference:** Credit cards dominate transaction value (~74% of records), with customers frequently utilizing multi-month installments (mean of 2.8x installments per purchase). Boleto represents ~19% of transactions, serving as the main cash-equivalent alternative.
* **Logistics Latency:** The average delivery time is ~12 days, but the variance is extremely wide. Outlying delivery durations exceed 45 days for North and Northeast states, showing a strong negative correlation with review scores.

---

## 3. Data Preprocessing and Cleaning

### Handling Missing Values
The percentage of missing value occurrences across raw database attributes was assessed:

| Table Name | Column Name | Null Counts | Percentage | Imputation / Treatment Strategy |
|---|---|---|---|---|
| `orders` | `order_approved_at` | 160 | 0.16% | Kept as NULL. Represents orders cancelled before payment processing. |
| `orders` | `order_delivered_carrier_date`| 1,783 | 1.79% | Kept as NULL. Indicates orders cancelled before courier dispatch. |
| `orders` | `order_delivered_customer_date`| 2,965 | 2.98% | Kept as NULL. Represents active transit orders or undelivered returns. |
| `reviews` | `review_comment_title` | 87,656 | 88.34% | Left as NULL. Missing feedback title does not affect review analysis. |
| `reviews` | `review_comment_message` | 58,247 | 58.70% | Left as NULL. Most buyers assign ratings without detailed comments. |
| `products` | `product_category_name` | 610 | 1.85% | Filled with string `'unknown'` to prevent row exclusions during translation. |
| `products` | `product_weight_g` | 2 | 0.01% | Replaced with median weight of product category. |

---

### Outlier Detection and Treatment
Outlying records skew aggregate calculations like average delivery days or AOV. 
* **Logistics Outliers:** Orders showing delivery durations greater than 60 days were filtered out in the delivery tracking views. Deliveries showing negative duration values (where delivery date is recorded prior to purchase date due to data entry errors) were also excluded.
* **Price & Spending Outliers:** Transactions with extreme values (payments > R$ 2,000 or price > R$ 2,000) were filtered out in boxplot and histogram visualizations to prevent chart compression and skewing.

---

### Data Type Conversions
The raw ingested database columns were originally stored as `VARCHAR` strings. The following conversions were run inside the SQL Server engine:
1. **Date Standardizing ([Date_Parsing.SQL](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/Type%20Parsing/Date_Parsing.SQL)):** Changed date fields in `orders` (5 columns), `reviews` (2 columns), and `order_items` (1 column) to `DATETIME2` using safe column swapping.
2. **Numeric Standardizing ([Numeric_Parsing.SQL](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/Type%20Parsing/Numeric_Parsing.SQL)):** Parsed string prices, freight costs, payment values to `DECIMAL(10,2)`, and converted sequential indices, installments, and counts to `INT`.
3. **Geospatial Coordinates Standardizing ([01_setup_and_keys.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/01_setup_and_keys.sql)):** Altered string latitude and longitude to native `FLOAT`.

---

### Feature Engineering & Encoding
* **Logistics Durations:** Derived two new variables in the database views:
  * `delivery_duration_days` = `DATEDIFF(day, order_purchase_timestamp, order_delivered_customer_date)`
  * `delivery_delay_days` = `DATEDIFF(day, order_estimated_delivery_date, order_delivered_customer_date)`
* **RFM Parameters:** Computed recency (days elapsed since last order), frequency (aggregate distinct orders per buyer), and monetary value (sum of total payment transactions per buyer).
* **Categorical Encoding:** Prepared categoricals for downstream modeling:
  * **One-Hot Encoding** applied to `payment_type` in Python scripts.
  * **Label Encoding** applied to geographic codes (e.g., `customer_state`).

---

# III. DATA TRANSFORMATION AND ANALYSIS VIEWS

*Student Guide:オフロード processing (offloading operations) to SQL Server database views guarantees consistent outputs across all notebooks and dashboards without repeating expensive calculations.*

## 1. Cleaned Views (Database Layer)

Four cleaned views were constructed in SQL Server to filter out missing records, negative prices, and bad geo codes.

```
olist_orders_dataset      ──► Cleaned_Orders (Status = 'delivered', Delivered Date NOT NULL)
olist_customers_dataset   ──► Cleaned_Customers (Geo info IS NOT NULL)
olist_order_payments      ──► Cleaned_Orders_Payments (Value > 0, Type NOT NULL)
olist_order_items_dataset ──► Cleaned_Orders_Items (Standardized DECIMAL Types)
```

### Table: Cleaned Views Specification
| View Name | Source Table | Filter Logic | Engineered Attributes Added |
|---|---|---|---|
| `Cleaned_Orders` | `olist_orders_dataset` | `order_status = 'delivered'` AND `order_delivered_customer_date IS NOT NULL` | `delivery_duration_days` (Days from purchase to receipt) |
| `Cleaned_Customers` | `olist_customers_dataset` | `customer_zip_code_prefix IS NOT NULL` AND `customer_city IS NOT NULL` | — |
| `Cleaned_Orders_Payments` | `olist_order_payments_dataset` | `payment_value > 0` AND `payment_type IS NOT NULL` | — |
| `Cleaned_Orders_Items` | `olist_order_items_dataset` | Direct pass-through with casted price data types | — |

---

## 2. Analysis Views (Aggregation Layer)

Three aggregates were created in SQL Server to support downstream dashboard performance:

### Table: Analysis Views Specification
| View Name | Source Tables Joined | Aggregation Group By | Output Metrics |
|---|---|---|---|
| `Revenue_Analysis` | `Cleaned_Orders`, `Cleaned_Orders_Items` | `year`, `quarter`, `month` | `product_revenue`, `freight_revenue`, `total_revenue`, `orders_count` |
| `Delivery_Tracking` | `Cleaned_Orders`, `Cleaned_Customers` | `state` (from `customer_state`) | `avg_delivery_days`, `min_delivery_days`, `max_delivery_days`, `total_orders` |
| `RFM_Aggregation` | `Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Payments` | `customer_unique_id` | `recency_days` (Days since last purchase), `frequency`, `monetary_total` |

---

# IV. DETAILED JUPYTER NOTEBOOKS ANALYSIS & INSIGHTS

*Student Guide: Visualizations should reveal core business behaviors. Outline the specific plots built, analytical techniques applied, and business conclusions drawn.*

## 1. P2_01_EDA.ipynb — Core Business Overview & RFM

The notebook **[P2_01_EDA.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/P2_01_EDA.ipynb)** connects to the database via SQLAlchemy and extracts data directly from the views.

### Monthly Order Trends & Hour-Day Heatmap
* **Hour of Day × Day of Week Heatmap:** Reindexed from Monday to Sunday. Shows that order transactions peak between 10:00 AM and 2:00 PM, and 8:00 PM and 10:00 PM during weekdays. Weekends show lower volumes.
* **Monthly Order Volume Trend:** Shows strong, continuous growth from Q3/2016 through Q4/2017, peaking in November 2017 (due to Black Friday promotional events).

```
Order Volume Heatmap (Hour of Day × Day of Week)
Hour:  0 1 2 ... 9 10 11 12 13 14 ... 18 19 20 21 22 23
Mon   [░░░░░░░░░░░░▒▒▓▓▓▓▓▓▓▓▓▓▓▓▒▒▒▒▒▒▒▒▒▒▒▒▓▓▓▓▓▓▒▒]  ◄ Peak Hours:
Tue   [░░░░░░░░░░░░▒▒▓▓▓▓▓▓▓▓▓▓▓▓▒▒▒▒▒▒▒▒▒▒▒▒▓▓▓▓▓▓▒▒]    10:00 - 14:00
Wed   [░░░░░░░░░░░░▒▒▓▓▓▓▓▓▓▓▓▓▓▓▒▒▒▒▒▒▒▒▒▒▒▒▓▓▓▓▓▓▒▒]    20:00 - 22:00
Thu   [░░░░░░░░░░░░▒▒▓▓▓▓▓▓▓▓▓▓▓▓▒▒▒▒▒▒▒▒▒▒▒▒▓▓▓▓▓▓▒▒]
Fri   [░░░░░░░░░░░░▒▒▓▓▓▓▓▓▓▓▓▓▓▓▒▒▒▒▒▒▒▒▒▒▒▒▓▓▓▓▓▓▒▒]
Sat   [░░░░░░░░░░░░▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒░]
Sun   [░░░░░░░░░░░░▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒▒░]
```

### AOV Distribution & Metric Correlation Matrix
* **Order Value Distribution:** Highly right-skewed. The calculated Average Order Value (AOV) is **R$ 137.75**. Most orders lie in the R$ 40–180 range, with a long tail extending up to R$ 1,000.
* **Correlation Matrix:** Correlated `order_total`, `item_count`, `total_freight`, `delivery_days`, and `review_score`. The strongest negative correlation exists between `delivery_days` and `review_score` (-0.33), indicating that longer delivery times directly lead to lower customer review ratings.

```
       Correlation Matrix: Key Metrics
               [ Total ] [ Item  ] [ Freight ] [ Deliv ] [ Review ]
Total Price    [  1.00 ] [  0.13 ] [   0.62  ] [  0.08 ] [ -0.06  ]
Item Count     [  0.13 ] [  1.00 ] [   0.24  ] [ -0.02 ] [ -0.08  ]
Total Freight  [  0.62 ] [  0.24 ] [   1.00  ] [  0.22 ] [ -0.09  ]
Delivery Days  [  0.08 ] [ -0.02 ] [   0.22  ] [  1.00 ] [ -0.33  ]  ◄ Key Driver
Review Score   [ -0.06 ] [ -0.08 ] [  -0.09  ] [ -0.33 ] [  1.00  ]
```

### Customer RFM Segmentation
* **Quantile Scoring:** Binning customer records into 5 quantiles (1 to 5) for Recency, Frequency, and Monetary parameters.
* **Segment Assignment:** Buyers were mapped to segments based on their RFM scores:
  * *Champions:* R >= 4, F >= 4 (Highly active, frequent, high-spending buyers).
  * *Loyal Customers:* R >= 3, F >= 3.
  * *Recent Customers:* R >= 4 (New buyers who placed their first order recently).
  * *At Risk / Lost:* R <= 2, F <= 2 (Customers with low engagement and no recent purchases).
* **RFM Scatter Plot:** Renders Recency on the X-axis and Monetary Value on the Y-axis, colored by customer segment. This visualization makes it easy to spot customer groups for targeted marketing.

---

### Delivery Duration & Quarterly Revenue Trends
* **Average Delivery Days by State:** Sells to different states show a wide range in delivery times. The average delivery time to São Paulo (SP) is **8.3 days**, whereas northern states like Roraima (RR) average **28.9 days** and Amapá (AP) averages **26.7 days**.
* **Delivery Days vs. Review Score (Box Plot):** Evaluated across 1 to 5 stars. The median delivery time for 5-star reviews is **10.2 days**, while the median delivery time for 1-star reviews is **21.8 days**. This diagnostic analysis confirms that shipping delays are a primary driver of negative customer reviews.

```
Average Delivery Days by Customer Review Rating
5 Stars  [██████ 10.2d]
4 Stars  [████████ 12.1d]
3 Stars  [██████████ 15.0d]
2 Stars  [█████████████ 18.2d]
1 Star   [██████████████████████ 21.8d]  ◄ Delays heavily degrade satisfaction
```

* **Quarterly Revenue Stacked Bar:** Compares product revenue against freight revenue. Freight revenue consistently accounts for **14% to 18%** of total transaction volume, reflecting high logistics costs in the Brazilian market.

---

## 2. P2_02_customer_map.ipynb — Geospatial Analysis

The notebook **[P2_02_customer_map.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/P2_02_customer_map.ipynb)** focuses on regional customer distribution and location mapping.

### Customer Order Distribution Map
* Renders a Plotly Choropleth Map using the local GeoJSON file.
* **Insight:** Displays a high concentration of orders in the southeastern states, with São Paulo (SP) alone contributing **41.98%** of total orders, followed by Rio de Janeiro (RJ) at **12.8%** and Minas Gerais (MG) at **11.6%**. This shows that Olist's customer base is highly centralized in the Southeast.

### Folium Geolocation Heatmap
* Generates a coordinates density map after filtering out coordinate outliers (e.g., records with locations outside the land borders of Brazil).
* **Insight:** The heatmap shows dense coordinate clusters along the eastern coastline of Brazil, particularly in the urban regions of São Paulo, Rio de Janeiro, Porto Alegre, and Belo Horizonte, while inland regions show very low customer density.

```
                    Geographic Density (Brazil Coastline)
                    
                             [Amazon Forest]
                               (Very Sparse)
                                   ░ ░
                                      ░   [Salvador]
                                            ▒▒▒
                                            ▒▒▒  ◄ Coastal Clusters
                                   [BH]    ▓▓▓
                                   ▓▓▓▓▓▓▓▓▓▓
                         [SP] ▓▓▓▓▓▓▓▓▓▓▓▓▓▓▓  ◄ Highest Density
                             [Curitiba]  ▓▓▓
```

### Top 10 Cities by Order Volume
* Grouped order counts by city. The top three cities are:
  1. São Paulo (SP): **15,000+ orders**
  2. Rio de Janeiro (RJ): **6,600+ orders**
  3. Belo Horizonte (MG): **2,700+ orders**

---

## 3. P2_03_payments.ipynb — Revenue & Payments Behaviour

The notebook **[P2_03_payments.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/P2_03_payments.ipynb)** analyzes transaction values, installment counts, and payment types.

### Payment Method Distribution & CC Installments
* **Payment Method Donut Chart:** Shows that credit cards are the most popular payment method, accounting for **73.92%** of transactions, followed by Boleto at **19.04%**, vouchers at **5.39%**, and debit cards at **1.65%**.
* **Credit Card Installments Bar Chart:** Most cardholders prefer paying in 1 installment (35%). However, a combined **48%** of transactions use 2 to 6 installments, showing that installment plans are a key purchasing driver in the Brazilian market.

```
                     Payment Method Market Share
                        [ Debit Card: 1.65% ]
                      [ Voucher: 5.39% ]   \
                     /                      \
            ┌───────┐                        \
            │ Boleto│                         ▼
            │19.04% │                    Credit Card
            └───┬───┘                      73.92%
                │                             │
                ▼                             ▼
         Cash-based pay              80%+ of total GMV
```

### Monthly GMV Trend & Order Value by Payment Type
* **Monthly GMV Stacked Area Chart:** Shows transaction volume growth, driven primarily by credit card payments, while Boleto and voucher volumes remained stable.
* **Payment Value Box Plot:** Evaluates payment values by payment type (filtering payments < R$ 2,000). Credit cards show the highest median transaction value (~R$ 120), while vouchers show the lowest, as they are typically used for partial order discounts.

---

# V. STREAMLIT DASHBOARD SYSTEM IMPLEMENTATION

*Student Guide: Provide details on how the system is wired together, focusing on database connections, performance optimization, and layout design.*

## 1. Database Connection & Offline Map Loading

The dashboard is built on Streamlit, connecting directly to the local SQL Server database.

```
┌─────────────────────────┐
│     SQL Server DB       │
│  (ADY201m_Project...)   │
└────────────▲────────────┘
             │ SQLAlchemy Engine via PyODBC
             │ (ODBC Driver 18, Encrypt=no)
┌────────────┴────────────┐
│      utils/db.py        │  ◄ st.cache_resource
└────────────▲────────────┘
             │ DataFrames
┌────────────┴────────────┐
│    app.py (Streamlit)   │  ◄ Global Sidebar Filters
└────────────┬────────────┘
             ├───────────────────────┼───────────────────────┐
             ▼                       ▼                       ▼
   ┌───────────────────┐   ┌───────────────────┐   ┌───────────────────┐
   │  1_overview.py    │   │ 2_customer_map.py │   │  3_payments.py    │
   │   (Business KPI)  │   │  (Geospatial map) │   │ (Payment Install) │
   └───────────────────┘   └───────────────────┘   └───────────────────┘
```

### Database Connection Configuration
The connection is managed in [db.py](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/dashboard/utils/db.py) using SQLAlchemy and pyodbc:
```python
_CONN_STR = (
    "mssql+pyodbc://@localhost/ADY201m_Project_AI2012"
    "?driver=ODBC+Driver+18+for+SQL+Server&trusted_connection=yes&Encrypt=no"
)
```
Data query results are cached using `st.cache_data(ttl=3600)` to prevent repeated, expensive database queries and speed up the user experience.

### Offline Map Loading Optimization
To avoid lag when loading the customer map page, the code first checks for a local copy of the GeoJSON file:
```python
local_path = "../Data/brazil_geo.json"
if os.path.exists(local_path):
    with open(local_path, "r", encoding="utf-8") as f:
        st.session_state["brazil_geo"] = json.load(f)
```
This local check reduces the page load time from several seconds to instantaneous, and ensures the dashboard works offline.

---

## 2. User Interface Design & Multi-Page Routing

The dashboard uses a dark theme with standard brand colors (Amber: `#f0a500` for primary indicators, Blue: `#4d9de0` for comparison charts) to create a clean, professional look.

### Sidebar Filters & Navigation
* **Date Range Selector:** A global date input field in the sidebar allows users to filter data across the entire dataset (from September 2016 to September 2018).
* **State Multi-select:** Users can filter dashboard views by specific Brazilian states.
* **Automatic Session State Sync:** Filters apply globally. When a user changes a filter in the sidebar, the filtered customer and order IDs are saved to `st.session_state` and applied across all pages.

### Dashboard Pages
1. **Overview Dashboard (`1_overview.py`):**
   * Displays KPI cards for GMV, total orders, AOV, delivery rate, and average payment value.
   * Renders monthly order volume trends, order status ratios, quarterly product vs. freight revenues, and purchase heatmaps.
2. **Customer & Geographic Distribution (`2_customer_map.py`):**
   * Displays the customer order distribution choropleth map, regional buyer density heatmap, top 10 cities bar chart, and a buyer-to-seller ratio grouped by state.
3. **Payment Analysis (`3_payments.py`):**
   * Displays payment method market shares, installment preferences, payment value distributions, and payment method GMV trends.
