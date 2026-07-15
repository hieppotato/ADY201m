-- Tạo VIEW Chứa Thông Tin Customers Đã Được Chuẩn Hóa
CREATE OR ALTER VIEW Cleaned_Customers AS
SELECT 
    customer_id,
    customer_unique_id,
    customer_zip_code_prefix,
    UPPER(TRIM(customer_city)) AS customer_city,
    UPPER(TRIM(customer_state)) AS customer_state
FROM olist_customers_dataset
WHERE 
    -- Đảm bảo khách hàng phải có mã định danh thực tế (phục vụ cho tính RFM)
    customer_unique_id IS NOT NULL
