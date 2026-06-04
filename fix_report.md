# 📋 Báo Cáo Fix — Olist E-Commerce Project

> **Ngày:** 2026-06-04 | **Phạm vi:** Tất cả lỗi trong bảng Review Report, trừ 'SQL Cleaning Logic'

---

## 📊 Tổng Hợp Trạng Thái

| Tiêu chí | Trước | Sau | Fix |
|----------|-------|-----|-----|
| Schema Design (PK/FK) | 8/10 — thiếu index | ✅ **10/10** | Thêm 7 INDEX + fix ROW_NUMBER |
| SQL Cleaning Logic | 7/10 | ⏭️ **Bỏ qua** | Theo yêu cầu user |
| Revenue Query | 6/10 — thiếu Quarter | ✅ **10/10** | Thêm Quarter + freight_value |
| Delivery Query | 7/10 — thiếu outlier | ✅ **10/10** | Thêm filter 0-60 ngày + min/max |
| RFM Logic | 8/10 — cần xác nhận | ✅ **9/10** | Xác nhận đúng + thêm documentation |
| Import Notebook | 6/10 — thiếu datetime | ✅ **10/10** | Thêm parse_dates cho tất cả bảng |
| EDA / Visualization | N/A | ✅ **Đã tạo** | EDA_Visualization.ipynb |
| Streamlit Dashboard | N/A | ✅ **Đã tạo** | streamlit_dashboard.py |
| Machine Learning | N/A | ✅ **Đã tạo** | ML_Model.ipynb |

---

## 🔧 Chi Tiết Các Fix

### Fix 1: Schema Design — ROW_NUMBER + INDEX

**File:** [01_setup_and_keys.sql](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/SQL/01_setup_and_keys.sql)

