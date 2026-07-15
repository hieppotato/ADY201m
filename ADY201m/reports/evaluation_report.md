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

- Nguồn: view `Model_Features` — 95,746 đơn hàng (1 dòng/đơn, không fan-out).
- Phân phối review_score: 1★=9.8% · 2★=3.0% · 3★=8.3% · 4★=19.7% · 5★=59.2%
  (lệch nặng về 5★). Gộp nhị phân: "không hài lòng" (1-3★) = **21.1%**.
- Split 80/20 stratified, `random_state=42` → train 76,596 / test 19,150.

Feature (22 cột — đã tỉa theo permutation importance, KHÔNG có review text):

- **Logistics/thời gian:** `delivery_days, delivery_delay_days, approval_hours,
  handover_days, estimated_delivery_days`
- **Giá/thanh toán:** `price, freight_value, freight_ratio, price_per_item,
  payment_installments, payment_type`
- **Sản phẩm:** `item_count, seller_count, avg_photos_qty, avg_description_length,
  avg_product_weight_g, avg_product_volume_cm3, product_category`
- **Khác:** `customer_state, seller_state, same_state, order_month`

So với phiên bản đầu (13 feature), đã enrich thêm timestamp đơn hàng và thuộc tính
sản phẩm. Numeric branch có `SimpleImputer(median)` (vài feature mới có NULL < 1.4%).

