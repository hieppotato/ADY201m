-- Lọc Các Hình Thức Thanh Toán Không Được Xác Định
-- SELECT DISTINCT
--     payment_type
-- FROM olist_order_payments_dataset

-- Tạo VIEW Chứa Các Thanh Toán Hợp Lệ
CREATE OR ALTER VIEW Cleaned_Orders_Payments AS
SELECT 
    order_id,
    payment_sequential,
    payment_type,
    payment_installments,
    payment_value
FROM olist_order_payments_dataset
WHERE 
    payment_value > 0
    AND payment_type != N'not_defined'