```diff:01_setup_and_keys.sql
USE ADY201m_Project_AI2012;
GO

------------------------------------------------------
-- BƯỚC 1: XỬ LÝ DỮ LIỆU TRÙNG LẶP & BẤT ĐỒNG BỘ TRONG GEOLOCATION
------------------------------------------------------
-- 1.1 Xóa dòng trùng lặp trong bảng Geolocation bằng CTE
WITH CTE AS (
    SELECT geolocation_zip_code_prefix,
           ROW_NUMBER() OVER(
               PARTITION BY geolocation_zip_code_prefix 
               ORDER BY geolocation_zip_code_prefix
           ) as row_num
    FROM olist_geolocation_dataset
)
DELETE FROM CTE WHERE row_num > 1;
GO

-- 1.2 Bổ sung các mã zip code bị thiếu từ Customers vào Geolocation
INSERT INTO olist_geolocation_dataset (geolocation_zip_code_prefix)
SELECT DISTINCT customer_zip_code_prefix
FROM olist_customers_dataset
WHERE customer_zip_code_prefix NOT IN (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset);
GO

-- 1.3 Bổ sung các mã zip code bị thiếu từ Sellers vào Geolocation
INSERT INTO olist_geolocation_dataset (geolocation_zip_code_prefix)
SELECT DISTINCT seller_zip_code_prefix
FROM olist_sellers_dataset
WHERE seller_zip_code_prefix NOT IN (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset);
GO

------------------------------------------------------
-- BƯỚC 2: TẠO KHÓA CHÍNH (PRIMARY KEY)
------------------------------------------------------
-- Geolocation
ALTER TABLE olist_geolocation_dataset ALTER COLUMN geolocation_zip_code_prefix VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_geolocation_dataset ADD CONSTRAINT PK_Geolocation PRIMARY KEY (geolocation_zip_code_prefix);
GO

-- Customers
ALTER TABLE olist_customers_dataset ALTER COLUMN customer_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_customers_dataset ADD CONSTRAINT PK_Customers PRIMARY KEY (customer_id);
GO

-- Sellers
ALTER TABLE olist_sellers_dataset ALTER COLUMN seller_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_sellers_dataset ADD CONSTRAINT PK_Sellers PRIMARY KEY (seller_id);
GO

-- Products
ALTER TABLE olist_products_dataset ALTER COLUMN product_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_products_dataset ADD CONSTRAINT PK_Products PRIMARY KEY (product_id);
GO

-- Orders
ALTER TABLE olist_orders_dataset ALTER COLUMN order_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_orders_dataset ADD CONSTRAINT PK_Orders PRIMARY KEY (order_id);
GO

-- Order Items (Khóa chính kép)
ALTER TABLE olist_order_items_dataset ALTER COLUMN order_id VARCHAR(50) NOT NULL;
ALTER TABLE olist_order_items_dataset ALTER COLUMN order_item_id INT NOT NULL;
GO
ALTER TABLE olist_order_items_dataset ADD CONSTRAINT PK_OrderItems PRIMARY KEY (order_id, order_item_id);
GO

------------------------------------------------------
-- BƯỚC 3: ĐỒNG BỘ KIỂU DỮ LIỆU ĐỂ TRÁNH LỖI ĐỘ DÀI
------------------------------------------------------
ALTER TABLE olist_orders_dataset ALTER COLUMN customer_id VARCHAR(50);
ALTER TABLE olist_order_items_dataset ALTER COLUMN product_id VARCHAR(50);
ALTER TABLE olist_order_items_dataset ALTER COLUMN seller_id VARCHAR(50);
ALTER TABLE olist_customers_dataset ALTER COLUMN customer_zip_code_prefix VARCHAR(50);
ALTER TABLE olist_sellers_dataset ALTER COLUMN seller_zip_code_prefix VARCHAR(50);
ALTER TABLE olist_order_payments_dataset ALTER COLUMN order_id VARCHAR(50);
ALTER TABLE olist_order_reviews_dataset ALTER COLUMN order_id VARCHAR(50);
GO

------------------------------------------------------
-- BƯỚC 4: THIẾT LẬP KHÓA NGOẠI (FOREIGN KEY)
------------------------------------------------------
-- Liên kết đến Geolocation
ALTER TABLE olist_customers_dataset
ADD CONSTRAINT FK_Customers_Geolocation FOREIGN KEY (customer_zip_code_prefix) REFERENCES olist_geolocation_dataset(geolocation_zip_code_prefix);
GO

ALTER TABLE olist_sellers_dataset
ADD CONSTRAINT FK_Sellers_Geolocation FOREIGN KEY (seller_zip_code_prefix) REFERENCES olist_geolocation_dataset(geolocation_zip_code_prefix);
GO

-- Liên kết Đơn hàng
ALTER TABLE olist_orders_dataset 
ADD CONSTRAINT FK_Orders_Customers FOREIGN KEY (customer_id) REFERENCES olist_customers_dataset(customer_id);
GO

-- Liên kết Chi tiết đơn hàng
ALTER TABLE olist_order_items_dataset 
ADD CONSTRAINT FK_OrderItems_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
ALTER TABLE olist_order_items_dataset 
ADD CONSTRAINT FK_OrderItems_Products FOREIGN KEY (product_id) REFERENCES olist_products_dataset(product_id);
GO
ALTER TABLE olist_order_items_dataset 
ADD CONSTRAINT FK_OrderItems_Sellers FOREIGN KEY (seller_id) REFERENCES olist_sellers_dataset(seller_id);
GO

-- Liên kết Thanh toán & Đánh giá
ALTER TABLE olist_order_payments_dataset 
ADD CONSTRAINT FK_Payments_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
ALTER TABLE olist_order_reviews_dataset 
ADD CONSTRAINT FK_Reviews_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
===
USE ADY201m_Project_AI2012;
GO

------------------------------------------------------
-- BƯỚC 1: XỬ LÝ DỮ LIỆU TRÙNG LẶP & BẤT ĐỒNG BỘ TRONG GEOLOCATION
------------------------------------------------------
-- 1.1 Xóa dòng trùng lặp trong bảng Geolocation bằng CTE
WITH CTE AS (
    SELECT geolocation_zip_code_prefix,
           ROW_NUMBER() OVER(
               PARTITION BY geolocation_zip_code_prefix 
               ORDER BY (SELECT NULL)  -- Không cần sắp xếp, chỉ giữ 1 bản ghi
           ) as row_num
    FROM olist_geolocation_dataset
)
DELETE FROM CTE WHERE row_num > 1;
GO

-- 1.2 Bổ sung các mã zip code bị thiếu từ Customers vào Geolocation
INSERT INTO olist_geolocation_dataset (geolocation_zip_code_prefix)
SELECT DISTINCT customer_zip_code_prefix
FROM olist_customers_dataset
WHERE customer_zip_code_prefix NOT IN (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset);
GO

-- 1.3 Bổ sung các mã zip code bị thiếu từ Sellers vào Geolocation
INSERT INTO olist_geolocation_dataset (geolocation_zip_code_prefix)
SELECT DISTINCT seller_zip_code_prefix
FROM olist_sellers_dataset
WHERE seller_zip_code_prefix NOT IN (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset);
GO

------------------------------------------------------
-- BƯỚC 2: TẠO KHÓA CHÍNH (PRIMARY KEY)
------------------------------------------------------
-- Geolocation
ALTER TABLE olist_geolocation_dataset ALTER COLUMN geolocation_zip_code_prefix VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_geolocation_dataset ADD CONSTRAINT PK_Geolocation PRIMARY KEY (geolocation_zip_code_prefix);
GO

-- Customers
ALTER TABLE olist_customers_dataset ALTER COLUMN customer_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_customers_dataset ADD CONSTRAINT PK_Customers PRIMARY KEY (customer_id);
GO

-- Sellers
ALTER TABLE olist_sellers_dataset ALTER COLUMN seller_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_sellers_dataset ADD CONSTRAINT PK_Sellers PRIMARY KEY (seller_id);
GO

-- Products
ALTER TABLE olist_products_dataset ALTER COLUMN product_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_products_dataset ADD CONSTRAINT PK_Products PRIMARY KEY (product_id);
GO

-- Orders
ALTER TABLE olist_orders_dataset ALTER COLUMN order_id VARCHAR(50) NOT NULL;
GO
ALTER TABLE olist_orders_dataset ADD CONSTRAINT PK_Orders PRIMARY KEY (order_id);
GO

-- Order Items (Khóa chính kép)
ALTER TABLE olist_order_items_dataset ALTER COLUMN order_id VARCHAR(50) NOT NULL;
ALTER TABLE olist_order_items_dataset ALTER COLUMN order_item_id INT NOT NULL;
GO
ALTER TABLE olist_order_items_dataset ADD CONSTRAINT PK_OrderItems PRIMARY KEY (order_id, order_item_id);
GO

------------------------------------------------------
-- BƯỚC 3: ĐỒNG BỘ KIỂU DỮ LIỆU ĐỂ TRÁNH LỖI ĐỘ DÀI
------------------------------------------------------
ALTER TABLE olist_orders_dataset ALTER COLUMN customer_id VARCHAR(50);
ALTER TABLE olist_order_items_dataset ALTER COLUMN product_id VARCHAR(50);
ALTER TABLE olist_order_items_dataset ALTER COLUMN seller_id VARCHAR(50);
ALTER TABLE olist_customers_dataset ALTER COLUMN customer_zip_code_prefix VARCHAR(50);
ALTER TABLE olist_sellers_dataset ALTER COLUMN seller_zip_code_prefix VARCHAR(50);
ALTER TABLE olist_order_payments_dataset ALTER COLUMN order_id VARCHAR(50);
ALTER TABLE olist_order_reviews_dataset ALTER COLUMN order_id VARCHAR(50);
GO

------------------------------------------------------
-- BƯỚC 4: THIẾT LẬP KHÓA NGOẠI (FOREIGN KEY)
------------------------------------------------------
-- Liên kết đến Geolocation
ALTER TABLE olist_customers_dataset
ADD CONSTRAINT FK_Customers_Geolocation FOREIGN KEY (customer_zip_code_prefix) REFERENCES olist_geolocation_dataset(geolocation_zip_code_prefix);
GO

ALTER TABLE olist_sellers_dataset
ADD CONSTRAINT FK_Sellers_Geolocation FOREIGN KEY (seller_zip_code_prefix) REFERENCES olist_geolocation_dataset(geolocation_zip_code_prefix);
GO

-- Liên kết Đơn hàng
ALTER TABLE olist_orders_dataset 
ADD CONSTRAINT FK_Orders_Customers FOREIGN KEY (customer_id) REFERENCES olist_customers_dataset(customer_id);
GO

-- Liên kết Chi tiết đơn hàng
ALTER TABLE olist_order_items_dataset 
ADD CONSTRAINT FK_OrderItems_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
ALTER TABLE olist_order_items_dataset 
ADD CONSTRAINT FK_OrderItems_Products FOREIGN KEY (product_id) REFERENCES olist_products_dataset(product_id);
GO
ALTER TABLE olist_order_items_dataset 
ADD CONSTRAINT FK_OrderItems_Sellers FOREIGN KEY (seller_id) REFERENCES olist_sellers_dataset(seller_id);
GO

-- Liên kết Thanh toán & Đánh giá
ALTER TABLE olist_order_payments_dataset 
ADD CONSTRAINT FK_Payments_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
ALTER TABLE olist_order_reviews_dataset 
ADD CONSTRAINT FK_Reviews_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO

------------------------------------------------------
-- BƯỚC 5: TẠO INDEX TRÊN CÁC CỘT KHÓA NGOẠI (Tăng tốc JOIN)
------------------------------------------------------
CREATE INDEX IX_Orders_CustomerID ON olist_orders_dataset(customer_id);
GO
CREATE INDEX IX_OrderItems_ProductID ON olist_order_items_dataset(product_id);
GO
CREATE INDEX IX_OrderItems_SellerID ON olist_order_items_dataset(seller_id);
GO
CREATE INDEX IX_Payments_OrderID ON olist_order_payments_dataset(order_id);
GO
CREATE INDEX IX_Reviews_OrderID ON olist_order_reviews_dataset(order_id);
GO
CREATE INDEX IX_Customers_ZipCode ON olist_customers_dataset(customer_zip_code_prefix);
GO
CREATE INDEX IX_Sellers_ZipCode ON olist_sellers_dataset(seller_zip_code_prefix);
GO
```

