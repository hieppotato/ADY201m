# Evaluation Report — Phase 5 Machine Learning

> **Lưu ý sau feature selection:** Model A hiện đã lọc còn 16 feature trong
> `src/features.py`. Các metric có số ở dưới là baseline lịch sử từ bản feature set
> trước đó và **không dùng làm kết quả cuối** cho reduced feature set. Cần chạy lại
> notebook 04/06/07 để cập nhật metric và sinh lại artifact.
>
> Số liệu baseline được chạy trên SQL Server
> (`ADY201m_Project_AI2012`), không phải số mẫu. Phase 5 có **2 model** theo
> `docs/olist_pipeline_report.md`:
> - **Model A — Dự đoán review score** (`04_modeling_review_score.ipynb`): học có
>   giám sát trên view `Model_Features`. Notebook train 2 biến thể cùng feature set:
>   (A1) 5-class review_score và (A2) nhị phân "không hài lòng" — A2 là deliverable
>   chính, đúng business goal.
> - **Model B — Phân cụm khách hàng** (`05_clustering_kmeans.ipynb`): KMeans không
>   giám sát trên RFM gốc (view `RFM_Aggregation`).
>
> Toàn bộ logic ML nằm ở `src/` (extract/features/train_model/evaluate/predict/segment);
> notebook chỉ orchestrate.

## Quyết định data leakage

`review_comment_message`/`review_comment_title` bị loại khỏi feature set. Hai cột
này được khách viết CÙNG LÚC với lúc chấm `review_score` — sentiment của text gần
như paraphrase lại điểm số, nên đưa vào model sẽ làm metric tăng ảo nhưng model
KHÔNG dùng được cho mục tiêu thật: *"dự báo sự không hài lòng của khách hàng TRƯỚC
KHI nó xảy ra"* — tại thời điểm cần dự đoán (ngay sau khi giao hàng) review text
chưa tồn tại. Mọi feature dùng đều known-at-prediction-time.

## Dữ liệu & feature set

> **Cập nhật feature selection:** model chính hiện đã lọc còn 16 feature ý nghĩa nhất trong `src/features.py`. Cần chạy lại notebook 04 để cập nhật metric/artifact theo reduced feature set trước khi nộp bản cuối.

- Nguồn: view `Model_Features` — 95,746 đơn hàng (1 dòng/đơn, không fan-out).
- Phân phối review_score: 1★=9.8% · 2★=3.0% · 3★=8.3% · 4★=19.7% · 5★=59.2%
  (lệch nặng về 5★). Gộp nhị phân: "không hài lòng" (1-3★) = **21.1%**.
- Split 80/20 stratified, `random_state=42` → train 76,596 / test 19,150.

Feature chính sau khi lọc (16 cột trước OneHot, KHÔNG có review text):

- **Logistics/thời gian:** `delivery_days, delivery_delay_days, delivered_late,
  handover_days, estimated_delivery_days, estimate_buffer_days`
- **Độ phức tạp đơn/thanh toán:** `item_count, seller_count, payment_installments,
  freight_value, price_per_item`
- **Sản phẩm/seller context:** `avg_product_volume_cm3, avg_product_weight_g,
  avg_description_length, seller_state, product_category`

Các feature bị loại khỏi model chính vì tín hiệu yếu/trùng lặp theo EDA/SHAP:
`approval_hours, price, freight_ratio, payment_to_price_ratio, total_payment_value,
payment_count, avg_photos_qty, payment_type, customer_state, order_month, same_state,
has_voucher`. Numeric branch vẫn có `SimpleImputer(median)` cho vài feature có NULL.

## Tuning (Optuna, TPE seed=42, 30 trials/model, 5-fold StratifiedKFold)

3 thuật toán mỗi bài toán: RandomForest, XGBoost, LogisticRegression. Xử lý imbalance:
RF/LogReg `class_weight='balanced'`; XGBoost `sample_weight` nghịch đảo tần suất
(5-class) / `scale_pos_weight` (nhị phân). LogReg dùng `solver='lbfgs'` (saga quá
chậm/không hội tụ trên feature set có OneHot).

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

