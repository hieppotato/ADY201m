-- Tạo VIEW Chứa Các Thông Tin Sản Phẩm Hợp Lệ
CREATE OR ALTER VIEW Cleaned_Orders_Items AS
SELECT 
    order_id,
    order_item_id,
    product_id,
    seller_id,
    price,
    freight_value
FROM olist_order_items_dataset
WHERE 
    price > 0 
    AND freight_value >= 0