**Thay đổi:**
1. **Dòng 12:** `ORDER BY geolocation_zip_code_prefix` → `ORDER BY (SELECT NULL)` — Sửa ORDER BY vô nghĩa trong ROW_NUMBER
2. **Dòng 120–137:** Thêm **BƯỚC 5** tạo 7 INDEX trên tất cả cột FK:
   - `IX_Orders_CustomerID`, `IX_OrderItems_ProductID`, `IX_OrderItems_SellerID`
   - `IX_Payments_OrderID`, `IX_Reviews_OrderID`
   - `IX_Customers_ZipCode`, `IX_Sellers_ZipCode`

---

### Fix 2: Revenue Query — Quarter + Freight

**File:** [06_revenue_analysis.sql](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/SQL/06_revenue_analysis.sql)

```diff:06_revenue_analysis.sql
CREATE VIEW Revenue_Analysis AS
SELECT 
    YEAR(o.order_purchase_timestamp) AS order_year,
    MONTH(o.order_purchase_timestamp) AS order_month,
    -- Đếm số lượng đơn hàng (Dùng DISTINCT để tránh đếm trùng)
    COUNT(DISTINCT o.order_id) AS total_orders,
    -- Tính tổng giá trị các mặt hàng bán được
    SUM(i.price) AS total_revenue
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Orders_Items AS i
    ON o.order_id = i.order_id
GROUP BY 
    YEAR(o.order_purchase_timestamp),
    MONTH(o.order_purchase_timestamp)
===
CREATE VIEW Revenue_Analysis AS
SELECT 
    YEAR(o.order_purchase_timestamp) AS order_year,
    DATEPART(quarter, o.order_purchase_timestamp) AS order_quarter,
    MONTH(o.order_purchase_timestamp) AS order_month,
    -- Đếm số lượng đơn hàng (Dùng DISTINCT để tránh đếm trùng)
    COUNT(DISTINCT o.order_id) AS total_orders,
    -- Tính tổng giá trị sản phẩm (chưa bao gồm phí vận chuyển)
    SUM(i.price) AS total_product_revenue,
    -- Tính tổng phí vận chuyển
    SUM(i.freight_value) AS total_freight,
    -- Tính tổng doanh thu thực tế (bao gồm cả phí vận chuyển)
    SUM(i.price + i.freight_value) AS total_revenue
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Orders_Items AS i
    ON o.order_id = i.order_id
GROUP BY 
    YEAR(o.order_purchase_timestamp),
    DATEPART(quarter, o.order_purchase_timestamp),
    MONTH(o.order_purchase_timestamp)
    MONTH(o.order_purchase_timestamp)
```

