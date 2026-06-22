# Evaluation Report — Model A: Review Score / Dissatisfaction Prediction

> Phase 5, Model A. Số liệu là kết quả thật từ
> `notebooks/04_modeling_review_score.ipynb` chạy trên view `Model_Features`
> (SQL Server, `ADY201m_Project_AI2012`), không phải số mẫu. Notebook huấn luyện
> **2 model** trên cùng feature set: (A1) 5-class review_score và (A2) nhị phân
> "không hài lòng" — A2 là deliverable chính, đúng business goal của report.

## Quyết định data leakage

`review_comment_message`/`review_comment_title` bị loại khỏi feature set. Hai cột
này được khách viết CÙNG LÚC với lúc chấm `review_score` — sentiment của text gần
như paraphrase lại điểm số, nên đưa vào model sẽ làm metric tăng ảo nhưng model
KHÔNG dùng được cho mục tiêu thật: *"dự báo sự không hài lòng của khách hàng TRƯỚC
KHI nó xảy ra"* — tại thời điểm cần dự đoán (ngay sau khi giao hàng) review text
chưa tồn tại. Mọi feature dùng đều known-at-prediction-time.

## Dữ liệu & feature set

- Nguồn: view `Model_Features` — 95,746 đơn hàng (1 dòng/đơn, không fan-out).
- Phân phối review_score: 1★=9.8% · 2★=3.0% · 3★=8.3% · 4★=19.7% · 5★=59.2%
  (lệch nặng về 5★). Gộp nhị phân: "không hài lòng" (1-3★) = **21.1%**.
- Split 80/20 stratified, `random_state=42` → train 76,596 / test 19,150.

Feature (28 cột sau feature engineering, KHÔNG có review text):

- **Logistics/thời gian:** `delivery_days, delivery_delay_days, delivered_late,
  approval_hours, handover_days, estimated_delivery_days, estimate_buffer_days`
- **Giá/thanh toán:** `price, freight_value, freight_ratio, price_per_item,
  total_payment_value, payment_to_price_ratio, payment_count, payment_installments,
  has_voucher, payment_type`
- **Sản phẩm:** `item_count, seller_count, avg_photos_qty, avg_description_length,
  avg_product_weight_g, avg_product_volume_cm3, product_category`
- **Khác:** `customer_state, seller_state, same_state, order_month`

So với phiên bản đầu (13 feature), đã enrich thêm timestamp đơn hàng, thuộc tính
sản phẩm và tổng thanh toán. Numeric branch có `SimpleImputer(median)` (vài feature
mới có NULL < 1.4%).

## Tuning (Optuna, TPE seed=42, 30 trials/model, 5-fold StratifiedKFold)

3 thuật toán mỗi bài toán: RandomForest, XGBoost, LogisticRegression. Xử lý imbalance:
RF/LogReg `class_weight='balanced'`; XGBoost `sample_weight` nghịch đảo tần suất
(5-class) / `scale_pos_weight` (nhị phân). LogReg dùng `solver='lbfgs'` (saga quá
chậm/không hội tụ trên feature set đã enrich).

---

## A1 — 5-class review_score

Scoring tuning = F1-macro.

| Model | CV F1-macro |
|---|---|
| **RandomForest** | **0.3053** |
| XGBoost | 0.3037 |
| LogisticRegression | 0.2993 |

**Model chọn: RandomForest.** Kết quả test:

| Metric | Giá trị |
|---|---|
| Accuracy | 0.520 |
| F1-macro | 0.306 |
| AUC-OvR (macro) | 0.616 |

Per-class F1: 1★=0.44 · 2★=0.07 · 3★=0.11 · 4★=0.21 · 5★=0.70

**Acceptance (F1-macro > 0.35): KHÔNG ĐẠT (0.306).** Enrich feature đẩy Accuracy từ
0.465 → 0.520 nhưng F1-macro gần như không đổi: macro-average coi 5 lớp ngang nhau,
mà 2★/3★ quá hiếm và feature giao dịch không bắt được nguyên nhân thật của điểm
trung bình. CV ≈ test → là trần của bài toán 5-class, không phải lỗi tuning.

---

## A2 — Nhị phân "không hài lòng" (deliverable chính) — ✅ ĐẠT

Target: `negative = review_score ≤ 3`. Scoring tuning = PR-AUC (`average_precision`,
phù hợp dữ liệu lệch). Threshold quyết định chọn bằng cách tối đa F1 trên out-of-fold
proba của train (≈ 0.515), không đụng test set.

| Model | CV PR-AUC |
|---|---|
| **XGBoost** | **0.5113** |
| RandomForest | 0.5092 |
| LogisticRegression | 0.4854 |

**Model chọn: XGBoost.** Kết quả test:

| Metric | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| ROC-AUC | **0.724** | ≥ 0.70 | ✅ ĐẠT |
| F1 (lớp "không hài lòng") | **0.467** | ≥ 0.45 | ✅ ĐẠT |
| PR-AUC | 0.517 | baseline ≈ 0.21 | ~2.5× baseline |
| Accuracy | 0.77 | — | — |

```
                       precision    recall  f1-score   support
      hài lòng (4-5★)       0.86      0.84      0.85     15117
không hài lòng (1-3★)       0.45      0.49      0.47      4033
             accuracy                           0.77     19150
            macro avg       0.65      0.66      0.66     19150
```

Confusion matrix `[[TN FP],[FN TP]]`: `[[12708, 2409], [2072, 1961]]` — bắt được
1,961/4,033 ≈ 49% đơn sẽ bị review thấp tại threshold tối đa F1. Hạ threshold sẽ
tăng recall (bắt nhiều đơn rủi ro hơn, đổi lại nhiều cảnh báo nhầm) tùy mục tiêu.

**Vì sao A2 đạt còn A1 không:** gộp về 2 lớp loại bỏ vấn đề phân biệt 2★/3★/4★
(các lớp giữa gần như không tách được bằng feature giao dịch), tập trung vào tín
hiệu rõ nhất (hài lòng vs không) — đúng câu hỏi kinh doanh report đặt ra, và vẫn
không leakage nên dùng được thực tế.

## Reproducibility

Optuna seed=42 cố định, nhưng RF/XGB với `n_jobs=-1` cho chênh lệch floating-point
nhỏ giữa các lần chạy (thứ tự reduction đa luồng): F1-macro 5-class dao động
~0.305-0.309, ROC-AUC nhị phân ~0.72. Không đổi kết luận (A2 đạt cả 2 ngưỡng).

## Đề xuất cải thiện tiếp

- Thêm feature mức seller (rating lịch sử, tỷ lệ đơn trễ của seller) — cần aggregation
  phức tạp hơn, cẩn thận leakage thời gian.
- Calibrate xác suất (Platt/isotonic) nếu cần dùng probability trực tiếp để xếp hạng rủi ro.
- Thử oversampling (SMOTE) cho lớp thiểu số thay vì chỉ class_weight.

## Artifacts

- `sql/08_model_features.sql` — view `Model_Features` (đã enrich)
- `notebooks/04_modeling_review_score.ipynb` — toàn bộ pipeline 2 model
- `models/review_score_model.pkl` — RandomForest 5-class (không commit, xem `.gitignore`)
- `models/dissatisfaction_model.pkl` — XGBoost nhị phân + threshold (không commit)