**Baseline cũ:** F1-macro 5-class không đạt mốc 0.35. Với reduced feature set 16 cột,
cần rerun notebook 04 để xác nhận lại metric; nếu F1-macro vẫn thấp, giữ bài toán
nhị phân làm deliverable chính.

---

## A2 — Nhị phân "không hài lòng" (deliverable chính) — cần rerun với 16 feature

Target: `negative = review_score ≤ 3`. Scoring tuning = PR-AUC (`average_precision`,
phù hợp dữ liệu lệch). Threshold quyết định chọn bằng cách tối đa F1 trên out-of-fold
proba của train (≈ 0.523), không đụng test set.

| Model | CV PR-AUC |
|---|---|
| **XGBoost** | **0.5101** |
| RandomForest | 0.5064 |
| LogisticRegression | 0.4838 |

**Baseline cũ chọn: XGBoost.** Kết quả dưới đây chỉ để tham khảo lịch sử, cần rerun
với 16 feature trước khi chốt:

| Metric | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| ROC-AUC | **0.724** | ≥ 0.70 | Baseline cũ |
| F1 (lớp "không hài lòng") | **0.475** | ≥ 0.45 | Baseline cũ |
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

### Cải thiện Model B: validate K + log-transform RFM

Logic ở `src/segment.py` (`cluster_scores`, `make_cluster_pipeline(log=True)`),
orchestrate ở `notebooks/08_clustering_improve.ipynb`.

**1. Validate K khách quan** (silhouette cao = tốt, Davies-Bouldin thấp = tốt; chỉ so
trong CÙNG không gian). K=2 cao nhất nhưng chỉ tách "outlier vs phần còn lại". Trong
K≥3, **K=4** là điểm tốt nhất ở không gian raw (silhouette 0.49, DB 0.68) → **xác nhận
khách quan** lựa chọn K=4 từ Elbow.

**2. Log-transform R/F/M.** `monetary_total` lệch phải nặng (median 108, max 13,664) →
KMeans thô **phí cả 1 cụm chỉ để cô lập ~2,400 khách chi tiêu cực lớn**, còn ~88k khách
chia 2 cụm chỉ khác recency (monetary gần như bằng nhau ~134). Sau `log1p`, monetary phân
hoá cho TOÀN BỘ khách thành các tầng giá trị:

| | RAW K=4 (cụm theo monetary) | LOG K=4 (cụm theo monetary) |
|---|---|---|
| Cụm 1 | 50,714 — R129 M134 | 16,327 — R43 **M134** (mới) |
| Cụm 2 | 37,447 — R388 M134 | 42,126 — R288 **M68** (giá trị thấp) |
| Cụm 3 | 2,772 — R221 F2.1 M290 | 32,096 — R274 **M296** (giá trị cao) |
| Cụm 4 | **2,417 — M1,161** (outlier) | 2,801 — R221 F2.1 M309 (repeat) |

LOG cho phân khúc cân bằng & hữu dụng hơn (tầng giá trị thấp/trung/cao chéo recency) thay
vì lãng phí 1 cụm cho outlier. Silhouette LOG thấp hơn chỉ vì đã bỏ "độ tách giả" của
outlier — đánh đổi đúng để có ý nghĩa kinh doanh. → lưu `models/kmeans_log_model.pkl`
(giữ nguyên `kmeans_model.pkl` gốc).

**3. Gắn cluster với hành động** (bản LOG):

| Cụm | Hành động |
|---|---|
| Khách mới/đang hoạt động (R gần, 1 lần) | Onboarding, cross/upsell, đẩy thành trung thành |
| Giá trị thấp đang nguội (R xa, M thấp) | Win-back chi phí thấp (email, ưu đãi nhẹ) |
| Giá trị cao đang nguội (R xa, M cao) | Ưu tiên win-back cá nhân hoá — mất nhóm này tốn nhất |
| Trung thành/repeat (F~2.1) | Loyalty program, giữ chân, referral |

## Chẩn đoán Overfitting / Underfitting (Model A)

Overfit/underfit chỉ áp dụng cho **học có giám sát** (Model A). Logic ở
`src/diagnostics.py`, orchestrate ở `notebooks/06_overfit_underfit_check.ipynb`,
dùng đúng train/test split của notebook 04.

