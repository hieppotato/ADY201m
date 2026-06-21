# Evaluation Report — Model A: Review Score Prediction

> Phase 5, Model A. Số liệu trong báo cáo này là kết quả thật từ
> `notebooks/04_modeling_review_score.ipynb` chạy trên `Model_Features`
> view (SQL Server, `ADY201m_Project_AI2012`), không phải số mẫu.

## Quyết định data leakage

`review_comment_message`/`review_comment_title` bị loại khỏi feature set.
Hai cột này được khách viết CÙNG LÚC với lúc chấm `review_score` — sentiment
của text gần như paraphrase lại điểm số, nên đưa vào model sẽ làm offline
metric tăng ảo, nhưng model tạo ra sẽ KHÔNG dùng được cho mục tiêu thật của
report: *"dự báo sự không hài lòng của khách hàng TRƯỚC KHI nó xảy ra"* —
tại thời điểm cần dự đoán (ngay sau khi giao hàng), review text chưa tồn
tại. Xem chi tiết:
`docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md`.

## Dữ liệu

- Nguồn: view `Model_Features` — 95,746 đơn hàng, 0 NULL ở mọi cột.
- Phân phối class (review_score): 1★=9,341 (9.8%) · 2★=2,915 (3.0%) ·
  3★=7,907 (8.3%) · 4★=18,882 (19.7%) · 5★=56,701 (59.2%) — lệch nặng về 5★.
- Split: 80/20 stratified theo review_score, `random_state=42` →
  train 76,596 / test 19,150 (tỷ lệ class giống nhau giữa 2 tập, đã verify).

## Feature set (đã loại bỏ leakage, xem spec để biết lý do từng feature)

Numeric: `delivery_days, delivery_delay_days, price, freight_value,
freight_ratio, item_count, seller_count, payment_installments`
Categorical (OneHotEncoder): `payment_type, customer_state, seller_state,
product_category, order_month, same_state`

## Hyperparameter tuning (Optuna, TPE sampler, 30 trials/model, 5-fold StratifiedKFold CV, scoring=F1-macro)

| Model | Best CV F1-macro | Best params |
|---|---|---|
| RandomForest | 0.2998 | `n_estimators=126, max_depth=17, min_samples_leaf=8` |
| **XGBoost** | **0.3034** | `n_estimators=190, max_depth=8, learning_rate=0.0237, subsample=0.514, colsample_bytree=0.758` |
| LogisticRegression | 0.2779 | `C=0.00308, penalty='l2'` |

Cả 3 model dùng xử lý mất cân bằng class: RandomForest/LogisticRegression
`class_weight='balanced'`, XGBoost dùng `sample_weight` nghịch đảo tần suất
class (XGBoost không có `class_weight` built-in).

**Model được chọn: XGBoost** (CV F1-macro cao nhất).

## Kết quả trên test set (20%, chưa từng thấy lúc tuning)

| Metric | Giá trị |
|---|---|
| Accuracy | 0.4653 |
| **F1-macro** | **0.3062** |
| AUC-OvR (macro) | 0.6287 |

Per-class F1: 1★=0.446 · 2★=0.070 · 3★=0.135 · 4★=0.248 · 5★=0.631

```
              precision    recall  f1-score   support
           1       0.39      0.52      0.45      1868
           2       0.07      0.07      0.07       583
           3       0.12      0.15      0.14      1581
           4       0.23      0.27      0.25      3777
           5       0.68      0.59      0.63     11341
    accuracy                           0.47     19150
   macro avg       0.30      0.32      0.31     19150
weighted avg       0.50      0.47      0.48     19150
```

## Acceptance Criterion

Report yêu cầu **F1-macro > 0.35** trên test set. Kết quả thật: **0.3062 —
KHÔNG ĐẠT.**

CV F1-macro (0.3034) và test F1-macro (0.3062) gần nhau, không có dấu hiệu
overfit nghiêm trọng lúc tuning — đây là giới hạn thực tế của bài toán với
feature set này, không phải lỗi tuning/triển khai.

> **Lưu ý reproducibility:** số liệu trên là từ lần chạy lại toàn bộ
> notebook từ đầu (`jupyter nbconvert --execute`). Optuna dùng `seed=42`
> cố định, nhưng RandomForest/XGBoost với `n_jobs=-1` cho kết quả
> floating-point khác nhau nhỏ giữa các lần chạy (do thứ tự reduction đa
> luồng) — 1 lần chạy từng-task riêng lẻ trước đó ra F1-macro=0.3024,
> lần chạy full lại ra 0.3062. Chênh lệch ~0.004, không đổi kết luận.

## Phân tích — vì sao không đạt

1. **Class imbalance nặng:** 5★ chiếm 59.2% dữ liệu, 2★ chỉ 3.0%. Dù đã
   dùng `class_weight='balanced'`/`sample_weight`, model vẫn dự đoán tốt
   nhất ở 2 cực dễ phân biệt (1★, 5★) và yếu nhất ở các lớp giữa (2★, 3★,
   F1 chỉ 0.07-0.25) — đây là nguyên nhân chính kéo F1-macro xuống, vì
   macro-average coi 5 class ngang nhau, không theo tỷ lệ dữ liệu.
2. **Feature set không bắt được nguyên nhân thật của sự không hài lòng:**
   các feature hiện có (giao hàng, giá, thanh toán, logistics) là proxy
   gián tiếp cho trải nghiệm khách hàng — phần lớn lý do khách cho điểm
   thấp (sản phẩm lỗi, không đúng mô tả, dịch vụ seller...) không nằm
   trong dữ liệu giao dịch có sẵn, và việc loại review text (leakage) làm
   mất đi nguồn thông tin trực tiếp nhất, đổi lại để model có thể dùng
   được thực tế (dự đoán trước khi review tồn tại).
3. **Không phải lỗi tuning:** đã thử 3 thuật toán khác nhau (linear,
   tree-based, boosting), Optuna 30 trials/model, kết quả tương đối nhất
   quán (CV ≈ test) — cho thấy đây là giới hạn của bài toán/feature set,
   không phải do chưa tune đủ.

## Đề xuất cải thiện trong tương lai

- Thêm feature ở mức seller (rating lịch sử của seller, tỷ lệ đơn bị
  trễ của seller đó) — hiện chưa khai thác được vì cần thêm join/aggregation
  phức tạp hơn.
- Thử gộp 2★/3★ thành 1 nhóm "trung bình" (3-class: thấp/trung/cao) để
  giảm số lớp thiểu số cực nhỏ, đổi lại độ chi tiết của dự đoán.
- Thử ordinal classification (review_score có thứ tự 1-5, không phải
  category rời rạc) — nhiều nhóm khác bỏ qua điểm này.
- Thử SMOTE/oversampling cho 2★/3★ thay vì chỉ class_weight.

## Artifacts

- `sql/08_model_features.sql` — view `Model_Features`
- `notebooks/04_modeling_review_score.ipynb` — toàn bộ pipeline
- `models/review_score_model.pkl` — model XGBoost đã train (không commit
  vào git, xem `.gitignore` — chạy lại notebook để tự sinh ra)
