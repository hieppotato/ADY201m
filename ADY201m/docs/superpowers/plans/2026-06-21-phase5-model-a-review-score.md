# Phase 5 Model A (Review Score Prediction) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a leakage-free, Optuna-tuned classifier that predicts `review_score` (1-5★) for a delivered Olist order, and ship it as a single reloadable artifact (`models/review_score_model.pkl`).

**Architecture:** A new SQL view (`Model_Features`) assembles one feature row per order from existing `Cleaned_*` views. A new Jupyter notebook (`notebooks/04_modeling_review_score.ipynb`) loads that view, engineers 2 derived features in pandas, splits 80/20 stratified, tunes 3 algorithms with Optuna (objective = CV F1-macro), picks the best, evaluates once on the held-out test set, and saves the winning `sklearn.Pipeline` (preprocessing + classifier bundled together) via `joblib`.

**Tech Stack:** SQL Server (existing), Python: `pandas`, `scikit-learn`, `xgboost`, `optuna`, `joblib`, `numpy` (new deps), `src.db` (existing shared connector).

**Spec:** `docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md` — read this first for the *why* behind every choice below (especially the data-leakage decision on review text).

## Global Constraints

- No `review_comment_message`/`review_comment_title` as model input (data leakage — see spec).
- 80/20 train/test split, `stratify=review_score`, `random_state=42` everywhere a random_state is settable.
- `class_weight='balanced'` (RandomForest, LogisticRegression) / inverse-frequency `sample_weight` (XGBoost).
- Optuna: `n_trials=30` per algorithm, objective = mean F1-macro over `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)` on the train split only — test set must never enter tuning.
- Every SQL/Python change in this plan must be verified by actually running it against the live SQL Server (`ADY201m_Project_AI2012`) via `src.db.get_engine()` — this project has no mock/test DB. Report real numbers, never placeholders.
- Acceptance criterion (from `docs/olist_pipeline_report.md`): test-set F1-macro > 0.35. If not met, report it honestly in `reports/evaluation_report.md` — do not adjust until it passes.

---

### Task 1: Add ML dependencies to requirements.txt

**Files:**
- Modify: `requirements.txt`

**Interfaces:**
- Produces: a Python environment where `import sklearn, xgboost, optuna, joblib, numpy` all succeed — every later task depends on this.

- [ ] **Step 1: Add the new dependencies**

Read the current file first, then add these 5 lines at the end (don't reorder/reformat the existing 9 lines):

```
scikit-learn
xgboost
optuna
joblib
numpy
```

- [ ] **Step 2: Install them**

Run: `cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m" && pip install -r requirements.txt`
Expected: all packages install with no errors (scikit-learn/xgboost/optuna/joblib/numpy show up in the output as "Successfully installed..." or "Requirement already satisfied").

- [ ] **Step 3: Verify imports**

Run:
```
python -c "import sklearn, xgboost, optuna, joblib, numpy; print(sklearn.__version__, xgboost.__version__, optuna.__version__)"
```
Expected: prints 3 version strings, no `ModuleNotFoundError`.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt
git commit -m "Add scikit-learn, xgboost, optuna, joblib, numpy for Phase 5 modeling"
```

---

### Task 2: Create the `Model_Features` SQL view

**Files:**
- Create: `sql/08_model_features.sql`

**Interfaces:**
- Produces: SQL Server view `Model_Features` with columns `order_id, delivery_days, delivery_delay_days, order_month, price, freight_value, item_count, seller_count, payment_type, payment_installments, customer_state, seller_state, product_category, review_score` — every later task in this plan reads from this view by exactly these column names.
- Consumes: existing views `Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Items`, `Cleaned_Orders_Payments`, `Cleaned_Order_Reviews`, and raw tables `olist_sellers_dataset`, `olist_products_dataset`, `product_category_name_translation`.

- [ ] **Step 1: Write the view file**

Create `sql/08_model_features.sql` with this exact content:

```sql
-- Feature set cho Model A (review score prediction), 1 dòng/order.
-- KHÔNG bao gồm review_comment_message/title — dùng comment text sẽ leak
-- review_score (xem docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md).
CREATE OR ALTER VIEW Model_Features AS
WITH ItemAgg AS (
    SELECT
        order_id,
        SUM(price) AS total_price,
        SUM(freight_value) AS total_freight,
        COUNT(*) AS item_count,
        COUNT(DISTINCT seller_id) AS seller_count
    FROM Cleaned_Orders_Items
    GROUP BY order_id
),
FirstItem AS (
    SELECT
        i.order_id,
        i.seller_id,
        p.product_category_name
    FROM Cleaned_Orders_Items i
    LEFT JOIN olist_products_dataset p ON i.product_id = p.product_id
    WHERE i.order_item_id = 1
),
FirstPayment AS (
    SELECT order_id, payment_type, payment_installments
    FROM Cleaned_Orders_Payments
    WHERE payment_sequential = 1
)
SELECT
    o.order_id,
    o.delivery_duration_days AS delivery_days,
    o.delivery_delay_days,
    MONTH(o.order_purchase_timestamp) AS order_month,
    ia.total_price AS price,
    ia.total_freight AS freight_value,
    ia.item_count,
    ia.seller_count,
    fp.payment_type,
    fp.payment_installments,
    c.customer_state,
    s.seller_state,
    ISNULL(t.product_category_name_english, 'unknown') AS product_category,
    r.review_score
FROM Cleaned_Orders o
JOIN Cleaned_Customers c ON o.customer_id = c.customer_id
JOIN ItemAgg ia ON o.order_id = ia.order_id
JOIN FirstItem fi ON o.order_id = fi.order_id
LEFT JOIN olist_sellers_dataset s ON fi.seller_id = s.seller_id
LEFT JOIN product_category_name_translation t ON fi.product_category_name = t.product_category_name
JOIN FirstPayment fp ON o.order_id = fp.order_id
JOIN Cleaned_Order_Reviews r ON o.order_id = r.order_id;
```

- [ ] **Step 2: Create the view on the live DB**

Run:
```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m"
python -c "
from src.db import get_engine
from sqlalchemy import text
sql = open('sql/08_model_features.sql', encoding='utf-8').read()
with get_engine().connect() as conn:
    conn.execute(text(sql))
    conn.commit()
print('Model_Features created')
"
```
Expected output: `Model_Features created` with no traceback.

- [ ] **Step 3: Verify row count, no fan-out, no nulls**

Run:
```
python -c "
from src.db import load_view
df = load_view('Model_Features')
print('rows:', len(df), '| distinct order_id:', df['order_id'].nunique())
print(df.isnull().sum().sum(), 'total nulls')
print(df['review_score'].value_counts().sort_index())
"
```
Expected: `rows: 95746 | distinct order_id: 95746`, `0 total nulls`, and the review_score counts `1: 9341, 2: 2915, 3: 7907, 4: 18882, 5: 56701` (these exact numbers were validated live during design — if they differ, something changed upstream and must be investigated before continuing, not ignored).

- [ ] **Step 4: Add view to src/db.py's docstring + load_all_tables**

Modify `src/db.py`: in `load_view()`'s docstring, add `Model_Features` to the Analysis Views list. In `load_all_tables()`'s `views` dict, add `"model_features": "Model_Features"`.

- [ ] **Step 5: Commit**

```bash
git add sql/08_model_features.sql src/db.py
git commit -m "Add Model_Features view for Phase 5 review-score modeling"
```

---

### Task 3: Notebook setup — load data, document the leakage decision

**Files:**
- Create: `notebooks/04_modeling_review_score.ipynb`

**Interfaces:**
- Produces: a notebook with a markdown cell explaining the leakage decision, and a code cell that leaves a DataFrame named `df` in memory with the 14 columns from `Model_Features`. Task 4 consumes `df`.
- Consumes: `src.db.get_engine` (same pattern as `01_EDA.ipynb`: `import sys; sys.path.append(".."); from src.db import get_engine`).

- [ ] **Step 1: Verify the exact loading code standalone first**

Before touching the notebook, run this as a throwaway script to confirm it works (this project has no notebook test runner — every cell's code must be proven against the live DB before it goes in the notebook, same pattern used for `01_EDA.ipynb` fixes earlier this project):

```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\notebooks"
python -c "
import sys
sys.path.append('..')
import pandas as pd
from src.db import get_engine
engine = get_engine()
df = pd.read_sql('SELECT * FROM dbo.Model_Features', engine)
print(df.shape)
print(df.dtypes)
"
```
Expected: `(95746, 14)` and a dtype list matching Task 2 Step 3's columns.

- [ ] **Step 2: Build the notebook file**

Run this Python script (uses the same `nbformat`-free JSON construction technique already established in this project for building/editing notebooks):

```python
import json

def cell(source, cell_type="code"):
    lines = source.split("\n")
    src = [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] != "" else [])
    c = {"cell_type": cell_type, "metadata": {}, "source": src}
    if cell_type == "code":
        c["execution_count"] = None
        c["outputs"] = []
    return c