**1. Train-vs-test gap** — cần rerun với artifact 16 feature:

| Bài toán (metric) | train | test | gap | Kết luận |
|---|---|---|---|---|
| 5-class F1-macro | Pending rerun | Pending rerun | Pending rerun | Cập nhật sau notebook 06 |
| Nhị phân ROC-AUC | Pending rerun | Pending rerun | Pending rerun | Cập nhật sau notebook 06 |

Sau khi rerun, nếu train cao hơn test nhiều thì model overfit; nếu train và test đều
thấp thì model underfit/chạm trần.

**2. Learning curve** — cần rerun với reduced feature set:

- Cập nhật lại train/CV curve trong notebook 06 sau khi notebook 04 sinh artifact mới.
- Dùng kết quả mới để kết luận overfit/underfit cho model 16 feature.

**Kỹ thuật đã dùng để chống overfit/underfit:**

- *Chống overfit:* cross-validation 5-fold khi tune (chọn theo điểm validation),
  giới hạn độ phức tạp (`max_depth`, `min_samples_leaf`), regularization (LogReg `C`,
  XGBoost `subsample`/`colsample_bytree` < 1), holdout test 20% chỉ chạm 1 lần, loại
  data leakage (bỏ review text → tránh overfit ảo).
- *Chống underfit:* giữ lại các feature mạnh nhất sau EDA/SHAP (delivery, order complexity, seller/product context),
  dùng model phi tuyến đủ năng lực (RF/XGBoost), xử lý imbalance
  (`class_weight`/`scale_pos_weight` để không "lười" đoán lớp đa số), và reframe
  5-class → nhị phân khi 5-class chạm trần.

## Cải thiện Model A: diễn giải (SHAP) + ngưỡng theo chi phí

Hai cải thiện **vận hành** cho model nhị phân (logic ở `src/evaluate.py` + `src/interpret.py`,
orchestrate ở `notebooks/07_model_a_interpretability.ipynb`). Các số trong phần này là
baseline cũ; cần rerun notebook 07 sau khi sinh artifact 16 feature.

**1. Ngưỡng theo chi phí kinh doanh.** Ngưỡng F1-max (~0.52) cân bằng precision/recall, nhưng
nếu bỏ sót 1 khách không hài lòng (FN) đắt hơn 1 cảnh báo nhầm (FP), nên hạ ngưỡng. Chọn ngưỡng
tối thiểu kỳ vọng chi phí trên OOF train, đánh giá trên test:

| Tiêu chí | Ngưỡng | Recall | Precision | FN | FP | Chi phí (5·FN+FP) |
|---|---|---|---|---|---|---|
| default 0.5 | 0.500 | 0.543 | 0.454 | 1,844 | 2,637 | 11,857 |
| F1-max | 0.517 | 0.513 | 0.476 | 1,966 | 2,274 | 12,104 |
| cost FN:FP = 5:1 | 0.420 | **0.711** | 0.347 | **1,166** | 5,402 | **11,232** |

Khi FN đắt gấp 5 lần FP, ngưỡng tối ưu hạ xuống 0.42 → recall tăng 0.51 → **0.71** (bắt thêm
~800 đơn rủi ro, giảm FN) với tổng chi phí thấp nhất. Đây là **tham số vận hành**: chọn tỷ lệ
chi phí theo doanh nghiệp (ngưỡng cao hơn nếu cảnh báo nhầm tốn kém).

**2. SHAP — feature nào đẩy rủi ro.** Dùng TreeSHAP gốc của XGBoost (`pred_contribs`, không cần
thư viện `shap`). Top feature theo mean|SHAP|:

| Feature | mean&#124;SHAP&#124; |
|---|---|
| delivery_delay_days | 0.257 |
| delivery_days | 0.206 |
| item_count | 0.165 |
| estimate_buffer_days | 0.073 |
| handover_days | 0.046 |

