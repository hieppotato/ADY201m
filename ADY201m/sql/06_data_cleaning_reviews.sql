-- Tầng làm sạch dữ liệu review: olist_order_reviews_dataset không có PK,
-- 1 order_id có thể có nhiều review (gửi lại/cập nhật ở ngày khác nhau).
-- Giữ lại review MỚI NHẤT theo order_id (review_creation_date DESC).
CREATE OR ALTER VIEW Cleaned_Order_Reviews AS
WITH Ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY review_creation_date DESC
        ) AS rn
    FROM olist_order_reviews_dataset
)
SELECT
    order_id,
    review_id,
    review_score,
    review_comment_title,
    review_comment_message,
    review_creation_date,
    review_answer_timestamp
FROM
    Ranked
WHERE
    rn = 1;