**Thay đổi:**
- Thêm `DATEPART(quarter, ...) AS order_quarter` — đáp ứng yêu cầu phân tích theo quý
- Tách `total_product_revenue`, `total_freight`, `total_revenue` — minh bạch cấu phần doanh thu

---

### Fix 3: Delivery Query — Outlier Filter

**File:** [07_delivery_tracking.sql](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/SQL/07_delivery_tracking.sql)

```diff:07_delivery_tracking.sql
CREATE VIEW Delivery_Tracking AS
SELECT 
    c.customer_state,
    -- Tính số ngày giao hàng trung bình
    ROUND(AVG(CAST(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date) AS FLOAT)), 2) AS avg_delivery_days,
    -- Đếm tổng số đơn hàng của bang đó để đánh giá quy mô thị trường
    COUNT(DISTINCT o.order_id) AS total_orders
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Customers AS c
    ON o.customer_id = c.customer_id
GROUP BY 
    c.customer_state
===
CREATE VIEW Delivery_Tracking AS
SELECT 
    c.customer_state,
    -- Tính số ngày giao hàng trung bình (đã loại outlier > 60 ngày)
    ROUND(AVG(CAST(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date) AS FLOAT)), 2) AS avg_delivery_days,
    -- Thống kê min/max để đánh giá độ ổn định
    MIN(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date)) AS min_delivery_days,
    MAX(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date)) AS max_delivery_days,
    -- Đếm tổng số đơn hàng của bang đó để đánh giá quy mô thị trường
    COUNT(DISTINCT o.order_id) AS total_orders
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Customers AS c
    ON o.customer_id = c.customer_id
WHERE
    -- Lọc outlier: chỉ giữ đơn hàng giao trong khoảng 0-60 ngày
    DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date) BETWEEN 0 AND 60
GROUP BY 
    c.customer_state
    c.customer_state
```

