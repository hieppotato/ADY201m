-- Tổng hợp số lượng, tỷ lệ % và số kỳ trả góp trung bình theo từng payment_type
CREATE OR ALTER VIEW Payment_Methods_Analysis AS
SELECT
    payment_type,
    COUNT(*) AS payment_count,
    ROUND(COUNT(*) * 100.0 / SUM(COUNT(*)) OVER (), 2) AS payment_pct,
    ROUND(AVG(TRY_CAST(payment_installments AS FLOAT)), 2) AS avg_installments,
    SUM(payment_value) AS total_value
FROM
    Cleaned_Orders_Payments
GROUP BY
    payment_type;