nb = {
    "cells": [
        cell(
            "# Phase 5 — Model A: Review Score Prediction\n"
            "\n"
            "**Mục tiêu:** dự đoán `review_score` (1-5 sao) cho 1 đơn hàng đã giao, "
            "dùng CHỈ những thông tin có sẵn TRƯỚC KHI khách viết review (giao hàng, "
            "giá, thanh toán, độ phức tạp logistics, category, mùa vụ).\n"
            "\n"
            "**Quyết định quan trọng — KHÔNG dùng `review_comment_message`/`review_comment_title`:**\n"
            "review text được khách viết CÙNG LÚC với lúc chấm sao — sentiment của nó gần như "
            "paraphrase lại review_score, nên dùng nó làm feature sẽ bị data leakage: model sẽ "
            "có vẻ chính xác rất cao trên test set nhưng KHÔNG dùng được trong thực tế, vì tại "
            "thời điểm cần dự đoán (ngay sau khi giao hàng), review text chưa tồn tại.",
            "markdown"
        ),
        cell(
            "import sys\n"
            "sys.path.append(\"..\")\n"
            "\n"
            "import numpy as np\n"
            "import pandas as pd\n"
            "from src.db import get_engine\n"
            "\n"
            "engine = get_engine()\n"
            "df = pd.read_sql(\"SELECT * FROM dbo.Model_Features\", engine)\n"
            "print(f\"Loaded {len(df):,} rows, {df['order_id'].nunique():,} distinct orders\")\n"
            "df.head()"
        ),
    ],
    "metadata": {
        "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
        "language_info": {"name": "python", "version": "3"},
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}

with open("notebooks/04_modeling_review_score.ipynb", "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("notebook created with 2 cells")
```

- [ ] **Step 3: Validate JSON + syntax**

Run:
```
python -c "
import json, ast
nb = json.load(open('notebooks/04_modeling_review_score.ipynb', encoding='utf-8'))
for c in nb['cells']:
    if c['cell_type'] == 'code':
        ast.parse(''.join(c['source']))
print('OK:', len(nb['cells']), 'cells valid')
"
```
Expected: `OK: 2 cells valid`

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Start Model A notebook: load Model_Features, document leakage decision"
```

---

### Task 4: Feature engineering + train/test split

**Files:**
- Modify: `notebooks/04_modeling_review_score.ipynb` (append cells)

**Interfaces:**
- Consumes: `df` (from Task 3, columns listed in Task 2).
- Produces: `X_train, X_test, y_train, y_test` (pandas DataFrames/Series), plus module-level lists `NUMERIC_COLS` and `CATEGORICAL_COLS` — Task 5's `ColumnTransformer` consumes these two lists by exact name.

- [ ] **Step 1: Verify the feature engineering + split code standalone**

```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\notebooks"
python -c "
import sys; sys.path.append('..')
import pandas as pd
from sklearn.model_selection import train_test_split
from src.db import get_engine
df = pd.read_sql('SELECT * FROM dbo.Model_Features', get_engine())

df['freight_ratio'] = df['freight_value'] / df['price']
df['same_state'] = (df['customer_state'] == df['seller_state']).astype(int)

NUMERIC_COLS = ['delivery_days', 'delivery_delay_days', 'price', 'freight_value',
                'freight_ratio', 'item_count', 'seller_count', 'payment_installments']
CATEGORICAL_COLS = ['payment_type', 'customer_state', 'seller_state', 'product_category',
                     'order_month', 'same_state']

X = df[NUMERIC_COLS + CATEGORICAL_COLS]
y = df['review_score']
X_train, X_test, y_train, y_test = train_test_split(
    X, y, test_size=0.2, stratify=y, random_state=42
)
print('train:', X_train.shape, '| test:', X_test.shape)
print(y_train.value_counts(normalize=True).sort_index().round(3))
print(y_test.value_counts(normalize=True).sort_index().round(3))
"
```
Expected: `train: (76596, 14) | test: (19150, 14)` and the two normalized value_counts printouts should be near-identical to each other (confirms stratification worked — both splits have ~9.8% 1★, ~3.0% 2★, ~8.3% 3★, ~19.7% 4★, ~59.2% 5★).

- [ ] **Step 2: Append the cell to the notebook**

```python
import json

def cell(source, cell_type="code"):
    lines = source.split("\n")
    src = [l + "\n" for l in lines[:-1]] + ([lines[-1]] if lines[-1] != "" else [])
    c = {"cell_type": cell_type, "metadata": {}, "source": src}
    if cell_type == "code":
        c["execution_count"] = None
        c["outputs"] = []
    return c

path = "notebooks/04_modeling_review_score.ipynb"
nb = json.load(open(path, encoding="utf-8"))

nb["cells"].append(cell(
    "from sklearn.model_selection import train_test_split\n"
    "\n"
    "# Feature engineering (tỷ lệ/boolean — đúng vai trò Python theo bảng phân chia\n"
    "# trách nhiệm SQL vs Python của report)\n"
    "df['freight_ratio'] = df['freight_value'] / df['price']\n"
    "df['same_state'] = (df['customer_state'] == df['seller_state']).astype(int)\n"
    "\n"
    "NUMERIC_COLS = ['delivery_days', 'delivery_delay_days', 'price', 'freight_value',\n"
    "                'freight_ratio', 'item_count', 'seller_count', 'payment_installments']\n"
    "CATEGORICAL_COLS = ['payment_type', 'customer_state', 'seller_state', 'product_category',\n"
    "                     'order_month', 'same_state']\n"
    "\n"
    "X = df[NUMERIC_COLS + CATEGORICAL_COLS]\n"
    "y = df['review_score']\n"
    "X_train, X_test, y_train, y_test = train_test_split(\n"
    "    X, y, test_size=0.2, stratify=y, random_state=42\n"
    ")\n"
    "print(f\"train: {X_train.shape} | test: {X_test.shape}\")\n"
    "y_train.value_counts(normalize=True).sort_index().round(3)"
))

with open(path, "w", encoding="utf-8") as f:
    json.dump(nb, f, ensure_ascii=False, indent=1)
    f.write("\n")
print("cell appended, total cells:", len(nb["cells"]))
```

- [ ] **Step 3: Validate JSON + syntax (same check as Task 3 Step 3)**

Run the same `ast.parse` validation snippet from Task 3 Step 3. Expected: `OK: 3 cells valid`.

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Add feature engineering (freight_ratio, same_state) and stratified split"
```

---

### Task 5: Preprocessing pipeline + class weights helper

**Files:**
- Modify: `notebooks/04_modeling_review_score.ipynb` (append cells)

**Interfaces:**
- Consumes: `NUMERIC_COLS`, `CATEGORICAL_COLS`, `X_train`, `y_train` (Task 4).
- Produces: a function `make_preprocessor()` returning an unfit `ColumnTransformer`, and a function `xgb_sample_weights(y)` returning a `numpy.ndarray` of per-row weights — Tasks 6, 7, 8 each call `make_preprocessor()` fresh (sklearn transformers are stateful once fit, never share one fitted instance across pipelines) and Task 7 calls `xgb_sample_weights`.

- [ ] **Step 1: Verify standalone**

```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\notebooks"
python -c "
import sys; sys.path.append('..')
import numpy as np
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.model_selection import train_test_split
from src.db import get_engine

df = pd.read_sql('SELECT * FROM dbo.Model_Features', get_engine())
df['freight_ratio'] = df['freight_value'] / df['price']
df['same_state'] = (df['customer_state'] == df['seller_state']).astype(int)
NUMERIC_COLS = ['delivery_days','delivery_delay_days','price','freight_value','freight_ratio','item_count','seller_count','payment_installments']
CATEGORICAL_COLS = ['payment_type','customer_state','seller_state','product_category','order_month','same_state']
X = df[NUMERIC_COLS + CATEGORICAL_COLS]; y = df['review_score']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

def make_preprocessor():
    return ColumnTransformer([
        ('num', StandardScaler(), NUMERIC_COLS),
        ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_COLS),
    ])

def xgb_sample_weights(y):
    counts = y.value_counts()
    weight_per_class = counts.sum() / (len(counts) * counts)
    return y.map(weight_per_class).values

pre = make_preprocessor()
Xt = pre.fit_transform(X_train)
print('transformed shape:', Xt.shape)
w = xgb_sample_weights(y_train)
print('sample_weight shape:', w.shape, '| unique weights:', np.unique(w).round(3))
"
```
Expected: `transformed shape: (76596, N)` where N = 8 numeric + one-hot width (no fixed expected N — categorical cardinality determines it; just confirm no error and a 2D array). `sample_weight shape: (76596,)` and 5 unique weight values (one per class), smallest weight corresponding to the 5★ majority class and largest to the 2★ minority class.

- [ ] **Step 2: Append the cell**

Use the same `cell()`-appending script pattern as Task 4 Step 2 (load `nb`, append, dump), with this source:

```python
"from sklearn.compose import ColumnTransformer\n"
"from sklearn.preprocessing import StandardScaler, OneHotEncoder\n"
"\n"
"def make_preprocessor():\n"
"    \"\"\"Trả về ColumnTransformer chưa fit — mỗi pipeline (Task 6-8) gọi hàm này\n"
"    riêng, KHÔNG share 1 instance đã fit giữa các model.\"\"\"\n"
"    return ColumnTransformer([\n"
"        ('num', StandardScaler(), NUMERIC_COLS),\n"
"        ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_COLS),\n"
"    ])\n"
"\n"
"def xgb_sample_weights(y):\n"
"    \"\"\"XGBoost không có class_weight built-in — tự tính sample_weight\n"
"    nghịch đảo tần suất class, tương đương class_weight='balanced'.\"\"\"\n"
"    counts = y.value_counts()\n"
"    weight_per_class = counts.sum() / (len(counts) * counts)\n"
"    return y.map(weight_per_class).values\n"
"\n"
"print('make_preprocessor() and xgb_sample_weights() ready')"
```

- [ ] **Step 3: Validate (ast.parse check), expect 4 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Add shared preprocessing pipeline and XGBoost sample-weight helper"
```

---

### Task 6: Optuna tuning — RandomForest

**Files:**
- Modify: `notebooks/04_modeling_review_score.ipynb` (append cells)

**Interfaces:**
- Consumes: `make_preprocessor()` (Task 5), `X_train`, `y_train` (Task 4).
- Produces: variables `rf_study` (the `optuna.Study`), `rf_best_pipeline` (unfit `sklearn.Pipeline` with the winning hyperparameters plugged in) — Task 9 consumes `rf_study.best_value` and `rf_best_pipeline` by these exact names.

- [ ] **Step 1: Verify standalone (expect a few minutes runtime — 30 trials × 5-fold CV on ~76K rows)**

```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\notebooks"
python -c "
import sys; sys.path.append('..')
import numpy as np, pandas as pd, optuna
optuna.logging.set_verbosity(optuna.logging.WARNING)
from sklearn.compose import ColumnTransformer
from sklearn.preprocessing import StandardScaler, OneHotEncoder
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import train_test_split, StratifiedKFold, cross_val_score
from src.db import get_engine

df = pd.read_sql('SELECT * FROM dbo.Model_Features', get_engine())
df['freight_ratio'] = df['freight_value'] / df['price']
df['same_state'] = (df['customer_state'] == df['seller_state']).astype(int)
NUMERIC_COLS = ['delivery_days','delivery_delay_days','price','freight_value','freight_ratio','item_count','seller_count','payment_installments']
CATEGORICAL_COLS = ['payment_type','customer_state','seller_state','product_category','order_month','same_state']
X = df[NUMERIC_COLS + CATEGORICAL_COLS]; y = df['review_score']
X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, stratify=y, random_state=42)

def make_preprocessor():
    return ColumnTransformer([('num', StandardScaler(), NUMERIC_COLS), ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_COLS)])

def rf_objective(trial):
    params = dict(
        n_estimators=trial.suggest_int('n_estimators', 50, 300),
        max_depth=trial.suggest_int('max_depth', 3, 20),
        min_samples_leaf=trial.suggest_int('min_samples_leaf', 1, 20),
        class_weight='balanced', random_state=42, n_jobs=-1,
    )
    pipe = Pipeline([('pre', make_preprocessor()), ('clf', RandomForestClassifier(**params))])
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1_macro', n_jobs=1)
    return scores.mean()

rf_study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))
rf_study.optimize(rf_objective, n_trials=30, show_progress_bar=False)
print('RF best F1-macro (CV):', round(rf_study.best_value, 4))
print('RF best params:', rf_study.best_params)
"
```
Expected: prints a best CV F1-macro (a float, likely in the 0.3-0.5 range given the class imbalance — report whatever the real run produces) and a dict of 3 best hyperparameters. No exceptions.

- [ ] **Step 2: Append the cell** (same `cell()`-appending pattern). Cell source is the `rf_objective`/`rf_study` code above, minus the re-derivation of `df`/`X_train`/etc. (those already exist earlier in the notebook), plus building `rf_best_pipeline` from the winning params:

```python
"def rf_objective(trial):\n"
"    params = dict(\n"
"        n_estimators=trial.suggest_int('n_estimators', 50, 300),\n"
"        max_depth=trial.suggest_int('max_depth', 3, 20),\n"
"        min_samples_leaf=trial.suggest_int('min_samples_leaf', 1, 20),\n"
"        class_weight='balanced', random_state=42, n_jobs=-1,\n"
"    )\n"
"    pipe = Pipeline([('pre', make_preprocessor()), ('clf', RandomForestClassifier(**params))])\n"
"    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\n"
"    scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1_macro', n_jobs=1)\n"
"    return scores.mean()\n"
"\n"
"rf_study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))\n"
"rf_study.optimize(rf_objective, n_trials=30, show_progress_bar=False)\n"
"rf_best_pipeline = Pipeline([\n"
"    ('pre', make_preprocessor()),\n"
"    ('clf', RandomForestClassifier(**rf_study.best_params, class_weight='balanced', random_state=42, n_jobs=-1)),\n"
"])\n"
"print(f\"RandomForest best CV F1-macro: {rf_study.best_value:.4f}\")\n"
"print('Best params:', rf_study.best_params)"
```

Also add an import cell BEFORE this one (or extend Task 5's import cell) for: `import optuna`, `from sklearn.pipeline import Pipeline`, `from sklearn.ensemble import RandomForestClassifier`, `from sklearn.model_selection import StratifiedKFold, cross_val_score`, and right after the imports: `optuna.logging.set_verbosity(optuna.logging.WARNING)`.

- [ ] **Step 3: Validate (ast.parse), expect 6 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Tune RandomForest with Optuna (30 trials, 5-fold CV F1-macro)"
```

---

### Task 7: Optuna tuning — XGBoost

**Files:**
- Modify: `notebooks/04_modeling_review_score.ipynb` (append cells)

**Interfaces:**
- Consumes: `make_preprocessor()`, `xgb_sample_weights()` (Task 5), `X_train`, `y_train` (Task 4).
- Produces: `xgb_study`, `xgb_best_pipeline` — same shape as Task 6's outputs, consumed by Task 9.

- [ ] **Step 1: Verify standalone**

Same harness as Task 6 Step 1, but objective becomes:

```python
from xgboost import XGBClassifier

def xgb_objective(trial):
    params = dict(
        n_estimators=trial.suggest_int('n_estimators', 50, 300),
        max_depth=trial.suggest_int('max_depth', 3, 10),
        learning_rate=trial.suggest_float('learning_rate', 0.01, 0.3, log=True),
        subsample=trial.suggest_float('subsample', 0.5, 1.0),
        colsample_bytree=trial.suggest_float('colsample_bytree', 0.5, 1.0),
        random_state=42, n_jobs=-1, eval_metric='mlogloss',
    )
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = []
    for train_idx, val_idx in cv.split(X_train, y_train):
        X_tr, X_val = X_train.iloc[train_idx], X_train.iloc[val_idx]
        y_tr, y_val = y_train.iloc[train_idx], y_train.iloc[val_idx]
        pre = make_preprocessor()
        Xt_tr, Xt_val = pre.fit_transform(X_tr), pre.transform(X_val)
        # XGBoost needs 0-indexed labels
        clf = XGBClassifier(**params)
        clf.fit(Xt_tr, y_tr - 1, sample_weight=xgb_sample_weights(y_tr))
        pred = clf.predict(Xt_val) + 1
        from sklearn.metrics import f1_score
        scores.append(f1_score(y_val, pred, average='macro'))
    return sum(scores) / len(scores)

xgb_study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))
xgb_study.optimize(xgb_objective, n_trials=30, show_progress_bar=False)
print('XGB best F1-macro (CV):', round(xgb_study.best_value, 4))
print('XGB best params:', xgb_study.best_params)
```

**Why XGBoost can't reuse `cross_val_score` directly like Task 6:** `XGBClassifier.fit()` needs the `sample_weight=` argument passed explicitly per fold (there's no `class_weight=` constructor param), and XGBoost requires labels to be `0..n_classes-1`, but `review_score` is `1..5` — both of these need manual per-fold handling, which `cross_val_score` doesn't expose. Run this verification step and confirm it completes with no exception before writing the notebook cell — expect a few minutes runtime, similar to Task 6.

- [ ] **Step 2: Append the cell.** Source = the `xgb_objective`/`xgb_study` code above plus building `xgb_best_pipeline`:

```python
"def xgb_objective(trial):\n"
"    params = dict(\n"
"        n_estimators=trial.suggest_int('n_estimators', 50, 300),\n"
"        max_depth=trial.suggest_int('max_depth', 3, 10),\n"
"        learning_rate=trial.suggest_float('learning_rate', 0.01, 0.3, log=True),\n"
"        subsample=trial.suggest_float('subsample', 0.5, 1.0),\n"
"        colsample_bytree=trial.suggest_float('colsample_bytree', 0.5, 1.0),\n"
"        random_state=42, n_jobs=-1, eval_metric='mlogloss',\n"
"    )\n"
"    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\n"
"    scores = []\n"
"    for train_idx, val_idx in cv.split(X_train, y_train):\n"
"        X_tr, X_val = X_train.iloc[train_idx], X_train.iloc[val_idx]\n"
"        y_tr, y_val = y_train.iloc[train_idx], y_train.iloc[val_idx]\n"
"        pre = make_preprocessor()\n"
"        Xt_tr, Xt_val = pre.fit_transform(X_tr), pre.transform(X_val)\n"
"        clf = XGBClassifier(**params)\n"
"        clf.fit(Xt_tr, y_tr - 1, sample_weight=xgb_sample_weights(y_tr))\n"
"        pred = clf.predict(Xt_val) + 1\n"
"        scores.append(f1_score(y_val, pred, average='macro'))\n"
"    return sum(scores) / len(scores)\n"
"\n"
"xgb_study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))\n"
"xgb_study.optimize(xgb_objective, n_trials=30, show_progress_bar=False)\n"
"xgb_best_pipeline = Pipeline([\n"
"    ('pre', make_preprocessor()),\n"
"    ('clf', XGBClassifier(**xgb_study.best_params, random_state=42, n_jobs=-1, eval_metric='mlogloss')),\n"
"])\n"
"print(f\"XGBoost best CV F1-macro: {xgb_study.best_value:.4f}\")\n"
"print('Best params:', xgb_study.best_params)"
```

Add `from xgboost import XGBClassifier` and `from sklearn.metrics import f1_score` to the shared imports cell.

**Important — XGBoost label offset:** `xgb_best_pipeline` as constructed above will predict labels `0..4`, not `1..5`. Task 9 must add 1 back when computing XGBoost's test-set predictions. Document this with a code comment in the Task 9 cell — do not let it become an implicit, undocumented assumption.

- [ ] **Step 3: Validate (ast.parse), expect 8 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Tune XGBoost with Optuna (30 trials, manual 5-fold CV with sample weights)"
```

