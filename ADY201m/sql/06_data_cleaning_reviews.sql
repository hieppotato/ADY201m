-- Tầng làm sạch dữ liệu review: olist_order_reviews_dataset không có PK,
-- 1 order_id có thể có nhiều review (gửi lại/cập nhật ở ngày khác nhau).
-- Giữ lại review MỚI NHẤT theo order_id (review_creation_date DESC).
--
-- TIE-BREAK BẮT BUỘC: review_creation_date chỉ có độ phân giải NGÀY, nên 2 review
-- của cùng order_id trong cùng ngày sẽ hoà. ORDER BY hoà -> ROW_NUMBER chọn dòng
-- nào là tuỳ query plan, KHÔNG tất định giữa các lần chạy -> review_score (NHÃN của
-- Model A) có thể đổi mà không ai biết. Thêm review_answer_timestamp (có giờ) rồi
-- review_id (unique) làm chốt chặn -> thứ tự tất định tuyệt đối.
-- Cùng loại lỗi với việc thiếu ORDER BY order_id ở src/extract.py (xem docstring
-- load_features): SQL Server không cam kết thứ tự nếu ta không chỉ định đủ.
CREATE OR ALTER VIEW Cleaned_Order_Reviews AS
WITH Ranked AS (
    SELECT
        *,
        ROW_NUMBER() OVER (
            PARTITION BY order_id
            ORDER BY review_creation_date DESC, review_answer_timestamp DESC, review_id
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
