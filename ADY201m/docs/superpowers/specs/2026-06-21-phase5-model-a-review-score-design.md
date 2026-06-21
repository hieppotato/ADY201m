# Phase 5 — Model A: Review Score Prediction — Design Spec

## Context

Project: Olist Brazilian E-Commerce analytics pipeline (`ADY201m_Project_AI2012`, SQL Server + Python/Streamlit). Phases 1-4 (ingestion, cleaning, analysis views, EDA) and a Phase-3/4 cleanup pass are complete and verified. This spec covers the first half of Phase 5 — **Model A: Review Score Prediction** — per `docs/olist_pipeline_report.md` (lines 331-367). Model B (KMeans clustering) is an explicitly separate, later piece of work and is out of scope here.

The team has been asked to demonstrate **more advanced modeling** than other groups in the course. Two concrete directions were chosen (over SHAP explainability and ensemble/ordinal modeling): **deeper, leakage-free feature engineering** and **Optuna-based hyperparameter tuning**.

## Goal

Predict `review_score` (1-5 stars) for a delivered order using only information available **before** the customer leaves a review (delivery performance, price, payment, logistics complexity, product category, seasonality) — explicitly excluding the review text itself, which would leak the label.

## Non-goals

- Model B / KMeans clustering (separate spec, separate plan).
- SHAP / explainability artifacts (not selected as an "advance" direction this round).
- Building the Streamlit "live prediction" page (Phase 6 — out of scope).
- Using `review_comment_message`/`review_comment_title` as model input (see Data Leakage section).

## Data Leakage Decision: no review-text features

`review_comment_message` is written by the customer **at the same time** they assign `review_score` — its sentiment is essentially a paraphrase of the label. Including it would inflate offline metrics while producing a model that cannot be used for its stated purpose (predicting dissatisfaction *before* the review exists, e.g. right after delivery). **Decision: excluded from all feature sets in this spec.** This rationale must be documented in `reports/evaluation_report.md` so the grading/review process sees it was a deliberate, understood trade-off — not an oversight.

## Feature Set (validated against live DB)

Source: new view `Model_Features` (1 row per order, target = `review_score`). Verified live — **95,746 rows, 95,746 distinct `order_id` (no fan-out), zero NULLs in any column.**

| Column | Type | Source | Notes |
|---|---|---|---|
| `order_id` | str | `Cleaned_Orders` | join key, not a model feature |
| `delivery_days` | int | `Cleaned_Orders.delivery_duration_days` | |
| `delivery_delay_days` | int | `Cleaned_Orders.delivery_delay_days` | negative/0 = on-time or early, positive = late |
| `order_month` | int (1-12) | `MONTH(order_purchase_timestamp)` | seasonality |
| `price` | float | `SUM(Cleaned_Orders_Items.price)` per order | order-level total, not per-item |
| `freight_value` | float | `SUM(Cleaned_Orders_Items.freight_value)` per order | |
| `item_count` | int | `COUNT(*)` items per order | |
| `seller_count` | int | `COUNT(DISTINCT seller_id)` per order | multi-seller cart complexity |
| `payment_type` | str | first payment row (`payment_sequential=1`) | categorical |
| `payment_installments` | int | first payment row | |
| `customer_state` | str | `Cleaned_Customers` | categorical |
| `seller_state` | str | seller of first item (`order_item_id=1`) | categorical |
| `product_category` | str | category (English) of first item, `'unknown'` if untranslated | categorical |
| `review_score` | int (1-5) | `Cleaned_Order_Reviews` (deduped) | **target** |

Derived in Python (not SQL — ratio/boolean features, matches the report's SQL-vs-Python responsibility split):
- `freight_ratio = freight_value / price`
- `same_state = (customer_state == seller_state)`

**Real class distribution (validated live):** 1★=9,341 · 2★=2,915 · 3★=7,907 · 4★=18,882 · 5★=56,701 — confirms severe imbalance (5★ = 59% of all orders), justifying `class_weight='balanced'`.

## Modeling Approach

1. **Split:** 80/20, stratified on `review_score`, `random_state=42`. Test set is held out entirely from tuning/CV.
2. **Preprocessing:** `sklearn.compose.ColumnTransformer` — `StandardScaler` on numeric (`delivery_days, delivery_delay_days, price, freight_value, freight_ratio, item_count, seller_count, payment_installments`), `OneHotEncoder(handle_unknown='ignore')` on categorical (`payment_type, customer_state, seller_state, product_category, order_month, same_state`). Wrapped in one `sklearn.Pipeline` per model so preprocessing + classifier ship as a single artifact.
3. **Algorithms:** `RandomForestClassifier`, `XGBClassifier`, `LogisticRegression` — each `class_weight='balanced'` (XGBoost: per-sample weights computed from inverse class frequency, since `XGBClassifier` has no native `class_weight`).
4. **Hyperparameter tuning:** one Optuna study per algorithm, `n_trials=30`, objective = mean F1-macro over `StratifiedKFold(n_splits=5)` on the 80% train split. Search spaces:
   - RandomForest: `n_estimators` [50,300], `max_depth` [3,20], `min_samples_leaf` [1,20]
   - XGBoost: `n_estimators` [50,300], `max_depth` [3,10], `learning_rate` [0.01,0.3] (log), `subsample` [0.5,1.0], `colsample_bytree` [0.5,1.0]
   - LogisticRegression: `C` [1e-3,1e2] (log), `penalty` ∈ {l1,l2}, `solver='saga'`
5. **Selection:** algorithm with highest best-trial CV F1-macro wins. Refit its best pipeline on the full 80% train. Final, single evaluation on the untouched 20% test set: Accuracy, F1-macro, AUC-OvR (macro, via `predict_proba`).
6. **Acceptance criterion (from report):** F1-macro > 0.35 on the test set. If not met after tuning, this must be reported honestly in `reports/evaluation_report.md` with next-step suggestions — not papered over.

## Artifacts

- `sql/08_model_features.sql` — creates view `Model_Features`
- `notebooks/04_modeling_review_score.ipynb` — end-to-end: load → feature engineering → split → 3× Optuna tuning → selection → final eval → save
- `models/review_score_model.pkl` — best pipeline, saved via `joblib.dump`
- `reports/evaluation_report.md` — real metrics from the actual run, leakage-decision writeup, Optuna best params per algorithm
- `requirements.txt` — add `scikit-learn`, `xgboost`, `optuna`, `joblib`, `numpy`

## Verification

- `Model_Features` view: row count and null check (already validated live: 95,746 rows, 0 nulls — re-verify after `CREATE OR ALTER VIEW` is actually run from the committed file).
- Notebook executes top-to-bottom with no errors (`jupyter nbconvert --execute` or cell-by-cell via the project's established `ast.parse` + live-run pattern used in prior sessions).
- `joblib.load("models/review_score_model.pkl")` round-trips and produces predictions matching the notebook's in-memory model on a sample of the test set.
- `reports/evaluation_report.md` contains the actual F1-macro/Accuracy/AUC numbers from the run, not placeholders.

## Open risk

F1-macro > 0.35 is a low bar in isolation, but with 5 classes and the 2★ class having only ~2,900 examples (3% of data), tuned models may still struggle on minority classes. The plan should report per-class F1 in addition to the macro average so this is visible, not hidden inside one aggregate number.