---

### Task 8: Optuna tuning — Logistic Regression

**Files:**
- Modify: `notebooks/04_modeling_review_score.ipynb` (append cells)

**Interfaces:**
- Consumes: `make_preprocessor()` (Task 5), `X_train`, `y_train` (Task 4).
- Produces: `logreg_study`, `logreg_best_pipeline` — same shape as Tasks 6/7, consumed by Task 9.

- [ ] **Step 1: Verify standalone**

Same harness pattern as Task 6, objective:

```python
from sklearn.linear_model import LogisticRegression

def logreg_objective(trial):
    params = dict(
        C=trial.suggest_float('C', 1e-3, 1e2, log=True),
        penalty=trial.suggest_categorical('penalty', ['l1', 'l2']),
        solver='saga', class_weight='balanced', random_state=42,
        max_iter=2000,
    )
    pipe = Pipeline([('pre', make_preprocessor()), ('clf', LogisticRegression(**params))])
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1_macro', n_jobs=1)
    return scores.mean()

logreg_study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))
logreg_study.optimize(logreg_objective, n_trials=30, show_progress_bar=False)
print('LogReg best F1-macro (CV):', round(logreg_study.best_value, 4))
print('LogReg best params:', logreg_study.best_params)
```

Expected runtime: faster than Task 6/7 (LogisticRegression is cheap), but `solver='saga'` can be slow to converge on one-hot-encoded sparse data with `max_iter=2000` — if any trial throws a `ConvergenceWarning`, that's fine (not an error), but if a trial takes more than ~30s, note it; don't silently let it hang past a few minutes total.