**Tỉa feature (2026-07-14).** Sau khi enrich lên 28 cột, rà lại bằng **permutation
importance** trên model A2 và bỏ **6 cột trùng lặp/không đóng góp** → còn **22 cột**:
`delivered_late` (perm-imp ≈ 0, chỉ là bản nhị phân thô của `delivery_delay_days`),
`estimate_buffer_days` / `payment_to_price_ratio` / `total_payment_value` (trùng |r|≈1
với `delivery_delay_days` / `freight_ratio` / `price`), `payment_count` (perm-imp âm),
`has_voucher` (~0). CV PR-AUC **không đổi** (0.5112 → 0.5107, trong nhiễu) → đây là
housekeeping (gọn hơn + SHAP sạch hơn), không phải đòn bẩy accuracy. Chọn theo tương
quan Pearson đã bị loại trừ: giữ chỉ cột |r| mạnh làm PR-AUC tụt còn ~0.45 vì bỏ nhầm
`item_count` (perm-imp #2) + toàn bộ categorical.

> **Nguồn số liệu (lần chạy 2026-07-15).** Trừ 2 bảng CV-tuning (có ghi chú riêng), **mọi
> con số trong report này đến từ MỘT lần chạy thống nhất**: cùng 22 cột, cùng split, cùng
> `models/*.pkl`, sau khi fix tie-break dedup review (xem "Tái lập & tie-break"). Bản trước
> trộn số của nhiều lần chạy khác nhau (28 cột / 22 cột, split cũ / mới) nên tự mâu thuẫn.

**Khung quyết định hậu-tương-quan (bỏ / giữ / giảm chiều).** (1) **Bỏ** khi 2+ feature
|r|≈0.9–1.0 (trùng thông tin) — giữ 1, vì đa cộng tuyến làm hệ số tuyến tính bất ổn +
chia loãng SHAP. (2) **Giữ** khi |r| với target thấp nhưng importance cao (tín hiệu phi
tuyến — vd `item_count`) — *không bao giờ bỏ chỉ vì |r| thấp*; với model **cây**, cặp
tương quan vừa (0.8–0.9) cũng giữ được vì cây miễn nhiễm đa cộng tuyến. (3) **Giảm chiều
(PCA)** chỉ khi *nhiều* feature tương quan chằng chịt + dùng model tuyến tính/khoảng cách,
chấp nhận mất diễn giải — dự án này **không** dùng (chỉ 22 cột, model cây, ưu tiên SHAP
theo feature gốc). Bảng chi tiết + ví dụ ở `notebooks/01_EDA.ipynb` (cell sau heatmap).

### Phạm vi áp dụng & giới hạn (công bố rõ)

`Model_Features` INNER JOIN `Cleaned_Orders` (chỉ đơn **delivered**) + `Cleaned_Order_Reviews`
(chỉ đơn **có review**), nên cần nói thẳng 3 giới hạn — không phải leakage, nhưng interviewer sẽ hỏi:

1. **Thời điểm dự đoán là SAU khi giao, không phải từ lúc đặt.** Feature mạnh nhất
   (`delivery_days`, `delivery_delay_days`) chỉ biết *sau* khi giao xong. Vậy "dự báo TRƯỚC
   khi khách review" = **cửa sổ hẹp giữa lúc giao xong và lúc khách viết review**, chứ không
   phải cảnh báo sớm từ lúc đặt hàng.
2. **Đơn hủy / không giao bị loại** khỏi cả train lẫn phạm vi dự đoán — mà đây lại là nhóm
   nhiều khả năng bất mãn nhất. Muốn cảnh báo sớm thật thì cần model riêng chỉ dùng feature
   known-at-order-time (`estimated_delivery_days`, giá, seller, category…), bỏ `delivery_days`.
3. **Selection bias nhẹ:** chỉ train trên đơn có review (~99% đơn có review nên tác động nhỏ,
   nhưng vẫn nêu ra).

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
| **XGBoost** | **0.3031** |
| RandomForest | 0.3002 |
| LogisticRegression | 0.2784 |

> *CV ở bảng này từ lần tune Optuna **trước** fix tie-break. Model được fit lại trên split
> mới bằng **đúng** params đã tune (không tune lại) — 14/95,746 nhãn đổi (0.015%) nằm dưới
> ngưỡng nhiễu, không đổi thứ hạng model. Xem "Tái lập & tie-break".*

**Model chọn: XGBoost.** Kết quả test:

| Metric | Giá trị |
|---|---|
| Accuracy | 0.471 |
| F1-macro | 0.302 |
| AUC-OvR (macro) | 0.628 |

Per-class F1: 1★=0.44 · 2★=0.05 · 3★=0.14 · 4★=0.23 · 5★=0.64

**Acceptance (F1-macro > 0.35): KHÔNG ĐẠT (0.302).** F1-macro gần như không đổi giữa các
cấu hình feature/model: macro-average coi 5 lớp ngang nhau, mà 2★/3★ quá hiếm và feature
giao dịch không bắt được nguyên nhân thật của điểm trung bình. CV ≈ test → là trần của
bài toán 5-class, không phải lỗi tuning. (RandomForest và XGBoost chênh < 0.005 CV
F1-macro nên model thắng có thể đổi giữa các lần chạy; cả hai đều dưới trần.)

---

## A2 — Nhị phân "không hài lòng" (deliverable chính) — ✅ ĐẠT

Target: `negative = review_score ≤ 3`. Scoring tuning = PR-AUC (`average_precision`,
phù hợp dữ liệu lệch). Threshold quyết định chọn bằng cách tối đa F1 trên out-of-fold
proba của train (**0.517**), không đụng test set.

| Model | CV PR-AUC |
|---|---|
| **XGBoost** | **0.5150** |
| RandomForest | 0.5126 |
| LogisticRegression | 0.4718 |

> *CV ở bảng này từ lần tune Optuna **trước** fix tie-break (xem ghi chú ở A1).*

**Model chọn: XGBoost.** Kết quả test:

| Metric | Giá trị | Ngưỡng | Kết quả |
|---|---|---|---|
| ROC-AUC | **0.719** | ≥ 0.70 | ✅ ĐẠT |
| F1 (lớp "không hài lòng") | **0.465** | ≥ 0.45 | ✅ ĐẠT |
| PR-AUC | 0.523 | baseline ≈ 0.21 | ~2.5× baseline |
| Accuracy | 0.768 | — | — |

```
                       precision    recall  f1-score   support
      hài lòng (4-5★)       0.86      0.85      0.85     15117
không hài lòng (1-3★)       0.45      0.48      0.47      4033
             accuracy                           0.77     19150
            macro avg       0.66      0.66      0.66     19150
```

Confusion matrix `[[TN FP],[FN TP]]`: `[[12782, 2335], [2103, 1930]]` — bắt được
1,930/4,033 ≈ 48% đơn sẽ bị review thấp tại threshold tối đa F1. Hạ threshold sẽ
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

> **Rule-based (NTILE) vs KMeans — "phân khúc có đúng không?"** Phân khúc NTILE ở Phase 3
> là **luật chia phân vị theo (R,F)** (business heuristic để gắn nhãn/hành động), *không*
> phải cụm compact — nên trên scatter Recency×Monetary trông "lẫn" (M không nằm trong luật;
> thêm ~97% khách Olist mua 1 lần → F yếu). Định lượng: silhouette rule-based ≈ **−0.05**.
> Phân khúc **đáng tin về thống kê** chính là **KMeans** ở đây: silhouette **0.49**, DB 0.68,
> K=4 xác nhận bằng Elbow + validate — cao hơn hẳn. Xem phân tích trực quan ở `notebooks/01_EDA.ipynb`
> (Chart 6a R-score×F-score tách rõ vs 6b R×M "lẫn").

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

**1. Train-vs-test gap** (cùng tập train/test 76,596 / 19,150):

| Bài toán (metric) | train | test | gap | Kết luận |
|---|---|---|---|---|
| 5-class F1-macro (XGBoost) | 0.515 | 0.302 | 0.214 (41%) | **OVERFIT** — model nhớ train (0.52) hơn hẳn test (0.30) |
| Nhị phân ROC-AUC (XGBoost) | 0.760 | 0.719 | 0.041 (5%) | **Tổng quát hoá tốt** — gap nhỏ, train ≈ test |

**Deliverable A2 (nhị phân) tổng quát tốt** (gap 5% — không overfit). Còn **5-class XGBoost
overfit rõ** (train 0.52 vs test 0.30): split ổn định **lộ ra** điều mà bản split-lệch trước
che mất (bản cũ tưởng train≈test≈0.35). Lưu ý: CV out-of-fold (0.303) ≈ test (0.302) → **chọn
hyperparam bằng CV vẫn trung thực** (không lạc quan hoá), nhưng model cuối có **variance cao**.
Vì test ceiling ~0.30 vẫn **dưới 0.35**, 5-class không đạt acceptance dù regularize thêm — và
đây là bài toán phụ; A2 mới là deliverable (đạt + tổng quát tốt).

**2. Learning curve** (train vs CV theo kích thước tập huấn luyện, mẫu 20k):

- 5-class: **bỏ qua** — model thắng là XGBoost, `learning_curve_data` chỉ hỗ trợ model
  nhãn-thẳng (RF/LogReg); XGBoost 5-class cần nhãn 0-index + sample_weight. Dùng gap-report ở trên.
- Nhị phân: train cuối **0.854** / CV cuối **0.711** (gap 0.143) — CV bão hoà quanh 0.71 ≈ test
  ROC-AUC (bảng gap) → **hội tụ, tổng quát ổn định** ở quy mô thật.

**Kỹ thuật đã dùng để chống overfit/underfit:**

- *Chống overfit:* cross-validation 5-fold khi tune (chọn theo điểm validation),
  giới hạn độ phức tạp (`max_depth`, `min_samples_leaf`), regularization (LogReg `C`,
  XGBoost `subsample`/`colsample_bytree` < 1), holdout test 20% chỉ chạm 1 lần, loại
  data leakage (bỏ review text → tránh overfit ảo).
- *Chống underfit:* enrich feature (timestamp/sản phẩm/thanh toán + feature tỷ lệ),
  dùng model phi tuyến đủ năng lực (RF/XGBoost), xử lý imbalance
  (`class_weight`/`scale_pos_weight` để không "lười" đoán lớp đa số), và reframe
  5-class → nhị phân khi 5-class chạm trần.

## Temporal validation (time-based split) — công bố trung thực

Random split để model "thấy" cả giai đoạn tương lai trong train → **lạc quan** cho vận hành.
Kiểm tra bằng **time-based split**: 80% đơn SỚM nhất (2016-10-03 → 2018-05-27) làm train, 20%
đơn MUỘN nhất (2018-05-27 → 2018-08-29) làm test; logic ở
`notebooks/06_overfit_underfit_check.ipynb`.

> **Đọc bảng cho đúng:** cả 2 hàng dùng **XGBoost cấu hình CỐ ĐỊNH, không tune**
> (`n_estimators=200, max_depth=5, lr=0.1, subsample=0.8, colsample=0.8`), cùng 22 cột — **cố ý**,
> để Δ chỉ phản ánh ảnh hưởng của **split** chứ không lẫn ảnh hưởng của tuning. Vì vậy hàng
> "Random" ở đây (0.717) **không phải** model A2 đã tune ở mục trên (0.719) — hai con số khác
> model, đừng đối chiếu trực tiếp. Cái đáng đọc là **Δ**.

| Split | ROC-AUC | PR-AUC | F1@0.5 |
|---|---|---|---|
| Random (cùng cách chia với nb04) | 0.717 | 0.521 | 0.465 |
| **Temporal (forward — sát vận hành)** | **0.670** | **0.368** | **0.352** |
| Δ (temporal − random) | −0.046 | −0.153 | −0.113 |

**Đọc kết quả:** dưới split theo thời gian model **suy giảm rõ** (ROC 0.72→0.67, PR-AUC
0.52→0.37) do **dịch chuyển phân phối theo thời gian** (mùa vụ + cơ cấu seller/logistics đổi
giữa 2016–2018). → Con số random-split là **lạc quan** cho deploy; ước lượng "forward" trung
thực hơn là **~0.67 ROC-AUC**. Model vẫn trên baseline (0.5) và dùng được để xếp hạng rủi ro,
nhưng đưa vào production phải (a) báo cáo theo temporal, (b) **retrain định kỳ** chống drift.
Đây là giới hạn cần nói thẳng thay vì chỉ khoe số random.

## Cải thiện Model A: diễn giải (SHAP) + ngưỡng theo chi phí

Hai cải thiện **vận hành** cho model nhị phân (logic ở `src/evaluate.py` + `src/interpret.py`,
orchestrate ở `notebooks/07_model_a_interpretability.ipynb`). Không nhằm tăng AUC (model đã
tổng quát tốt — xem chẩn đoán trên) mà tăng tính **dùng được** và **diễn giải**.

**1. Ngưỡng theo chi phí kinh doanh.** Ngưỡng F1-max (0.517) cân bằng precision/recall, nhưng
nếu bỏ sót 1 khách không hài lòng (FN) đắt hơn 1 cảnh báo nhầm (FP), nên hạ ngưỡng. Chọn ngưỡng
tối thiểu kỳ vọng chi phí trên OOF train, đánh giá trên test:

| Tiêu chí | Ngưỡng | Recall | Precision | FN | FP | Chi phí (5·FN+FP) |
|---|---|---|---|---|---|---|
| default 0.5 | 0.500 | 0.505 | 0.430 | 1,998 | 2,700 | 12,690 |
| F1-max | 0.517 | 0.479 | 0.453 | 2,103 | 2,335 | 12,850 |
| cost FN:FP = 5:1 | 0.415 | **0.673** | 0.328 | **1,318** | 5,569 | **12,159** |

Khi FN đắt gấp 5 lần FP, ngưỡng tối ưu hạ xuống 0.42 → recall tăng từ ~0.48 → **0.67** (bắt thêm
~780 đơn rủi ro, giảm FN) với tổng chi phí thấp nhất. Đây là **tham số vận hành**: chọn tỷ lệ
chi phí theo doanh nghiệp (ngưỡng cao hơn nếu cảnh báo nhầm tốn kém).

**2. SHAP — feature nào đẩy rủi ro.** Dùng TreeSHAP gốc của XGBoost (`pred_contribs`, không cần
thư viện `shap`). Top feature theo mean|SHAP| (mẫu 3,000 đơn từ test, `random_state=42` — khớp
notebook 07):

| Feature | mean&#124;SHAP&#124; |
|---|---|
| delivery_delay_days | 0.300 |
| delivery_days | 0.250 |
| item_count | 0.146 |
| handover_days | 0.046 |
| avg_product_volume_cm3 | 0.037 |

> *`estimate_buffer_days` (top-4 ở bản 28 cột) đã bị tỉa vì trùng |r|≈1 với `delivery_delay_days`
> — tín hiệu của nó gộp vào feature #1. Kết luận không đổi: nhóm giao hàng chi phối rủi ro.*

Rủi ro "không hài lòng" **bị chi phối bởi nhóm feature giao hàng** — giao trễ/lâu hơn, buffer
kỳ vọng hẹp → xác suất review thấp tăng. Đây là **đòn bẩy can thiệp được** (cải thiện tốc độ
giao + đặt kỳ vọng giao hàng sát thực tế sẽ giảm tỷ lệ không hài lòng). Nhất quán trực giác
logistics, củng cố độ tin cậy model. (SHAP phản ánh tương quan model học, không khẳng định nhân quả.)

## Kiểm tra công bằng (Model Fairness) — theo `customer_state`

Model có phục vụ đều các nhóm khách không, hay bỏ sót nhóm này nhiều hơn nhóm khác? Logic ở
`src/evaluate.py::slice_report` (tách metric theo nhóm bất kỳ — dùng chung cho fairness và
error analysis). Đo trên test, ngưỡng F1-max (0.517), chỉ lấy bang có **n ≥ 200** (recall trên
vài chục mẫu là nhiễu). 12/27 bang đủ mẫu.

| Bang | n | tỷ lệ thật | **recall** | precision | PR-AUC |
|---|---|---|---|---|---|
| PR | 1,003 | 0.168 | **0.349** | 0.353 | 0.413 |
| **SP** | **8,069** | 0.183 | **0.374** | 0.406 | 0.419 |
| MG | 2,251 | 0.213 | 0.445 | 0.467 | 0.504 |
| DF | 408 | 0.206 | 0.464 | 0.448 | 0.473 |
| RS | 1,095 | 0.203 | 0.509 | 0.441 | 0.518 |
| GO | 382 | 0.215 | 0.537 | 0.373 | 0.508 |
| CE | 254 | 0.287 | 0.562 | 0.414 | 0.668 |
| ES | 390 | 0.246 | 0.562 | 0.551 | 0.625 |
| BA | 621 | 0.254 | 0.589 | 0.445 | 0.549 |
| SC | 691 | 0.224 | 0.594 | 0.467 | 0.628 |
| RJ | 2,385 | 0.273 | 0.606 | 0.531 | 0.661 |
| PE | 339 | 0.236 | **0.612** | 0.605 | 0.694 |

**Model KHÔNG công bằng giữa các bang — chênh lệch recall 0.35 → 0.61 (spread 0.26).**
Nghiêm trọng vì nhóm bị phục vụ tệ nhất lại là **SP — bang lớn nhất, 42% test set**: model bỏ
sót **63%** khách không hài lòng ở São Paulo, trong khi ở PE/RJ chỉ bỏ sót ~39%.

**Cơ chế** (đọc kèm bảng flag rate — tỷ lệ đơn bị cảnh báo so với tỷ lệ không hài lòng thật):

| Bang | flag rate | tỷ lệ thật | chênh |
|---|---|---|---|
| SP | 0.169 | 0.183 | **−0.014** (cảnh báo thiếu) |
| PR | 0.167 | 0.168 | −0.002 |
| MG | 0.203 | 0.213 | −0.010 |
| SC | 0.285 | 0.224 | +0.061 |
| BA | 0.337 | 0.254 | **+0.082** |
| GO | 0.309 | 0.215 | **+0.094** |
| CE | 0.390 | 0.287 | **+0.102** (cảnh báo thừa) |

Model dùng feature giao hàng (`delivery_days`, `delivery_delay_days` — top-2 SHAP) làm tín hiệu
chính, mà thời gian giao **tương quan mạnh với địa lý**: bang xa trung tâm (CE, BA, GO ở Đông
Bắc/Trung Tây) giao lâu hơn → model **mặc định coi là rủi ro cao**, cảnh báo thừa ~10 điểm %.
Ngược lại SP (gần kho/seller, giao nhanh) bị coi là an toàn → **bỏ sót phần lớn khách SP thật sự
không hài lòng vì lý do KHÔNG phải giao hàng** (chất lượng sản phẩm, mô tả sai...) — thứ mà
feature set hiện tại gần như không bắt được.

**Hệ quả vận hành:** nếu CSKH dùng model để phân bổ nguồn lực, ngân sách sẽ **dồn về các bang xa
và bỏ rơi thị trường lớn nhất**. Đây là **bias theo địa lý**, không phải lỗi ngẫu nhiên.

**Hướng xử lý** (chưa làm — nêu để trung thực): (a) đặt **ngưỡng riêng theo bang** để cân bằng
recall thay vì 1 ngưỡng chung; (b) thêm feature phi-logistics (lịch sử seller, tín hiệu chất
lượng sản phẩm) để model có gì khác ngoài thời gian giao mà học; (c) báo cáo metric **theo bang**
mặc định, không chỉ số tổng — số tổng (recall 0.48) che mất chênh lệch 0.26 này.

## Tái lập & tie-break (bug đã tìm và fix, 2026-07-15)

Hai lỗi **cùng một bản chất**: SQL Server không cam kết thứ tự nếu ta không chỉ định đủ.

1. **Thiếu `ORDER BY order_id`** khi đọc `Model_Features` (`src/extract.py`) → thứ tự dòng đổi
   theo query plan → `train_test_split(random_state=42)` ra split KHÁC nhau giữa nb04 và nb06/07
   → "test" lẫn train. *(đã fix trước đó)*
2. **Thiếu tie-break khi dedup review** (`sql/06`): `ROW_NUMBER() ... ORDER BY review_creation_date
   DESC` — mà cột này chỉ có độ phân giải **NGÀY**. Đo thực tế trên dữ liệu:

   | Kiểm tra | Số order |
   |---|---|
   | có > 1 review | 547 |
   | có ≥2 review **trùng ngày** (→ hoà, không tất định) | 157 |
   | hoà ngày **và** `review_score` khác nhau (→ nhãn lật được) | **31** |

   → **`review_score` — NHÃN của Model A — có thể đổi giữa 2 lần chạy mà không ai biết.**
   Fix: `ORDER BY review_creation_date DESC, review_answer_timestamp DESC, review_id`
   (`review_id` unique → thứ tự **toàn phần**, tất định theo cấu trúc).

**Bài học quan trọng nhất — đổi nhãn làm VỠ split, dù chỉ 1 dòng.** Fix trên chỉ đổi **14/95,746
nhãn (0.015%)**, nhưng vì `train_test_split(stratify=y)` **phụ thuộc vào nhãn**, phân hoạch bị
xáo lại hoàn toàn: test mới chỉ **giao 64.9%** với test cũ — tức **35% "test" mới nằm trong train
cũ**. Đánh giá `.pkl` cũ trên split mới cho ROC-AUC **0.738** — cao hơn số thật 0.719 chỉ vì
**leakage**. Vì vậy Model A đã được **fit lại** trên split mới (dùng đúng params Optuna đã tune;
không tune lại vì 0.015% nhãn nằm dưới ngưỡng nhiễu — xem ghi chú bảng CV ở A1/A2).

> Suy ra: **bất kỳ thay đổi nào chạm tới nhãn đều làm `.pkl` cũ mất hiệu lực** — không phải vì
> model sai, mà vì split không còn tái lập được. Cách chặn triệt để là split theo khoá ổn định
> (vd `hash(order_id) % 100 < 20`) thay vì `stratify=y`; dự án giữ `stratify` (chuẩn sách giáo
> khoa, đảm bảo tỷ lệ lớp) và chấp nhận ràng buộc: **đổi nhãn ⇒ phải chạy lại 04→06→07**.

## Reproducibility

Optuna seed=42 cố định, nhưng RF/XGB với `n_jobs=-1` cho chênh lệch floating-point
nhỏ giữa các lần chạy (thứ tự reduction đa luồng): F1-macro 5-class dao động
~0.30-0.31 (model thắng có thể đổi RF↔XGBoost, chênh < 0.005), F1(nhị phân) ~0.46,
ROC-AUC nhị phân ~0.72. Không đổi kết luận (A2 đạt cả 2 ngưỡng). Model B (KMeans)
`random_state=42` + `n_init=10` → ổn định giữa các lần chạy. Tầng SQL: xem "Tái lập
& tie-break" ở trên (thứ tự dòng + dedup nhãn đều đã ép tất định).

## Đề xuất cải thiện tiếp

**Model A — dự đoán "không hài lòng"** (A2 nhị phân **tổng quát tốt**, gap train-test ~5%;
ưu tiên **xử lý bias theo bang** + thêm tín hiệu + chống drift theo thời gian):

- **Xử lý bias địa lý (ưu tiên cao nhất)** — recall chênh 0.35 (PR/SP) → 0.61 (PE), model cảnh
  báo thừa ở bang xa và bỏ sót 63% khách SP. Hướng: ngưỡng riêng theo bang + feature phi-logistics.
  Xem mục "Kiểm tra công bằng".
- **Retrain định kỳ chống drift** — temporal split cho thấy ROC-AUC tụt 0.72 → 0.67 theo thời
  gian; đưa production cần lịch retrain + giám sát data drift.
- Thêm feature mức seller (rating lịch sử, tỷ lệ đơn trễ của seller) — cần aggregation
  phức tạp hơn, cẩn thận leakage thời gian (chỉ dùng dữ liệu *trước* thời điểm đơn).
- Calibrate xác suất (Platt/isotonic) nếu cần dùng probability trực tiếp để xếp hạng rủi ro —
  đáng lưu ý vì `scale_pos_weight` làm **méo xác suất** một cách có hệ thống, nên
  `dissatisfaction_proba` do API trả về nên đọc là **điểm xếp hạng**, không phải xác suất thật.
- Thử oversampling (SMOTE) cho lớp thiểu số thay vì chỉ class_weight.
- 5-class (XGBoost) **overfit** (train 0.52 vs test 0.30) nhưng test ceiling ~0.30 vẫn dưới
  0.35 → regularize mạnh hơn thu hẹp gap nhưng khó vượt trần; nếu vẫn cần đầu ra nhiều mức, thử
  **ordinal model** (coi 1★<...<5★ có thứ tự) thay vì phân loại rời rạc — khai thác cấu trúc
  thứ hạng mà F1-macro hiện bỏ qua.

> Đã làm: chọn ngưỡng theo chi phí kinh doanh + SHAP diễn giải (mục "Cải thiện Model A");
> kiểm tra công bằng theo bang (mục "Kiểm tra công bằng"); ép tất định tầng SQL (mục "Tái lập
> & tie-break"); unit test cho `src/` (`tests/`, 21 test).

**Model B — phân cụm khách hàng:**

- Thử thuật toán khác (GMM, DBSCAN) cho cụm không hình cầu; so sánh độ ổn định cụm.

> Đã làm: log-transform RFM + validate (silhouette/Davies-Bouldin) + gắn cluster với
> hành động — xem mục "Cải thiện Model B" ở trên (`notebooks/08_clustering_improve.ipynb`).

**Vận hành (chuẩn bị Phase 6):**

- Theo dõi **data drift** + lịch retrain định kỳ khi đưa model vào dashboard/production.
- Báo cáo metric **theo bang** mặc định (không chỉ số tổng) — xem "Kiểm tra công bằng".

## Artifacts

- `sql/08_model_features.sql` — view `Model_Features` (đã enrich); `sql/07_views/rfm_aggregation.sql` — RFM gốc cho Model B
- `src/{extract,features,train_model,evaluate,predict,segment,diagnostics,interpret}.py` — pipeline ML tách module (notebook gọi vào đây)
- `src/evaluate.py::slice_report` — tách metric theo nhóm (fairness + error analysis)
- `src/clean.py` — chạy lớp làm sạch SQL (sql/01–06) bằng 1 lệnh; `server/{api,streamlit_demo}.py` — FastAPI + demo predict
- `tests/` — 21 unit test cho `src/` (features/evaluate/diagnostics/predict), chạy không cần SQL Server
- `notebooks/04_modeling_review_score.ipynb` — orchestrator Model A (2 biến thể)
- `notebooks/05_clustering_kmeans.ipynb` — orchestrator Model B (KMeans + elbow + 3D scatter)
- `notebooks/06_overfit_underfit_check.ipynb` — chẩn đoán overfit/underfit Model A (gap + learning curve)
- `notebooks/07_model_a_interpretability.ipynb` — ngưỡng theo chi phí + SHAP (diễn giải Model A)
- `notebooks/08_clustering_improve.ipynb` — cải thiện Model B (log-transform + validate + action)
- `models/review_score_model.pkl` — XGBoost 5-class (không commit, xem `.gitignore`)
- `models/dissatisfaction_model.pkl` — XGBoost nhị phân + threshold (không commit)
- `models/kmeans_model.pkl` — KMeans K=4 raw (pipeline gồm scaler, không commit)
- `models/kmeans_log_model.pkl` — KMeans K=4 bản cải thiện (log1p + scaler, không commit)
