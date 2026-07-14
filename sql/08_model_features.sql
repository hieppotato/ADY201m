-- Feature set cho Model A (review score prediction), 1 dòng/order.
-- KHÔNG bao gồm review_comment_message/title — dùng comment text sẽ leak
-- review_score (xem docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md).
-- Tất cả feature đều known-at-prediction-time (ngay sau khi giao hàng): timestamp
-- đơn hàng, logistics, thuộc tính sản phẩm, thanh toán. Feature mới có thể có NULL
-- (timestamp/product attr thiếu ở số ít đơn) -> impute ở Python (notebook 04).
CREATE OR ALTER VIEW Model_Features AS
WITH ItemAgg AS (
    SELECT
        i.order_id,
        SUM(i.price) AS total_price,
        SUM(i.freight_value) AS total_freight,
        COUNT(*) AS item_count,
        COUNT(DISTINCT i.seller_id) AS seller_count,
        -- Thuộc tính sản phẩm trung bình qua các item trong đơn (leak-free):
        AVG(TRY_CAST(p.product_photos_qty AS FLOAT)) AS avg_photos_qty,
        AVG(TRY_CAST(p.product_description_lenght AS FLOAT)) AS avg_description_length,
        AVG(TRY_CAST(p.product_weight_g AS FLOAT)) AS avg_product_weight_g,
        AVG(
            TRY_CAST(p.product_length_cm AS FLOAT)
            * TRY_CAST(p.product_height_cm AS FLOAT)
            * TRY_CAST(p.product_width_cm AS FLOAT)
        ) AS avg_product_volume_cm3
    FROM Cleaned_Orders_Items i
    LEFT JOIN olist_products_dataset p ON i.product_id = p.product_id
    GROUP BY i.order_id
),
FirstItem AS (
    SELECT
        i.order_id,
        i.seller_id,
        p.product_category_name
    FROM Cleaned_Orders_Items i
    LEFT JOIN olist_products_dataset p ON i.product_id = p.product_id
    WHERE i.order_item_id = 1
),
FirstPayment AS (
    SELECT order_id, payment_type, payment_installments
    FROM Cleaned_Orders_Payments
    WHERE payment_sequential = 1
),
PaymentAgg AS (
    SELECT
        order_id,
        SUM(payment_value) AS total_payment_value,
        COUNT(*) AS payment_count,
        MAX(CASE WHEN payment_type = 'voucher' THEN 1 ELSE 0 END) AS has_voucher
    FROM Cleaned_Orders_Payments
    GROUP BY order_id
)
SELECT
    o.order_id,
    o.delivery_duration_days AS delivery_days,
    DATEDIFF(day, ro.order_estimated_delivery_date, ro.order_delivered_customer_date) AS delivery_delay_days,
    -- Timestamp đơn hàng (lấy thêm từ raw, Cleaned_Orders chưa expose):
    DATEDIFF(hour, ro.order_purchase_timestamp, ro.order_approved_at) AS approval_hours,
    DATEDIFF(day, ro.order_approved_at, ro.order_delivered_carrier_date) AS handover_days,
    DATEDIFF(day, ro.order_purchase_timestamp, ro.order_estimated_delivery_date) AS estimated_delivery_days,
    MONTH(o.order_purchase_timestamp) AS order_month,
    ia.total_price AS price,
    ia.total_freight AS freight_value,
    ia.item_count,
    ia.seller_count,
    ia.avg_photos_qty,
    ia.avg_description_length,
    ia.avg_product_weight_g,
    ia.avg_product_volume_cm3,
    fp.payment_type,
    fp.payment_installments,
    pa.total_payment_value,
    pa.payment_count,
    pa.has_voucher,
    c.customer_state,
    s.seller_state,
    ISNULL(t.product_category_name_english, 'unknown') AS product_category,
    r.review_score
FROM Cleaned_Orders o
JOIN olist_orders_dataset ro ON o.order_id = ro.order_id
JOIN Cleaned_Customers c ON o.customer_id = c.customer_id
JOIN ItemAgg ia ON o.order_id = ia.order_id
JOIN FirstItem fi ON o.order_id = fi.order_id
LEFT JOIN olist_sellers_dataset s ON fi.seller_id = s.seller_id
LEFT JOIN product_category_name_translation t ON fi.product_category_name = t.product_category_name
JOIN FirstPayment fp ON o.order_id = fp.order_id
JOIN PaymentAgg pa ON o.order_id = pa.order_id
JOIN Cleaned_Order_Reviews r ON o.order_id = r.order_id;