- [ ] **Step 2: Append the cell.** Source = the code above plus `logreg_best_pipeline`:

```python
"def logreg_objective(trial):\n"
"    params = dict(\n"
"        C=trial.suggest_float('C', 1e-3, 1e2, log=True),\n"
"        penalty=trial.suggest_categorical('penalty', ['l1', 'l2']),\n"
"        solver='saga', class_weight='balanced', random_state=42,\n"
"        max_iter=2000,\n"
"    )\n"
"    pipe = Pipeline([('pre', make_preprocessor()), ('clf', LogisticRegression(**params))])\n"
"    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)\n"
"    scores = cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1_macro', n_jobs=1)\n"
"    return scores.mean()\n"
"\n"
"logreg_study = optuna.create_study(direction='maximize', sampler=optuna.samplers.TPESampler(seed=42))\n"
"logreg_study.optimize(logreg_objective, n_trials=30, show_progress_bar=False)\n"
"logreg_best_pipeline = Pipeline([\n"
"    ('pre', make_preprocessor()),\n"
"    ('clf', LogisticRegression(**logreg_study.best_params, solver='saga', class_weight='balanced', random_state=42, max_iter=2000)),\n"
"])\n"
"print(f\"LogisticRegression best CV F1-macro: {logreg_study.best_value:.4f}\")\n"
"print('Best params:', logreg_study.best_params)"
```

