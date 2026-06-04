-- CREATE VIEW Delivery_Tracking AS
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