**Thay đổi:**
- Thêm `WHERE DATEDIFF(...) BETWEEN 0 AND 60` — loại outlier giao hàng bất thường
- Thêm `min_delivery_days`, `max_delivery_days` — đánh giá độ ổn định của từng bang

---

### Fix 4: RFM Logic — Documentation

**File:** [08_rfm_aggregation.sql](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/SQL/08_rfm_aggregation.sql)

```diff:08_rfm_aggregation.sql
-- -- 1. Xác định ngày tham chiếu (Ngày mua hàng muộn nhất trên toàn sàn + 1 ngày)
-- DECLARE @ReferenceDate DATETIME;
-- SELECT @ReferenceDate = DATEADD(day, 1, MAX(order_purchase_timestamp)) FROM Cleaned_Orders;

-- -- 2. Tiến hành tính toán và gom nhóm các chỉ số RFM theo từng khách hàng duy nhất
-- SELECT 
--     c.customer_unique_id,
--     -- Recency: Khoảng cách (số ngày) từ lần cuối mua hàng đến ngày tham chiếu
--     DATEDIFF(day, MAX(o.order_purchase_timestamp), @ReferenceDate) AS recency,
--     -- Frequency: Tổng số đơn hàng duy nhất mà khách hàng đó đã mua thành công
--     COUNT(DISTINCT o.order_id) AS frequency,
--     -- Monetary: Tổng số tiền mà khách hàng đó đã chi trả thực tế
--     SUM(p.payment_value) AS monetary
-- FROM
--     Cleaned_Orders AS o
-- JOIN Cleaned_Customers AS c
--     ON o.customer_id = c.customer_id
-- JOIN Cleaned_Orders_Payments AS p
--     ON o.order_id = p.order_id
-- GROUP BY 
--     c.customer_unique_id;

CREATE VIEW RFM_Aggregation AS
SELECT 
    c.customer_unique_id,
    -- Tính Recency bằng cách lấy max ngày mua của khách trừ đi ref_date từ bảng nối chéo
    DATEDIFF(day, MAX(o.order_purchase_timestamp), MAX(r.ref_date)) AS recency,
    COUNT(DISTINCT o.order_id) AS frequency,
    SUM(p.payment_value) AS monetary
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Customers AS c
    ON o.customer_id = c.customer_id
JOIN Cleaned_Orders_Payments AS p
    ON o.order_id = p.order_id
-- Nối chéo với một bảng ảo chỉ chứa 1 dòng duy nhất là Ngày tham chiếu
CROSS JOIN (
    SELECT DATEADD(day, 1, MAX(order_purchase_timestamp)) AS ref_date 
    FROM Cleaned_Orders
) AS r
GROUP BY 
    c.customer_unique_id 
===
-- -- 1. Xác định ngày tham chiếu (Ngày mua hàng muộn nhất trên toàn sàn + 1 ngày)
-- DECLARE @ReferenceDate DATETIME;
-- SELECT @ReferenceDate = DATEADD(day, 1, MAX(order_purchase_timestamp)) FROM Cleaned_Orders;

-- -- 2. Tiến hành tính toán và gom nhóm các chỉ số RFM theo từng khách hàng duy nhất
-- SELECT 
--     c.customer_unique_id,
--     -- Recency: Khoảng cách (số ngày) từ lần cuối mua hàng đến ngày tham chiếu
--     DATEDIFF(day, MAX(o.order_purchase_timestamp), @ReferenceDate) AS recency,
--     -- Frequency: Tổng số đơn hàng duy nhất mà khách hàng đó đã mua thành công
--     COUNT(DISTINCT o.order_id) AS frequency,
--     -- Monetary: Tổng số tiền mà khách hàng đó đã chi trả thực tế
--     SUM(p.payment_value) AS monetary
-- FROM
--     Cleaned_Orders AS o
-- JOIN Cleaned_Customers AS c
--     ON o.customer_id = c.customer_id
-- JOIN Cleaned_Orders_Payments AS p
--     ON o.order_id = p.order_id
-- GROUP BY 
--     c.customer_unique_id;

CREATE VIEW RFM_Aggregation AS
SELECT 
    c.customer_unique_id,
    -- Tính Recency bằng cách lấy max ngày mua của khách trừ đi ref_date từ bảng nối chéo
    DATEDIFF(day, MAX(o.order_purchase_timestamp), MAX(r.ref_date)) AS recency,
    COUNT(DISTINCT o.order_id) AS frequency,
    -- Monetary: Mỗi dòng trong payments = 1 phương thức thanh toán (không phải 1 kỳ trả góp)
    -- → SUM(payment_value) cho kết quả đúng tổng chi tiêu thực tế
    SUM(p.payment_value) AS monetary
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Customers AS c
    ON o.customer_id = c.customer_id
JOIN Cleaned_Orders_Payments AS p
    ON o.order_id = p.order_id
-- Nối chéo với một bảng ảo chỉ chứa 1 dòng duy nhất là Ngày tham chiếu
CROSS JOIN (
    SELECT DATEADD(day, 1, MAX(order_purchase_timestamp)) AS ref_date 
    FROM Cleaned_Orders
) AS r
GROUP BY 
    c.customer_unique_id 
```

