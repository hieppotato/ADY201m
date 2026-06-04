-- CREATE VIEW Revenue_Analysis AS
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