Add `from sklearn.linear_model import LogisticRegression` to the shared imports cell.

- [ ] **Step 3: Validate (ast.parse), expect 10 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Tune LogisticRegression with Optuna (30 trials, 5-fold CV)"
```

---

### Task 9: Model selection, final fit, held-out test evaluation

**Files:**
- Modify: `notebooks/04_modeling_review_score.ipynb` (append cells)

**Interfaces:**
- Consumes: `rf_study`/`rf_best_pipeline` (Task 6), `xgb_study`/`xgb_best_pipeline` (Task 7), `logreg_study`/`logreg_best_pipeline` (Task 8), `X_train`/`X_test`/`y_train`/`y_test` (Task 4).
- Produces: `best_model_name` (str), `best_pipeline` (fitted `Pipeline`), `test_metrics` (dict with keys `accuracy`, `f1_macro`, `auc_ovr`, `per_class_f1` — a dict of `{class_label: f1}`) — Task 10 saves `best_pipeline`, Task 11 reads `test_metrics` and `best_model_name` to write the evaluation report.

- [ ] **Step 1: Verify standalone**

Run the full pipeline-comparison-and-evaluation logic end to end (this re-derives `rf_study`/`xgb_study`/`logreg_study` from scratch by literally running Tasks 6-8's verification code first, then the selection/eval code below — yes this re-runs ~10-20 min of tuning; that's expected, this is the full pipeline smoke test before committing the notebook version):

```python
candidates = {
    'RandomForest': (rf_study.best_value, rf_best_pipeline, False),
    'XGBoost': (xgb_study.best_value, xgb_best_pipeline, True),
    'LogisticRegression': (logreg_study.best_value, logreg_best_pipeline, False),
}
best_model_name = max(candidates, key=lambda k: candidates[k][0])
_, best_pipeline, is_xgb = candidates[best_model_name]
print(f"Selected: {best_model_name} (CV F1-macro = {candidates[best_model_name][0]:.4f})")