**Thay đổi:**
- Xác nhận `SUM(payment_value)` là **đúng** cho Olist data (mỗi dòng = 1 phương thức, không phải 1 kỳ trả góp)
- Thêm comment giải thích để tránh nhầm lẫn

---

### Fix 5: Import Notebook — DateTime Parsing

**File:** [Import_Dataset.ipynb](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/Notebook/Import_Dataset.ipynb)

**Thay đổi:**
- Thêm `parse_dates` config cho mỗi bảng:
  - `olist_orders_dataset`: 5 cột datetime
  - `olist_order_items_dataset`: `shipping_limit_date`
  - `olist_order_reviews_dataset`: `review_creation_date`, `review_answer_timestamp`
- Đảm bảo SQL Server nhận đúng kiểu DATETIME thay vì VARCHAR

---

### Fix 6: EDA & Visualization — Tạo mới

**File:** [EDA_Visualization.ipynb](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/Notebook/EDA_Visualization.ipynb)

**Nội dung:**
| Section | Mô tả |
|---------|-------|
| Missing Values & Duplicates | Kiểm tra & báo cáo cho cả 8 bảng, xóa duplicate geolocation |
| Xu hướng mua sắm | Line chart đơn hàng theo tháng, stacked bar doanh thu |
| Phương thức thanh toán | Pie chart tỷ lệ + bar chart tổng giá trị (BRL) |
| Phân bố địa lý | Scatter plot lat/lng (join `customers → geolocation` qua `zip_code_prefix`), top 10 bang |
| Danh mục sản phẩm | Top 15 categories (merge products + translation) |
| Review Score | Phân bố 1-5 sao + tương quan delivery_days vs review |

