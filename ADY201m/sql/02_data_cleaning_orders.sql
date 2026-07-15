-- Lọc Trạng Thái Giao Hàng
-- SELECT DISTINCT
--     order_status
-- FROM
--     olist_orders_dataset
    
--Tạo VIEW Lọc Ra Những Đơn Hàng Đã Giao Thành Công
CREATE OR ALTER VIEW Cleaned_Orders AS

SELECT
    order_id,
    customer_id,
    order_status,
    order_purchase_timestamp,
    order_delivered_customer_date,
    order_estimated_delivery_date,
    -- Tính toán số ngày giao nhận thực tế:
    DATEDIFF(day, order_purchase_timestamp, order_delivered_customer_date) AS delivery_duration_days,
    -- Tính độ trễ so với ngày giao dự kiến (âm/0 = đúng hạn hoặc sớm, dương = trễ):
    DATEDIFF(day, order_estimated_delivery_date, order_delivered_customer_date) AS delivery_delay_days
FROM
    olist_orders_dataset
WHERE
    order_status = N'delivered'
    AND order_delivered_customer_date IS NOT NULL
    -- Loại bỏ lỗi dữ liệu ngày nhận trước ngày mua (giá trị âm):
    AND order_delivered_customer_date >= order_purchase_timestamp;