best_pipeline.fit(X_train, y_train - 1 if is_xgb else y_train)

from sklearn.metrics import accuracy_score, f1_score, roc_auc_score, classification_report

if is_xgb:
    y_pred = best_pipeline.predict(X_test) + 1
    y_proba = best_pipeline.predict_proba(X_test)
else:
    y_pred = best_pipeline.predict(X_test)
    y_proba = best_pipeline.predict_proba(X_test)

test_metrics = {
    'accuracy': accuracy_score(y_test, y_pred),
    'f1_macro': f1_score(y_test, y_pred, average='macro'),
    'auc_ovr': roc_auc_score(y_test, y_proba, multi_class='ovr', average='macro'),
    'per_class_f1': dict(zip(sorted(y_test.unique()), f1_score(y_test, y_pred, average=None))),
}
print(test_metrics)
print(classification_report(y_test, y_pred))
```

Run it (via the same `python -c` standalone-script pattern as prior tasks, with all the Task 4-8 code prepended — this is the one task where the standalone verification script is long; that's fine, paste it all into one `.py` file via the Write tool, run with `python that_file.py`, then delete the throwaway file).

Expected: `test_metrics['f1_macro']` is a real float. **Check it against the acceptance criterion (> 0.35) right here** — if it fails, do not proceed to Task 10/11 with a passing claim; instead add a markdown cell in the notebook stating the actual number and that the criterion was not met, and flag this to the user before continuing.

- [ ] **Step 2: Append the cell** with the same source as Step 1's selection/eval code (adjust only the `is_xgb` ternaries to match — keep them, they're correct and necessary, not optional sugar).

- [ ] **Step 3: Validate (ast.parse), expect 11 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Select best-tuned model, evaluate on held-out test set"
```

