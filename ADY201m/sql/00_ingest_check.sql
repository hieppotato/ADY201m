/*
================================================================================
INGEST CHECK — kiểm tra dữ liệu ngay sau khi nạp CSV (chạy SAU Import_Dataset.ipynb,
TRƯỚC 01_setup_and_keys.sql) để xác nhận data được nạp đúng/đủ trước khi xử lý tiếp.

Gồm 3 phần:
  1. Row count từng bảng (đối chiếu với số dòng CSV gốc)
  2. % NULL trên các cột quan trọng nhất của từng bảng
  3. Duplicate trên key ID quan trọng
     (olist_customers/geolocation/sellers/products/orders/order_items đã có
      PRIMARY KEY ở 01_setup_and_keys.sql nên về lý thuyết luôn ra 0 sau khi
      file đó chạy xong — phần có giá trị thật là olist_order_reviews_dataset,
      olist_order_payments_dataset và product_category_name_translation, vì
      3 bảng này KHÔNG có PK/UNIQUE constraint nào bảo vệ.)
================================================================================
*/

-- ============================================================================
-- 1. ROW COUNT TỪNG BẢNG
-- ============================================================================
SELECT 'olist_customers_dataset' AS table_name, COUNT(*) AS row_count FROM olist_customers_dataset
UNION ALL SELECT 'olist_geolocation_dataset', COUNT(*) FROM olist_geolocation_dataset
UNION ALL SELECT 'olist_order_items_dataset', COUNT(*) FROM olist_order_items_dataset
UNION ALL SELECT 'olist_order_payments_dataset', COUNT(*) FROM olist_order_payments_dataset
UNION ALL SELECT 'olist_order_reviews_dataset', COUNT(*) FROM olist_order_reviews_dataset
UNION ALL SELECT 'olist_orders_dataset', COUNT(*) FROM olist_orders_dataset
UNION ALL SELECT 'olist_products_dataset', COUNT(*) FROM olist_products_dataset
UNION ALL SELECT 'olist_sellers_dataset', COUNT(*) FROM olist_sellers_dataset
UNION ALL SELECT 'product_category_name_translation', COUNT(*) FROM product_category_name_translation;
GO

-- ============================================================================
-- 2. % NULL TRÊN CÁC CỘT QUAN TRỌNG
-- ============================================================================
SELECT 'olist_customers_dataset' AS table_name, 'customer_unique_id' AS column_name,
       SUM(CASE WHEN customer_unique_id IS NULL THEN 1 ELSE 0 END) AS null_count,
       ROUND(100.0 * SUM(CASE WHEN customer_unique_id IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2) AS null_pct
FROM olist_customers_dataset
UNION ALL
SELECT 'olist_customers_dataset', 'customer_state',
       SUM(CASE WHEN customer_state IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN customer_state IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_customers_dataset
UNION ALL
SELECT 'olist_geolocation_dataset', 'geolocation_lat',
       SUM(CASE WHEN geolocation_lat IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN geolocation_lat IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_geolocation_dataset
UNION ALL
SELECT 'olist_order_items_dataset', 'price',
       SUM(CASE WHEN price IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN price IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_order_items_dataset
UNION ALL
SELECT 'olist_order_items_dataset', 'freight_value',
       SUM(CASE WHEN freight_value IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN freight_value IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_order_items_dataset
UNION ALL
SELECT 'olist_order_payments_dataset', 'payment_value',
       SUM(CASE WHEN payment_value IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN payment_value IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_order_payments_dataset
UNION ALL
SELECT 'olist_order_payments_dataset', 'payment_type',
       SUM(CASE WHEN payment_type IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN payment_type IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_order_payments_dataset
UNION ALL
SELECT 'olist_order_reviews_dataset', 'review_score',
       SUM(CASE WHEN review_score IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN review_score IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_order_reviews_dataset
UNION ALL
SELECT 'olist_order_reviews_dataset', 'review_comment_message',
       SUM(CASE WHEN review_comment_message IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN review_comment_message IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_order_reviews_dataset
UNION ALL
SELECT 'olist_orders_dataset', 'order_approved_at',
       SUM(CASE WHEN order_approved_at IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN order_approved_at IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_orders_dataset
UNION ALL
SELECT 'olist_orders_dataset', 'order_delivered_carrier_date',
       SUM(CASE WHEN order_delivered_carrier_date IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN order_delivered_carrier_date IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_orders_dataset
UNION ALL
SELECT 'olist_orders_dataset', 'order_delivered_customer_date',
       SUM(CASE WHEN order_delivered_customer_date IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN order_delivered_customer_date IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_orders_dataset
UNION ALL
SELECT 'olist_products_dataset', 'product_category_name',
       SUM(CASE WHEN product_category_name IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN product_category_name IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_products_dataset
UNION ALL
SELECT 'olist_products_dataset', 'product_weight_g',
       SUM(CASE WHEN product_weight_g IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN product_weight_g IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_products_dataset
UNION ALL
SELECT 'olist_sellers_dataset', 'seller_state',
       SUM(CASE WHEN seller_state IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN seller_state IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM olist_sellers_dataset
UNION ALL
SELECT 'product_category_name_translation', 'product_category_name_english',
       SUM(CASE WHEN product_category_name_english IS NULL THEN 1 ELSE 0 END),
       ROUND(100.0 * SUM(CASE WHEN product_category_name_english IS NULL THEN 1 ELSE 0 END) / COUNT(*), 2)
FROM product_category_name_translation;
GO

-- ============================================================================
-- 3. DUPLICATE TRÊN KEY ID QUAN TRỌNG
-- ============================================================================
SELECT 'olist_customers_dataset' AS table_name, 'customer_id' AS key_columns, COUNT(*) AS duplicate_groups
FROM (SELECT customer_id FROM olist_customers_dataset GROUP BY customer_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_geolocation_dataset', 'geolocation_zip_code_prefix', COUNT(*)
FROM (SELECT geolocation_zip_code_prefix FROM olist_geolocation_dataset GROUP BY geolocation_zip_code_prefix HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_order_items_dataset', 'order_id+order_item_id', COUNT(*)
FROM (SELECT order_id, order_item_id FROM olist_order_items_dataset GROUP BY order_id, order_item_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_order_payments_dataset', 'order_id+payment_sequential', COUNT(*)
FROM (SELECT order_id, payment_sequential FROM olist_order_payments_dataset GROUP BY order_id, payment_sequential HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_order_reviews_dataset', 'review_id', COUNT(*)
FROM (SELECT review_id FROM olist_order_reviews_dataset GROUP BY review_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_orders_dataset', 'order_id', COUNT(*)
FROM (SELECT order_id FROM olist_orders_dataset GROUP BY order_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_products_dataset', 'product_id', COUNT(*)
FROM (SELECT product_id FROM olist_products_dataset GROUP BY product_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'olist_sellers_dataset', 'seller_id', COUNT(*)
FROM (SELECT seller_id FROM olist_sellers_dataset GROUP BY seller_id HAVING COUNT(*) > 1) d
UNION ALL
SELECT 'product_category_name_translation', 'product_category_name', COUNT(*)
FROM (SELECT product_category_name FROM product_category_name_translation GROUP BY product_category_name HAVING COUNT(*) > 1) d;
GO
