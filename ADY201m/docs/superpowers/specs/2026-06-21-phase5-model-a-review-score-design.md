# Phase 5 — Model A: Review Score Prediction — Design Spec

## Context (Bối cảnh)

Dự án: pipeline phân tích Olist Brazilian E-Commerce (`ADY201m_Project_AI2012`, SQL Server + Python/Streamlit). Các Phase 1-4 (ingestion, cleaning, analysis views, EDA) và một đợt cleanup Phase-3/4 đã hoàn thành và được verify. Spec này bao trùm nửa đầu của Phase 5 — **Model A: Review Score Prediction** — theo `docs/olist_pipeline_report.md` (dòng 331-367). Model B (KMeans clustering) là một phần việc tách riêng, làm sau, nằm ngoài phạm vi ở đây.

Nhóm được yêu cầu trình diễn **modeling nâng cao hơn** các nhóm khác trong môn học. Hai hướng cụ thể được chọn (thay vì SHAP explainability và ensemble/ordinal modeling): **feature engineering sâu hơn, không bị leakage** và **hyperparameter tuning bằng Optuna**.

## Goal (Mục tiêu)

Dự đoán `review_score` (1-5 sao) cho một đơn đã giao, chỉ dùng thông tin có sẵn **trước khi** khách để lại review (hiệu suất giao hàng, giá, thanh toán, độ phức tạp logistics, product category, mùa vụ) — loại trừ rõ ràng bản thân review text, vì nó sẽ leak label.

## Non-goals (Ngoài phạm vi)

- Model B / KMeans clustering (spec riêng, plan riêng).
- SHAP / explainability artifacts (không chọn làm hướng "nâng cao" lần này).
- Xây trang Streamlit "live prediction" (Phase 6 — ngoài phạm vi).
- Dùng `review_comment_message`/`review_comment_title` làm input cho model (xem mục Data Leakage).

## Data Leakage Decision: không dùng review-text features

`review_comment_message` được khách viết **cùng lúc** với khi họ chấm `review_score` — sentiment của nó về cơ bản là cách diễn đạt lại của label. Đưa nó vào sẽ thổi phồng metrics offline nhưng tạo ra một model không dùng được cho đúng mục đích của nó (dự đoán sự không hài lòng *trước khi* review tồn tại, ví dụ ngay sau khi giao hàng). **Quyết định: loại bỏ khỏi mọi feature set trong spec này.** Lý do này phải được ghi lại trong `reports/evaluation_report.md` để quá trình chấm/review thấy rằng đây là một trade-off có chủ đích, được hiểu rõ — không phải là sơ suất.

## Feature Set (đã validate trên live DB)

Nguồn: view mới `Model_Features` (1 dòng/đơn, target = `review_score`). Đã verify trực tiếp — **95,746 dòng, 95,746 `order_id` distinct (không bị fan-out), không có NULL ở bất kỳ cột nào.**

| Column | Type | Source | Notes |
|---|---|---|---|
| `order_id` | str | `Cleaned_Orders` | khóa join, không phải feature của model |
| `delivery_days` | int | `Cleaned_Orders.delivery_duration_days` | |
| `delivery_delay_days` | int | `Cleaned_Orders.delivery_delay_days` | âm/0 = đúng hẹn hoặc sớm, dương = trễ |
| `order_month` | int (1-12) | `MONTH(order_purchase_timestamp)` | seasonality (mùa vụ) |
| `price` | float | `SUM(Cleaned_Orders_Items.price)` mỗi đơn | tổng theo đơn, không phải per-item |
| `freight_value` | float | `SUM(Cleaned_Orders_Items.freight_value)` mỗi đơn | |
| `item_count` | int | `COUNT(*)` items mỗi đơn | |
| `seller_count` | int | `COUNT(DISTINCT seller_id)` mỗi đơn | độ phức tạp giỏ hàng nhiều seller |
| `payment_type` | str | dòng payment đầu tiên (`payment_sequential=1`) | categorical |
| `payment_installments` | int | dòng payment đầu tiên | |
| `customer_state` | str | `Cleaned_Customers` | categorical |
| `seller_state` | str | seller của item đầu tiên (`order_item_id=1`) | categorical |
| `product_category` | str | category (tiếng Anh) của item đầu tiên, `'unknown'` nếu chưa dịch được | categorical |
| `review_score` | int (1-5) | `Cleaned_Order_Reviews` (đã dedup) | **target** |

Tạo thêm trong Python (không phải SQL — feature dạng tỷ lệ/boolean, đúng với bảng phân chia trách nhiệm SQL vs Python của report):
- `freight_ratio = freight_value / price`
- `same_state = (customer_state == seller_state)`