Rủi ro "không hài lòng" **bị chi phối bởi nhóm feature giao hàng** — giao trễ/lâu hơn, buffer
kỳ vọng hẹp → xác suất review thấp tăng. Đây là **đòn bẩy can thiệp được** (cải thiện tốc độ
giao + đặt kỳ vọng giao hàng sát thực tế sẽ giảm tỷ lệ không hài lòng). Nhất quán trực giác
logistics, củng cố độ tin cậy model. (SHAP phản ánh tương quan model học, không khẳng định nhân quả.)

## Reproducibility

Optuna seed=42 cố định, nhưng RF/XGB với `n_jobs=-1` cho chênh lệch floating-point
nhỏ giữa các lần chạy (thứ tự reduction đa luồng). Với reduced feature set, cần rerun
notebook 04 để xác nhận lại F1-macro, F1 nhị phân và ROC-AUC nhị phân. Model B
(KMeans) `random_state=42` + `n_init=10` → ổn định giữa các lần chạy.

## Đề xuất cải thiện tiếp

**Model A — dự đoán "không hài lòng"** (chẩn đoán cho thấy bias-limited, không overfit
→ ưu tiên thêm tín hiệu hơn là regularize thêm):

- Thêm feature mức seller (rating lịch sử, tỷ lệ đơn trễ của seller) — cần aggregation
  phức tạp hơn, cẩn thận leakage thời gian (chỉ dùng dữ liệu *trước* thời điểm đơn).
- Calibrate xác suất (Platt/isotonic) nếu cần dùng probability trực tiếp để xếp hạng rủi ro.
- Thử oversampling (SMOTE) cho lớp thiểu số thay vì chỉ class_weight.
- Vì 5-class chạm trần do bias (train≈test≈0.32), không tune thêm 5-class nữa; nếu vẫn
  cần đầu ra nhiều mức, thử **ordinal model** (coi 1★<...<5★ có thứ tự) thay vì phân loại
  rời rạc — khai thác cấu trúc thứ hạng mà F1-macro hiện bỏ qua.

> Đã làm: chọn ngưỡng theo chi phí kinh doanh + SHAP diễn giải — xem mục "Cải thiện
> Model A" ở dưới.

**Model B — phân cụm khách hàng:**

- Thử thuật toán khác (GMM, DBSCAN) cho cụm không hình cầu; so sánh độ ổn định cụm.

> Đã làm: log-transform RFM + validate (silhouette/Davies-Bouldin) + gắn cluster với
> hành động — xem mục "Cải thiện Model B" ở trên (`notebooks/08_clustering_improve.ipynb`).

**Vận hành (chuẩn bị Phase 6):**

- Thêm unit test cho `src/` (features/evaluate/diagnostics) để refactor an toàn.
- Theo dõi **data drift** + lịch retrain định kỳ khi đưa model vào dashboard/production.

## Artifacts

- `sql/08_model_features.sql` — view `Model_Features` (feature pool); `src/features.py` — reduced feature set 16 cột; `sql/07_views/rfm_aggregation.sql` — RFM gốc cho Model B
- `src/{extract,features,train_model,evaluate,predict,segment,diagnostics,interpret}.py` — pipeline ML tách module (notebook gọi vào đây)
- `src/clean.py` — chạy lớp làm sạch SQL (sql/01–06) bằng 1 lệnh; `serve/{api,streamlit_demo}.py` — FastAPI + demo predict
- `notebooks/04_modeling_review_score.ipynb` — orchestrator Model A (2 biến thể)
- `notebooks/05_clustering_kmeans.ipynb` — orchestrator Model B (KMeans + elbow + 3D scatter)
- `notebooks/06_overfit_underfit_check.ipynb` — chẩn đoán overfit/underfit Model A (gap + learning curve)
- `notebooks/07_model_a_interpretability.ipynb` — ngưỡng theo chi phí + SHAP (diễn giải Model A)
- `notebooks/08_clustering_improve.ipynb` — cải thiện Model B (log-transform + validate + action)
- `models/review_score_model.pkl` — RandomForest 5-class (không commit, xem `.gitignore`)
- `models/dissatisfaction_model.pkl` — XGBoost nhị phân + threshold (không commit)
- `models/kmeans_model.pkl` — KMeans K=4 raw (pipeline gồm scaler, không commit)
- `models/kmeans_log_model.pkl` — KMeans K=4 bản cải thiện (log1p + scaler, không commit)
