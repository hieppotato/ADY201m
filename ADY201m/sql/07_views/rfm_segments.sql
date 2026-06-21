-- Gán điểm R/F/M (NTILE 5) và nhãn segment cho từng khách hàng, dựa trên RFM_Aggregation
CREATE OR ALTER VIEW RFM_Segments AS
WITH Scored AS (
    SELECT
        customer_unique_id,
        recency_days,
        frequency,
        monetary_total,
        -- Recency: gần nhất (recency_days nhỏ) -> điểm cao nhất (5)
        -- customer_unique_id làm tiebreaker phụ để kết quả ổn định/tái lập được
        -- giữa các lần chạy lại (NTILE không có thứ tự xác định cho các giá trị bằng nhau)
        6 - NTILE(5) OVER (ORDER BY recency_days ASC, customer_unique_id ASC) AS R,
        -- Frequency: mua nhiều nhất -> điểm cao nhất (5)
        NTILE(5) OVER (ORDER BY frequency ASC, customer_unique_id ASC) AS F,
        -- Monetary: chi tiêu nhiều nhất -> điểm cao nhất (5)
        NTILE(5) OVER (ORDER BY monetary_total ASC, customer_unique_id ASC) AS M
    FROM RFM_Aggregation
)
SELECT
    customer_unique_id,
    recency_days,
    frequency,
    monetary_total,
    R,
    F,
    M,
    CASE
        WHEN R >= 4 AND F >= 4 THEN 'Champions'
        WHEN R >= 3 AND F >= 3 THEN 'Loyal Customers'
        WHEN R >= 4 THEN 'Recent Customers'
        WHEN R <= 2 AND F >= 3 THEN 'At Risk'
        WHEN F >= 3 THEN 'Potential Loyalists'
        WHEN R <= 2 AND F <= 2 THEN 'Lost'
        ELSE 'At Risk'
    END AS Segment
FROM Scored;