---

### Task 10: Save the model artifact and verify round-trip

**Files:**
- Create: `models/review_score_model.pkl`
- Modify: `notebooks/04_modeling_review_score.ipynb` (append final cell)

**Interfaces:**
- Consumes: `best_pipeline`, `best_model_name`, `is_xgb` (Task 9).

- [ ] **Step 1: Create the models/ directory**

Run: `mkdir -p "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\models"` (Bash) or equivalent — confirm with `ls models/` that it exists and is empty before Step 2.

- [ ] **Step 2: Verify save/load round-trip standalone**

After Task 9's verification script has `best_pipeline` fitted in memory, append and run:

```python
import joblib
joblib.dump({"pipeline": best_pipeline, "is_xgb": is_xgb, "model_name": best_model_name},
            "../models/review_score_model.pkl")

reloaded = joblib.load("../models/review_score_model.pkl")
sample = X_test.iloc[:5]
pred_original = (best_pipeline.predict(sample) + 1) if is_xgb else best_pipeline.predict(sample)
pred_reloaded = (reloaded["pipeline"].predict(sample) + 1) if reloaded["is_xgb"] else reloaded["pipeline"].predict(sample)
assert (pred_original == pred_reloaded).all(), "Round-trip mismatch!"
print("Round-trip OK:", pred_reloaded)
```

