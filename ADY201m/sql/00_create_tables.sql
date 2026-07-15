USE ADY201m_Project_AI2012;
GO

/*
  Schema bảng RAW cho 9 dataset Olist — chạy TRƯỚC notebook 00_import_dataset.
  Vì notebook 00 dùng `to_sql(if_exists='append')` (append đòi bảng tồn tại sẵn),
  file này tạo schema để ingestion tái lập được trên DB mới (không cần SSMS Import Wizard).

  Tất cả cột để VARCHAR/NVARCHAR (import raw như text) — việc ép kiểu ngày/số làm sau
  ở `sql/type_parsing/*.sql`, còn key + độ dài chuẩn hoá ở `01_setup_and_keys.sql`.
  Text tiếng Bồ (city/category/review comment) dùng NVARCHAR để giữ dấu.

  Idempotent: `IF OBJECT_ID(...) IS NULL` -> chỉ tạo bảng khi chưa có, KHÔNG đụng
  bảng đã tồn tại (an toàn với DB đang chạy).
*/

IF OBJECT_ID('dbo.olist_customers_dataset', 'U') IS NULL
CREATE TABLE olist_customers_dataset (
    customer_id              VARCHAR(50),
    customer_unique_id       VARCHAR(50),
    customer_zip_code_prefix VARCHAR(50),
    customer_city            NVARCHAR(255),
    customer_state           VARCHAR(10)
);
GO

IF OBJECT_ID('dbo.olist_geolocation_dataset', 'U') IS NULL
CREATE TABLE olist_geolocation_dataset (
    geolocation_zip_code_prefix VARCHAR(50),
    geolocation_lat             VARCHAR(50),
    geolocation_lng             VARCHAR(50),
    geolocation_city            NVARCHAR(255),
    geolocation_state           VARCHAR(10)
);
GO

IF OBJECT_ID('dbo.olist_orders_dataset', 'U') IS NULL
CREATE TABLE olist_orders_dataset (
    order_id                      VARCHAR(50),
    customer_id                   VARCHAR(50),
    order_status                  VARCHAR(50),
    order_purchase_timestamp      VARCHAR(50),
    order_approved_at             VARCHAR(50),
    order_delivered_carrier_date  VARCHAR(50),
    order_delivered_customer_date VARCHAR(50),
    order_estimated_delivery_date VARCHAR(50)
);
GO

IF OBJECT_ID('dbo.olist_order_items_dataset', 'U') IS NULL
CREATE TABLE olist_order_items_dataset (
    order_id            VARCHAR(50),
    order_item_id       VARCHAR(50),
    product_id          VARCHAR(50),
    seller_id           VARCHAR(50),
    shipping_limit_date VARCHAR(50),
    price               VARCHAR(50),
    freight_value       VARCHAR(50)
);
GO

IF OBJECT_ID('dbo.olist_order_payments_dataset', 'U') IS NULL
CREATE TABLE olist_order_payments_dataset (
    order_id             VARCHAR(50),
    payment_sequential   VARCHAR(50),
    payment_type         VARCHAR(50),
    payment_installments VARCHAR(50),
    payment_value        VARCHAR(50)
);
GO

IF OBJECT_ID('dbo.olist_order_reviews_dataset', 'U') IS NULL
CREATE TABLE olist_order_reviews_dataset (
    review_id              VARCHAR(50),
    order_id               VARCHAR(50),
    review_score           VARCHAR(50),
    review_comment_title   NVARCHAR(255),
    review_comment_message NVARCHAR(MAX),
    review_creation_date   VARCHAR(50),
    review_answer_timestamp VARCHAR(50)
);
GO

IF OBJECT_ID('dbo.olist_products_dataset', 'U') IS NULL
CREATE TABLE olist_products_dataset (
    product_id                 VARCHAR(50),
    product_category_name      NVARCHAR(255),
    product_name_lenght        VARCHAR(50),
    product_description_lenght VARCHAR(50),
    product_photos_qty         VARCHAR(50),
    product_weight_g           VARCHAR(50),
    product_length_cm          VARCHAR(50),
    product_height_cm          VARCHAR(50),
    product_width_cm           VARCHAR(50)
);
GO

IF OBJECT_ID('dbo.olist_sellers_dataset', 'U') IS NULL
CREATE TABLE olist_sellers_dataset (
    seller_id              VARCHAR(50),
    seller_zip_code_prefix VARCHAR(50),
    seller_city            NVARCHAR(255),
    seller_state           VARCHAR(10)
);
GO

IF OBJECT_ID('dbo.product_category_name_translation', 'U') IS NULL
CREATE TABLE product_category_name_translation (
    product_category_name         NVARCHAR(255),
    product_category_name_english NVARCHAR(255)
);
GO
