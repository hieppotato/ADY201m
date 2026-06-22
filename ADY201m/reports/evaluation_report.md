# Evaluation Report — Phase 5 Machine Learning

> Số liệu là kết quả thật từ notebook chạy trên SQL Server
> (`ADY201m_Project_AI2012`), không phải số mẫu. Phase 5 có **2 model** theo
> `docs/olist_pipeline_report.md`:
> - **Model A — Dự đoán review score** (`04_modeling_review_score.ipynb`): học có
>   giám sát trên view `Model_Features`. Notebook train 2 biến thể cùng feature set:
>   (A1) 5-class review_score và (A2) nhị phân "không hài lòng" — A2 là deliverable
>   chính, đúng business goal.
> - **Model B — Phân cụm khách hàng** (`05_clustering_kmeans.ipynb`): KMeans không
>   giám sát trên RFM gốc (view `RFM_Aggregation`).
>
> Toàn bộ logic ML nằm ở `src/` (extract/features/train/evaluate/predict/cluster);
> notebook chỉ orchestrate.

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
| **RandomForest** | **0.3032** |
| XGBoost | 0.3023 |
| LogisticRegression | 0.2979 |

**Model chọn: RandomForest.** Kết quả test:

| Metric | Giá trị |
|---|---|
| Accuracy | 0.522 |
| F1-macro | 0.304 |
| AUC-OvR (macro) | 0.622 |

Per-class F1: 1★=0.44 · 2★=0.07 · 3★=0.11 · 4★=0.20 · 5★=0.70

**Acceptance (F1-macro > 0.35): KHÔNG ĐẠT (0.304).** Enrich feature đẩy Accuracy từ
0.465 → 0.522 nhưng F1-macro gần như không đổi: macro-average coi 5 lớp ngang nhau,
mà 2★/3★ quá hiếm và feature giao dịch không bắt được nguyên nhân thật của điểm
trung bình. CV ≈ test → là trần của bài toán 5-class, không phải lỗi tuning.

---

## A2 — Nhị phân "không hài lòng" (deliverable chính) — ✅ ĐẠT

Target: `negative = review_score ≤ 3`. Scoring tuning = PR-AUC (`average_precision`,
phù hợp dữ liệu lệch). Threshold quyết định chọn bằng cách tối đa F1 trên out-of-fold
proba của train (≈ 0.523), không đụng test set.

| Model | CV PR-AUC |
|---|---|
| **XGBoost** | **0.5101** |
| RandomForest | 0.5064 |
| LogisticRegression | 0.4838 |

**Model chọn: XGBoost.** Kết quả test:

| Metric | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| ROC-AUC | **0.724** | ≥ 0.70 | ✅ ĐẠT |
| F1 (lớp "không hài lòng") | **0.475** | ≥ 0.45 | ✅ ĐẠT |
| PR-AUC | 0.526 | baseline ≈ 0.21 | ~2.5× baseline |
| Accuracy | 0.77 | — | — |

```
                       precision    recall  f1-score   support
      hài lòng (4-5★)       0.86      0.85      0.85     15117
không hài lòng (1-3★)       0.46      0.49      0.48      4033
             accuracy                           0.77     19150
            macro avg       0.66      0.67      0.66     19150
```

Confusion matrix `[[TN FP],[FN TP]]`: `[[12778, 2339], [2046, 1987]]` — bắt được
1,987/4,033 ≈ 49% đơn sẽ bị review thấp tại threshold tối đa F1. Hạ threshold sẽ
tăng recall (bắt nhiều đơn rủi ro hơn, đổi lại nhiều cảnh báo nhầm) tùy mục tiêu.

**Vì sao A2 đạt còn A1 không:** gộp về 2 lớp loại bỏ vấn đề phân biệt 2★/3★/4★
(các lớp giữa gần như không tách được bằng feature giao dịch), tập trung vào tín
hiệu rõ nhất (hài lòng vs không) — đúng câu hỏi kinh doanh report đặt ra, và vẫn
không leakage nên dùng được thực tế.