**Phân bố class thực tế (đã validate trực tiếp):** 1★=9,341 · 2★=2,915 · 3★=7,907 · 4★=18,882 · 5★=56,701 — xác nhận imbalance nặng (5★ = 59% tổng số đơn), củng cố cho việc dùng `class_weight='balanced'`.

## Modeling Approach (Hướng tiếp cận modeling)

1. **Split:** 80/20, stratified theo `review_score`, `random_state=42`. Test set được giữ riêng hoàn toàn, không dính vào tuning/CV.
2. **Preprocessing:** `sklearn.compose.ColumnTransformer` — `StandardScaler` cho numeric (`delivery_days, delivery_delay_days, price, freight_value, freight_ratio, item_count, seller_count, payment_installments`), `OneHotEncoder(handle_unknown='ignore')` cho categorical (`payment_type, customer_state, seller_state, product_category, order_month, same_state`). Gói trong một `sklearn.Pipeline` cho mỗi model để preprocessing + classifier đóng gói thành một artifact duy nhất.
3. **Algorithms:** `RandomForestClassifier`, `XGBClassifier`, `LogisticRegression` — mỗi cái dùng `class_weight='balanced'` (XGBoost: tính per-sample weight từ nghịch đảo tần suất class, vì `XGBClassifier` không có `class_weight` native).
4. **Hyperparameter tuning:** một Optuna study cho mỗi algorithm, `n_trials=30`, objective = F1-macro trung bình qua `StratifiedKFold(n_splits=5)` trên phần train 80%. Search space:
   - RandomForest: `n_estimators` [50,300], `max_depth` [3,20], `min_samples_leaf` [1,20]
   - XGBoost: `n_estimators` [50,300], `max_depth` [3,10], `learning_rate` [0.01,0.3] (log), `subsample` [0.5,1.0], `colsample_bytree` [0.5,1.0]
   - LogisticRegression: `C` [1e-3,1e2] (log), `penalty` ∈ {l1,l2}, `solver='saga'`
     - *Lệch khi cài đặt: code dùng `solver='lbfgs'`/l2 (`src/train_model.py:72-73`) vì
       saga hội tụ rất chậm/không hội tụ trên feature set đã enrich (~150 cột sau OneHot).
       Đánh đổi: bỏ nhánh sparsity l1. LogReg chỉ là baseline (RF/XGBoost luôn thắng).*
5. **Selection:** algorithm có best-trial CV F1-macro cao nhất thắng. Refit pipeline tốt nhất của nó trên toàn bộ train 80%. Đánh giá cuối cùng, duy nhất một lần, trên test set 20% chưa đụng tới: Accuracy, F1-macro, AUC-OvR (macro, qua `predict_proba`).
6. **Acceptance criterion (từ report):** F1-macro > 0.35 trên test set. Nếu không đạt sau khi tuning, phải báo cáo trung thực trong `reports/evaluation_report.md` kèm gợi ý bước tiếp theo — không che giấu.

## Artifacts

- `sql/08_model_features.sql` — tạo view `Model_Features`
- `notebooks/04_modeling_review_score.ipynb` — end-to-end: load → feature engineering → split → 3× Optuna tuning → selection → final eval → save
- `models/review_score_model.pkl` — pipeline tốt nhất, lưu bằng `joblib.dump`
- `reports/evaluation_report.md` — metrics thật từ lần chạy thực tế, phần viết về quyết định leakage, best params của Optuna cho từng algorithm
- `requirements.txt` — thêm `scikit-learn`, `xgboost`, `optuna`, `joblib`, `numpy`

## Verification (Cách kiểm chứng)

- View `Model_Features`: kiểm tra row count và null (đã validate trực tiếp: 95,746 dòng, 0 null — verify lại sau khi `CREATE OR ALTER VIEW` thực sự được chạy từ file đã commit).
- Notebook chạy từ trên xuống dưới không lỗi (`jupyter nbconvert --execute` hoặc chạy từng cell theo pattern `ast.parse` + live-run đã thiết lập ở các session trước).
- `joblib.load("models/review_score_model.pkl")` round-trip được và cho dự đoán khớp với model in-memory của notebook trên một mẫu của test set.
- `reports/evaluation_report.md` chứa các con số F1-macro/Accuracy/AUC thật từ lần chạy, không phải placeholder.

## Open risk (Rủi ro còn để ngỏ)

F1-macro > 0.35 tự thân là một ngưỡng thấp, nhưng với 5 class và class 2★ chỉ có ~2,900 mẫu (3% dữ liệu), model dù đã tune vẫn có thể chật vật ở các class thiểu số. Plan nên báo cáo F1 theo từng class bên cạnh con số macro trung bình, để điều này được nhìn thấy rõ chứ không bị giấu bên trong một con số tổng hợp.
