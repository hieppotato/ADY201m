CREATE OR ALTER VIEW RFM_Aggregation AS
WITH ReferenceDate AS (
    -- Lấy ngày đặt hàng lớn nhất trong hệ thống cộng thêm 1 ngày làm mốc so sánh
    SELECT DATEADD(day, 1, MAX(order_purchase_timestamp)) AS ref_date
    FROM Cleaned_Orders
)
SELECT
    c.customer_unique_id,
    -- CỘT THÊM MỚI 1: Tính số ngày kể từ lần mua cuối
    DATEDIFF(day, MAX(o.order_purchase_timestamp), MAX(r.ref_date)) AS recency_days,
    -- CỘT THÊM MỚI 2: Tần suất mua hàng (số lượng đơn hàng duy nhất)
    COUNT(DISTINCT o.order_id) AS frequency,
    -- CỘT THÊM MỚI 3: Tổng giá trị chi tiêu tích lũy của khách hàng
    ISNULL(SUM(p.payment_value), 0) AS monetary_total
FROM
    Cleaned_Orders o
JOIN
    Cleaned_Customers c ON o.customer_id = c.customer_id
LEFT JOIN
    Cleaned_Orders_Payments p ON o.order_id = p.order_id
CROSS JOIN
    ReferenceDate r
GROUP BY
    c.customer_unique_id;
