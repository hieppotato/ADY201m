-- Feature set cho Model A (review score prediction), 1 dòng/order.
-- KHÔNG bao gồm review_comment_message/title — dùng comment text sẽ leak
-- review_score (xem docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md).
CREATE OR ALTER VIEW Model_Features AS
WITH ItemAgg AS (
    SELECT
        order_id,
        SUM(price) AS total_price,
        SUM(freight_value) AS total_freight,
        COUNT(*) AS item_count,
        COUNT(DISTINCT seller_id) AS seller_count
    FROM Cleaned_Orders_Items
    GROUP BY order_id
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
)
SELECT
    o.order_id,
    o.delivery_duration_days AS delivery_days,
    o.delivery_delay_days,
    MONTH(o.order_purchase_timestamp) AS order_month,
    ia.total_price AS price,
    ia.total_freight AS freight_value,
    ia.item_count,
    ia.seller_count,
    fp.payment_type,
    fp.payment_installments,
    c.customer_state,
    s.seller_state,
    ISNULL(t.product_category_name_english, 'unknown') AS product_category,
    r.review_score
FROM Cleaned_Orders o
JOIN Cleaned_Customers c ON o.customer_id = c.customer_id
JOIN ItemAgg ia ON o.order_id = ia.order_id
JOIN FirstItem fi ON o.order_id = fi.order_id
LEFT JOIN olist_sellers_dataset s ON fi.seller_id = s.seller_id
LEFT JOIN product_category_name_translation t ON fi.product_category_name = t.product_category_name
JOIN FirstPayment fp ON o.order_id = fp.order_id
JOIN Cleaned_Order_Reviews r ON o.order_id = r.order_id;