**Why the artifact is a dict, not a bare pipeline:** the acceptance criterion says "load được bằng `joblib.load()` không lỗi" — a bare `Pipeline` satisfies that too, but a future consumer (Phase 6's predict page) needs to know whether to add 1 to predictions (XGBoost) or not (RF/LogReg). Storing `is_xgb` and `model_name` alongside the pipeline avoids that becoming tribal knowledge.

Expected: `Round-trip OK: [...]` with no `AssertionError`.

- [ ] **Step 3: Append the cell to the notebook** (same source as Step 2, with the `../models/` path — the notebook itself runs from `notebooks/`, same convention as `Import_Dataset.ipynb`'s `../data/` paths).

- [ ] **Step 4: Validate (ast.parse), expect 12 cells valid**

- [ ] **Step 5: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Save review_score_model.pkl, verify joblib round-trip"
```

(Do not commit `models/review_score_model.pkl` itself unless `.gitignore` already excludes `models/` — check `.gitignore` first; per the spec, this file is a build artifact like `data/`, likely meant to stay untracked. If `.gitignore` has no `models/` rule yet, add one before committing anything in Task 12, and ask the user to confirm rather than assuming.)

---

### Task 11: Write reports/evaluation_report.md with real numbers

**Files:**
- Create: `reports/evaluation_report.md`

**Interfaces:**
- Consumes: `test_metrics`, `best_model_name`, `rf_study.best_params`/`xgb_study.best_params`/`logreg_study.best_params` (Tasks 7-9) — all real values from the actual run, not placeholders.

- [ ] **Step 1: Write the file**

Use the **real** numbers produced in Task 9's verification run (substitute them in — do not invent numbers). Structure:

```markdown
# Evaluation Report — Model A: Review Score Prediction

## Data leakage decision
review_comment_message/review_comment_title were excluded from the feature
set. They are written by the customer at the same time as review_score and
their sentiment effectively paraphrases the label — including them would
inflate offline metrics while producing a model unusable for the stated
goal (predicting dissatisfaction before a review exists). See
docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md.

## Data
- Source: `Model_Features` view, 95,746 orders, 0 nulls.
- Class distribution: 1★=9,341 (9.8%) · 2★=2,915 (3.0%) · 3★=7,907 (8.3%) ·
  4★=18,882 (19.7%) · 5★=56,701 (59.2%).
- Split: 80/20 stratified, random_state=42 → train 76,596 / test 19,150.

## Hyperparameter tuning (Optuna, 30 trials/model, 5-fold CV F1-macro)
| Model | Best CV F1-macro | Best params |
|---|---|---|
| RandomForest | <rf_study.best_value> | <rf_study.best_params> |
| XGBoost | <xgb_study.best_value> | <xgb_study.best_params> |
| LogisticRegression | <logreg_study.best_value> | <logreg_study.best_params> |

**Selected model: <best_model_name>**

## Held-out test set results (never seen during tuning)
- Accuracy: <test_metrics['accuracy']>
- F1-macro: <test_metrics['f1_macro']> (acceptance criterion: > 0.35 — <PASS/FAIL>)
- AUC-OvR (macro): <test_metrics['auc_ovr']>
- Per-class F1: <test_metrics['per_class_f1']>

## Interpretation
<Write 2-4 sentences: which classes the model struggles with (likely the
minority 2★/3★ classes given 3-8% representation), whether class_weight=
'balanced' helped, and whether the F1-macro acceptance criterion was met.
If per-class F1 for 1★/2★ is much lower than for 5★, say so explicitly —
that is the realistic, honest finding, not a flaw to hide.>
```

Replace every `<...>` with the actual values printed during Task 9's verification run.

- [ ] **Step 2: Sanity-check the report against the notebook's actual printed output**

Re-open the Task 9 verification run's terminal output (or re-run it) and diff every number in the report against it by eye. There must be zero numbers in this file that don't trace back to an actual printed value.

- [ ] **Step 3: Commit**

```bash
git add reports/evaluation_report.md
git commit -m "Write Model A evaluation report with real Optuna/test-set results"
```

---

### Task 12: Update README, `.gitignore`, full notebook re-run, final report to user

**Files:**
- Modify: `README.md`
- Modify: `.gitignore` (only if `models/` isn't already excluded — check first)
- Modify: `notebooks/04_modeling_review_score.ipynb` (no content change — full re-execution check only)

**Interfaces:** none (terminal task — wires the new artifacts into project-level docs and proves the whole notebook runs clean top-to-bottom in one shot, not just cell-by-cell in isolation).

- [ ] **Step 1: Check and update .gitignore**

Run: `grep -n "models" "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\.gitignore"`. If no match, add a `models/` line (mirroring the existing `**/data/` pattern) — ask the user to confirm before committing this specific change, since it affects what the grader can see in the repo (a `.pkl` artifact missing from git might be expected — confirm, don't assume).

- [ ] **Step 2: Update README's Cấu trúc and Setup sections**

Add to the `## Cấu trúc` bullet list: `` `models/` — model artifact đã train (review_score_model.pkl), không commit (build artifact). `` Add a new Setup step after the existing dashboard step: `7. Chạy notebooks/04_modeling_review_score.ipynb để train + lưu models/review_score_model.pkl (cần sql/08_model_features.sql đã chạy ở bước 4).`

- [ ] **Step 3: Full top-to-bottom re-execution**

Run:
```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m"
jupyter nbconvert --to notebook --execute --inplace notebooks/04_modeling_review_score.ipynb
```
Expected: completes with no `CellExecutionError`. This is the real end-to-end proof — every prior task's "verify standalone" step only proved the code in isolation; this proves the assembled notebook, in order, with no leftover variables from a different run, actually works. Expect ~15-25 minutes total runtime (3× Optuna studies dominate).

If this fails with a `NameError` for a variable defined in an earlier task's cell, that means a cell got appended in the wrong order or with a wrong variable name somewhere in Tasks 3-10 — go back and fix the specific cell via the same JSON-editing technique, re-run Step 3, do not patch around it by redefining the variable in a later cell.

- [ ] **Step 4: Confirm the saved artifact matches the final run**

```
python -c "
import joblib
m = joblib.load('models/review_score_model.pkl')
print(m['model_name'], type(m['pipeline']).named_steps if hasattr(m['pipeline'], 'named_steps') else m['pipeline'])
"
```
Expected: prints the selected model name and the pipeline's step names (`pre`, `clf`), no error.

- [ ] **Step 5: Commit**

```bash
git add README.md .gitignore notebooks/04_modeling_review_score.ipynb
git commit -m "Phase 5 Model A complete: update README, full notebook re-execution verified"
```

- [ ] **Step 6: Report to user**

Summarize: final selected model + its real test F1-macro/Accuracy/AUC, whether the acceptance criterion passed, the per-class F1 breakdown (call out which class is weakest), and the file list (`sql/08_model_features.sql`, `notebooks/04_modeling_review_score.ipynb`, `models/review_score_model.pkl`, `reports/evaluation_report.md`).

---

## Self-Review Notes

- **Spec coverage:** every section of the design spec (leakage decision, feature table, split, preprocessing, 3 algorithms, Optuna search spaces, selection rule, acceptance criterion, all 4 artifacts) maps to a task above. The spec's "Open risk" (minority-class F1) is explicitly carried into Task 9's per-class F1 and Task 11's interpretation section — not dropped.
- **Type/name consistency checked:** `NUMERIC_COLS`/`CATEGORICAL_COLS` (Task 4) → consumed identically in `make_preprocessor()` (Task 5) → consumed identically in Tasks 6-8's objectives. `rf_study`/`rf_best_pipeline`, `xgb_study`/`xgb_best_pipeline`, `logreg_study`/`logreg_best_pipeline` (Tasks 6-8) → consumed by exact name in Task 9's `candidates` dict. `best_pipeline`/`best_model_name`/`is_xgb`/`test_metrics` (Task 9) → consumed by Tasks 10-11.
- **XGBoost 0-index offset** is called out explicitly in Tasks 7, 9, and 10 (three separate places it could silently break) rather than assumed once and forgotten.
- **No placeholders:** every code block is complete and runnable as shown; Task 11 is the one place with `<...>` template slots, and Step 1/Step 2 of that task explicitly require substituting real, verified numbers before committing — this is documented as a required substitution, not left as an unresolved TODO.
