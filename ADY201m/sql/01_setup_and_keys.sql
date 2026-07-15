USE ADY201m_Project_AI2012;
GO

------------------------------------------------------
-- BƯỚC 1: XỬ LÝ DỮ LIỆU TRÙNG LẶP & BẤT ĐỒNG BỘ TRONG GEOLOCATION
------------------------------------------------------
-- 1.1 Xóa dòng trùng lặp trong bảng Geolocation bằng CTE.
--     ORDER BY lat, lng (thay vì (SELECT NULL)) để giữ dòng XÁC ĐỊNH -> dedup
--     tái lập được giữa các lần chạy / máy khác nhau (idempotent + reproducible).
WITH CTE AS (
    SELECT geolocation_zip_code_prefix,
           ROW_NUMBER() OVER(
               PARTITION BY geolocation_zip_code_prefix
               ORDER BY geolocation_lat, geolocation_lng
           ) as row_num
    FROM olist_geolocation_dataset
)
DELETE FROM CTE WHERE row_num > 1;
GO

-- 1.2 Bổ sung các mã zip code bị thiếu từ Customers vào Geolocation (NOT IN -> idempotent)
INSERT INTO olist_geolocation_dataset (geolocation_zip_code_prefix)
SELECT DISTINCT customer_zip_code_prefix
FROM olist_customers_dataset
WHERE customer_zip_code_prefix NOT IN (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset);
GO

-- 1.3 Bổ sung các mã zip code bị thiếu từ Sellers vào Geolocation (NOT IN -> idempotent)
INSERT INTO olist_geolocation_dataset (geolocation_zip_code_prefix)
SELECT DISTINCT seller_zip_code_prefix
FROM olist_sellers_dataset
WHERE seller_zip_code_prefix NOT IN (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset);
GO

------------------------------------------------------
-- BƯỚC 2: TẠO KHÓA CHÍNH (PRIMARY KEY)
--   Bọc IF NOT EXISTS quanh mọi ADD CONSTRAINT -> chạy lại lần 2 không lỗi
--   (đúng tinh thần "1 lệnh tái lập" của src/clean.py).
------------------------------------------------------
-- Geolocation
ALTER TABLE olist_geolocation_dataset ALTER COLUMN geolocation_zip_code_prefix VARCHAR(50) NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_Geolocation')
    ALTER TABLE olist_geolocation_dataset ADD CONSTRAINT PK_Geolocation PRIMARY KEY (geolocation_zip_code_prefix);
GO

-- Customers
ALTER TABLE olist_customers_dataset ALTER COLUMN customer_id VARCHAR(50) NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_Customers')
    ALTER TABLE olist_customers_dataset ADD CONSTRAINT PK_Customers PRIMARY KEY (customer_id);
GO

-- Sellers
ALTER TABLE olist_sellers_dataset ALTER COLUMN seller_id VARCHAR(50) NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_Sellers')
    ALTER TABLE olist_sellers_dataset ADD CONSTRAINT PK_Sellers PRIMARY KEY (seller_id);
GO

-- Products
ALTER TABLE olist_products_dataset ALTER COLUMN product_id VARCHAR(50) NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_Products')
    ALTER TABLE olist_products_dataset ADD CONSTRAINT PK_Products PRIMARY KEY (product_id);
GO

-- Orders
ALTER TABLE olist_orders_dataset ALTER COLUMN order_id VARCHAR(50) NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_Orders')
    ALTER TABLE olist_orders_dataset ADD CONSTRAINT PK_Orders PRIMARY KEY (order_id);
GO

-- Order Items (Khóa chính kép)
ALTER TABLE olist_order_items_dataset ALTER COLUMN order_id VARCHAR(50) NOT NULL;
ALTER TABLE olist_order_items_dataset ALTER COLUMN order_item_id INT NOT NULL;
GO
IF NOT EXISTS (SELECT 1 FROM sys.key_constraints WHERE name = 'PK_OrderItems')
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
-- BƯỚC 4: THIẾT LẬP KHÓA NGOẠI (FOREIGN KEY) — cũng bọc IF NOT EXISTS
------------------------------------------------------
-- Liên kết đến Geolocation
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Customers_Geolocation')
    ALTER TABLE olist_customers_dataset
    ADD CONSTRAINT FK_Customers_Geolocation FOREIGN KEY (customer_zip_code_prefix) REFERENCES olist_geolocation_dataset(geolocation_zip_code_prefix);
GO

IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Sellers_Geolocation')
    ALTER TABLE olist_sellers_dataset
    ADD CONSTRAINT FK_Sellers_Geolocation FOREIGN KEY (seller_zip_code_prefix) REFERENCES olist_geolocation_dataset(geolocation_zip_code_prefix);
GO

-- Liên kết Đơn hàng
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Orders_Customers')
    ALTER TABLE olist_orders_dataset
    ADD CONSTRAINT FK_Orders_Customers FOREIGN KEY (customer_id) REFERENCES olist_customers_dataset(customer_id);
GO

-- Liên kết Chi tiết đơn hàng
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_OrderItems_Orders')
    ALTER TABLE olist_order_items_dataset
    ADD CONSTRAINT FK_OrderItems_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_OrderItems_Products')
    ALTER TABLE olist_order_items_dataset
    ADD CONSTRAINT FK_OrderItems_Products FOREIGN KEY (product_id) REFERENCES olist_products_dataset(product_id);
GO
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_OrderItems_Sellers')
    ALTER TABLE olist_order_items_dataset
    ADD CONSTRAINT FK_OrderItems_Sellers FOREIGN KEY (seller_id) REFERENCES olist_sellers_dataset(seller_id);
GO

-- Liên kết Thanh toán & Đánh giá
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Payments_Orders')
    ALTER TABLE olist_order_payments_dataset
    ADD CONSTRAINT FK_Payments_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
IF NOT EXISTS (SELECT 1 FROM sys.foreign_keys WHERE name = 'FK_Reviews_Orders')
    ALTER TABLE olist_order_reviews_dataset
    ADD CONSTRAINT FK_Reviews_Orders FOREIGN KEY (order_id) REFERENCES olist_orders_dataset(order_id);
GO
