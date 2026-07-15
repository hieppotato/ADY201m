CREATE OR ALTER VIEW Delivery_Tracking AS

SELECT
    c.customer_state AS state,
    -- CỘT THÊM MỚI 1: Thời gian giao hàng trung bình (làm tròn 2 chữ số thập phân)
    ROUND(AVG(CAST(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date) AS FLOAT)), 2) AS avg_delivery_days,
    -- CỘT THÊM MỚI 2: Thời gian giao hàng nhanh nhất
    MIN(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date)) AS min_delivery_days,
    -- CỘT THÊM MỚI 3: Thời gian giao hàng lâu nhất
    MAX(DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date)) AS max_delivery_days,
    -- CỘT THÊM MỚI 4: Tổng số đơn giao của bang
    COUNT(DISTINCT o.order_id) AS total_orders
FROM
    Cleaned_Orders o
LEFT JOIN
    Cleaned_Customers c ON o.customer_id = c.customer_id
WHERE
    -- Lọc bỏ outliers (các đơn hàng lỗi hoặc bị giao trễ quá 60 ngày)
    DATEDIFF(day, o.order_purchase_timestamp, o.order_delivered_customer_date) BETWEEN 0 AND 60
GROUP BY
    c.customer_state;

   