---

## B — Phân cụm khách hàng (KMeans)

Học **không giám sát** trên RFM gốc (view `RFM_Aggregation`): `recency_days,
frequency, monetary_total` cho **93,350 khách** (1 dòng/`customer_unique_id`). Pipeline
= `StandardScaler` → `KMeans(random_state=42, n_init=10)`. Mục tiêu: phân nhóm khách
quan do data quyết định, bổ sung cho phân khúc rule-based (NTILE) của Phase 3.

**Chọn K bằng Elbow method** (inertia theo K=2..10):

| K | 2 | 3 | **4** | 5 | 6 | 7 | 8 | 9 | 10 |
|---|---|---|---|---|---|---|---|---|---|
| inertia (×1000) | 202 | 138 | **92** | 77 | 64 | 54 | 48 | 44 | 40 |

Inertia gãy rõ tới K=4 (giảm ~45k từ K=3) rồi chậm hẳn (K4→5 chỉ -15k) → **chọn K=4**.

**Profile 4 cluster (trung bình R/F/M):**

| Cluster | Số khách | Recency (ngày) | Frequency | Monetary | Diễn giải |
|---|---|---|---|---|---|
| 0 | 37,447 | 388 | 1.0 | 134 | Ngủ đông (lâu không mua lại) |
| 1 | 50,714 | 129 | 1.0 | 134 | Mới/gần đây, giá trị thường |
| 2 | 2,417 | 240 | 1.0 | **1,161** | Chi tiêu cao (big spender) |
| 3 | 2,772 | 221 | **2.1** | 290 | Mua lặp lại (loyal/repeat) |

Phân cụm tách rõ 2 nhóm giá trị cao theo 2 chiều khác nhau: cluster 2 (chi tiêu lớn/đơn)
và cluster 3 (mua nhiều lần) — đúng tinh thần RFM, và khách quan hơn ngưỡng NTILE cố định.

**Acceptance:** elbow plot được vẽ + K xác nhận trước khi train ✅; `kmeans_model.pkl`
load lại bằng `joblib` và predict khớp (round-trip OK) ✅.

## Reproducibility

Optuna seed=42 cố định, nhưng RF/XGB với `n_jobs=-1` cho chênh lệch floating-point
nhỏ giữa các lần chạy (thứ tự reduction đa luồng): F1-macro 5-class dao động
~0.304-0.309, F1(nhị phân) ~0.47, ROC-AUC nhị phân ~0.72. Không đổi kết luận (A2 đạt
cả 2 ngưỡng). Model B (KMeans) `random_state=42` + `n_init=10` → ổn định giữa các lần chạy.

## Đề xuất cải thiện tiếp

- Thêm feature mức seller (rating lịch sử, tỷ lệ đơn trễ của seller) — cần aggregation
  phức tạp hơn, cẩn thận leakage thời gian.
- Calibrate xác suất (Platt/isotonic) nếu cần dùng probability trực tiếp để xếp hạng rủi ro.
- Thử oversampling (SMOTE) cho lớp thiểu số thay vì chỉ class_weight.

## Artifacts

- `sql/08_model_features.sql` — view `Model_Features` (đã enrich); `sql/07_views/rfm_aggregation.sql` — RFM gốc cho Model B
- `src/{extract,features,train,evaluate,predict,cluster}.py` — pipeline ML tách module (notebook gọi vào đây)
- `notebooks/04_modeling_review_score.ipynb` — orchestrator Model A (2 biến thể)
- `notebooks/05_clustering_kmeans.ipynb` — orchestrator Model B (KMeans + elbow + 3D scatter)
- `models/review_score_model.pkl` — RandomForest 5-class (không commit, xem `.gitignore`)
- `models/dissatisfaction_model.pkl` — XGBoost nhị phân + threshold (không commit)
- `models/kmeans_model.pkl` — KMeans K=4 (pipeline gồm scaler, không commit)