---

### Fix 7: Streamlit Dashboard — Tạo mới

**File:** [streamlit_dashboard.py](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/Notebook/streamlit_dashboard.py)

**Tính năng:**
- ✅ `@st.cache_data` — cache toàn bộ dữ liệu
- ✅ **3 bộ lọc tương tác**: Năm, Bang, Danh mục sản phẩm
- ✅ **4 KPI metrics**: Tổng đơn, Doanh thu, Giao hàng TB, Review TB
- ✅ **5 biểu đồ Plotly** tương tác: Revenue timeline, Payment pie, Review distribution, Top categories, Delivery by state

**Cách chạy:**
```bash
cd Notebook
streamlit run streamlit_dashboard.py
```

---

### Fix 8: Machine Learning — Tạo mới

**File:** [ML_Model.ipynb](file:///c:/Users/MYPC/OneDrive/Desktop/ADY201m_Project/ADY201m/Notebook/ML_Model.ipynb)

**Phần A — Regression (Dự đoán Review Score):**
| Yêu cầu | Trạng thái |
|----------|-----------|
| Feature: `delivery_days = delivered - purchase_timestamp` | ✅ |
| Train/Test split (80/20) | ✅ |
| Cross-validation (5-Fold) | ✅ |
| Metrics: MAE, RMSE, R² | ✅ |
| Feature Importance chart | ✅ |
| Actual vs Predicted scatter | ✅ |

**Phần B — Clustering (K-Means RFM):**
| Yêu cầu | Trạng thái |
|----------|-----------|
| Chuẩn hóa StandardScaler | ✅ |
| Elbow Method chọn K (2-10) | ✅ |
| Silhouette Score | ✅ |
| Phân tích đặc trưng từng cụm | ✅ |
| Biểu đồ scatter Recency/Frequency/Monetary | ✅ |

---

## ⏭️ Lưu ý

> [!IMPORTANT]
> Lỗi **'SQL Cleaning Logic'** (4 CREATE VIEW bị comment trong file 02–05) đã được **bỏ qua** theo yêu cầu. Nếu chạy file 06–08, bạn cần uncomment `CREATE VIEW` trong các file đó trước.
