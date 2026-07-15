CREATE OR ALTER VIEW Revenue_Analysis AS
SELECT
    -- CỘT THÊM MỚI: Tách năm, quý, tháng đặt hàng
    YEAR(o.order_purchase_timestamp) AS [year],
    DATEPART(quarter, o.order_purchase_timestamp) AS [quarter],
    MONTH(o.order_purchase_timestamp) AS [month],
    -- CỘT THÊM MỚI: Tổng tiền sản phẩm
    SUM(i.price) AS product_revenue,
    -- CỘT THÊM MỚI: Tổng tiền phí vận chuyển
    SUM(i.freight_value) AS freight_revenue,
    -- CỘT THÊM MỚI: Tổng doanh thu gộp (Tiền hàng + Phí ship)
    SUM(i.price + i.freight_value) AS total_revenue,
    -- CỘT THÊM MỚI: Tổng số đơn hàng trong tháng/quý
    COUNT(DISTINCT o.order_id) AS orders_count
FROM
    Cleaned_Orders o
LEFT JOIN
    Cleaned_Orders_Items i ON o.order_id = i.order_id
GROUP BY
    YEAR(o.order_purchase_timestamp),
    DATEPART(quarter, o.order_purchase_timestamp),
    MONTH(o.order_purchase_timestamp);

