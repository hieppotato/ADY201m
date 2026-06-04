-- -- 1. Xác định ngày tham chiếu (Ngày mua hàng muộn nhất trên toàn sàn + 1 ngày)
-- DECLARE @ReferenceDate DATETIME;
-- SELECT @ReferenceDate = DATEADD(day, 1, MAX(order_purchase_timestamp)) FROM Cleaned_Orders;

-- -- 2. Tiến hành tính toán và gom nhóm các chỉ số RFM theo từng khách hàng duy nhất
-- SELECT 
--     c.customer_unique_id,
--     -- Recency: Khoảng cách (số ngày) từ lần cuối mua hàng đến ngày tham chiếu
--     DATEDIFF(day, MAX(o.order_purchase_timestamp), @ReferenceDate) AS recency,
--     -- Frequency: Tổng số đơn hàng duy nhất mà khách hàng đó đã mua thành công
--     COUNT(DISTINCT o.order_id) AS frequency,
--     -- Monetary: Tổng số tiền mà khách hàng đó đã chi trả thực tế
--     SUM(p.payment_value) AS monetary
-- FROM
--     Cleaned_Orders AS o
-- JOIN Cleaned_Customers AS c
--     ON o.customer_id = c.customer_id
-- JOIN Cleaned_Orders_Payments AS p
--     ON o.order_id = p.order_id
-- GROUP BY 
--     c.customer_unique_id;

-- CREATE VIEW RFM_Aggregation AS
SELECT 
    c.customer_unique_id,
    -- Tính Recency bằng cách lấy max ngày mua của khách trừ đi ref_date từ bảng nối chéo
    DATEDIFF(day, MAX(o.order_purchase_timestamp), MAX(r.ref_date)) AS recency,
    COUNT(DISTINCT o.order_id) AS frequency,
    SUM(p.payment_value) AS monetary
FROM
    Cleaned_Orders AS o
JOIN Cleaned_Customers AS c
    ON o.customer_id = c.customer_id
JOIN Cleaned_Orders_Payments AS p
    ON o.order_id = p.order_id
-- Nối chéo với một bảng ảo chỉ chứa 1 dòng duy nhất là Ngày tham chiếu
CROSS JOIN (
    SELECT DATEADD(day, 1, MAX(order_purchase_timestamp)) AS ref_date 
    FROM Cleaned_Orders
) AS r
GROUP BY 
    c.customer_unique_id

