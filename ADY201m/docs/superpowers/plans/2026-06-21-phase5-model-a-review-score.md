# Phase 5 Model A (Review Score Prediction) — Implementation Plan

> **Cho agentic worker:** SUB-SKILL BẮT BUỘC: dùng superpowers:subagent-driven-development (khuyến nghị) hoặc superpowers:executing-plans để triển khai plan này theo từng task. Các bước dùng cú pháp checkbox (`- [ ]`) để theo dõi.

**Goal (Mục tiêu):** Xây một classifier không leakage, tune bằng Optuna, dự đoán `review_score` (1-5★) cho một đơn Olist đã giao, và đóng gói thành một artifact reload được duy nhất (`models/review_score_model.pkl`).

**Architecture (Kiến trúc):** Một SQL view mới (`Model_Features`) ráp một dòng feature cho mỗi đơn từ các view `Cleaned_*` sẵn có. Một Jupyter notebook mới (`notebooks/04_modeling_review_score.ipynb`) load view đó, tạo thêm 2 derived feature bằng pandas, split 80/20 stratified, tune 3 algorithm bằng Optuna (objective = CV F1-macro), chọn cái tốt nhất, đánh giá một lần trên test set được giữ riêng, và lưu `sklearn.Pipeline` thắng cuộc (preprocessing + classifier đóng gói chung) bằng `joblib`.

**Tech Stack:** SQL Server (sẵn có), Python: `pandas`, `scikit-learn`, `xgboost`, `optuna`, `joblib`, `numpy` (dependency mới), `src.db` (connector dùng chung sẵn có).

**Spec:** `docs/superpowers/specs/2026-06-21-phase5-model-a-review-score-design.md` — đọc cái này trước để hiểu *vì sao* của mọi lựa chọn bên dưới (đặc biệt là quyết định data-leakage với review text).

## Global Constraints (Ràng buộc chung)

- Không dùng `review_comment_message`/`review_comment_title` làm input cho model (data leakage — xem spec).
- Split train/test 80/20, `stratify=review_score`, `random_state=42` ở mọi nơi có thể đặt random_state.
- `class_weight='balanced'` (RandomForest, LogisticRegression) / `sample_weight` nghịch đảo tần suất (XGBoost).
- Optuna: `n_trials=30` mỗi algorithm, objective = F1-macro trung bình qua `StratifiedKFold(n_splits=5, shuffle=True, random_state=42)` chỉ trên phần train — test set không bao giờ được dính vào tuning.
- Mọi thay đổi SQL/Python trong plan này phải được verify bằng cách chạy thật trên live SQL Server (`ADY201m_Project_AI2012`) qua `src.db.get_engine()` — dự án này không có mock/test DB. Báo cáo số thật, không bao giờ dùng placeholder.
- Acceptance criterion (từ `docs/olist_pipeline_report.md`): F1-macro trên test set > 0.35. Nếu không đạt, báo cáo trung thực trong `reports/evaluation_report.md` — không chỉnh sửa cho tới khi nó "đạt".

---

### Task 1: Thêm ML dependencies vào requirements.txt

**Files:**
- Sửa: `requirements.txt`

**Interfaces:**
- Tạo ra: một môi trường Python mà `import sklearn, xgboost, optuna, joblib, numpy` đều thành công — mọi task sau đều phụ thuộc vào cái này.

- [ ] **Step 1: Thêm các dependency mới**

Đọc file hiện tại trước, rồi thêm 5 dòng này vào cuối (không sắp xếp lại/định dạng lại 9 dòng có sẵn):

```
scikit-learn
xgboost
optuna
joblib
numpy
```

- [ ] **Step 2: Cài chúng**

Chạy: `cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m" && pip install -r requirements.txt`
Kỳ vọng: mọi package cài không lỗi (scikit-learn/xgboost/optuna/joblib/numpy hiện trong output là "Successfully installed..." hoặc "Requirement already satisfied").

- [ ] **Step 3: Verify imports**

Chạy:
```
python -c "import sklearn, xgboost, optuna, joblib, numpy; print(sklearn.__version__, xgboost.__version__, optuna.__version__)"
```
Kỳ vọng: in ra 3 chuỗi version, không có `ModuleNotFoundError`.

- [ ] **Step 4: Commit**

```bash
git add requirements.txt
git commit -m "Add scikit-learn, xgboost, optuna, joblib, numpy for Phase 5 modeling"
```

---

### Task 2: Tạo SQL view `Model_Features`

**Files:**
- Tạo: `sql/08_model_features.sql`

**Interfaces:**
- Tạo ra: SQL Server view `Model_Features` với các cột `order_id, delivery_days, delivery_delay_days, order_month, price, freight_value, item_count, seller_count, payment_type, payment_installments, customer_state, seller_state, product_category, review_score` — mọi task sau trong plan này đọc từ view này bằng đúng các tên cột đó.
- Tiêu thụ: các view sẵn có `Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Items`, `Cleaned_Orders_Payments`, `Cleaned_Order_Reviews`, và các raw table `olist_sellers_dataset`, `olist_products_dataset`, `product_category_name_translation`.

- [ ] **Step 1: Viết file view**

Tạo `sql/08_model_features.sql` với đúng nội dung này:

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

- [ ] **Step 2: Tạo view trên live DB**

Chạy:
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
Output kỳ vọng: `Model_Features created`, không có traceback.

- [ ] **Step 3: Verify row count, không fan-out, không null**

Chạy:
```
python -c "
from src.db import load_view
df = load_view('Model_Features')
print('rows:', len(df), '| distinct order_id:', df['order_id'].nunique())
print(df.isnull().sum().sum(), 'total nulls')
print(df['review_score'].value_counts().sort_index())
"
```
Kỳ vọng: `rows: 95746 | distinct order_id: 95746`, `0 total nulls`, và phân bố review_score `1: 9341, 2: 2915, 3: 7907, 4: 18882, 5: 56701` (đúng các con số này đã được validate trực tiếp lúc design — nếu khác đi nghĩa là có gì đó thay đổi ở thượng nguồn và phải điều tra trước khi tiếp tục, không bỏ qua).

- [ ] **Step 4: Thêm view vào docstring của src/db.py + load_all_tables**

Sửa `src/db.py`: trong docstring của `load_view()`, thêm `Model_Features` vào danh sách Analysis Views. Trong dict `views` của `load_all_tables()`, thêm `"model_features": "Model_Features"`.

- [ ] **Step 5: Commit**

```bash
git add sql/08_model_features.sql src/db.py
git commit -m "Add Model_Features view for Phase 5 review-score modeling"
```

---

### Task 3: Setup notebook — load data, ghi lại quyết định leakage

**Files:**
- Tạo: `notebooks/04_modeling_review_score.ipynb`

**Interfaces:**
- Tạo ra: một notebook với một markdown cell giải thích quyết định leakage, và một code cell để lại một DataFrame tên `df` trong bộ nhớ với 14 cột từ `Model_Features`. Task 4 tiêu thụ `df`.
- Tiêu thụ: `src.db.get_engine` (cùng pattern với `01_EDA.ipynb`: `import sys; sys.path.append(".."); from src.db import get_engine`).

- [ ] **Step 1: Verify đoạn load code đứng độc lập trước**

Trước khi đụng vào notebook, chạy đoạn này như một script vứt đi để xác nhận nó chạy được (dự án này không có notebook test runner — code của mỗi cell phải được chứng minh chạy được trên live DB trước khi đưa vào notebook, cùng pattern đã dùng để fix `01_EDA.ipynb` đầu dự án này):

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
Kỳ vọng: `(95746, 14)` và một danh sách dtype khớp với các cột ở Task 2 Step 3.

- [ ] **Step 2: Dựng file notebook**

Chạy script Python này (dùng kỹ thuật dựng JSON không cần `nbformat` đã thiết lập sẵn trong dự án này để build/sửa notebook):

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

Chạy:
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
Kỳ vọng: `OK: 2 cells valid`

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Start Model A notebook: load Model_Features, document leakage decision"
```

---

### Task 4: Feature engineering + train/test split

**Files:**
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell)

**Interfaces:**
- Tiêu thụ: `df` (từ Task 3, các cột liệt kê ở Task 2).
- Tạo ra: `X_train, X_test, y_train, y_test` (pandas DataFrame/Series), cùng với các list cấp module `NUMERIC_COLS` và `CATEGORICAL_COLS` — `ColumnTransformer` của Task 5 tiêu thụ hai list này bằng đúng tên.

- [ ] **Step 1: Verify đoạn feature engineering + split độc lập**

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
Kỳ vọng: `train: (76596, 14) | test: (19150, 14)` và hai bản in normalized value_counts phải gần như giống hệt nhau (xác nhận stratification chạy đúng — cả hai split đều có ~9.8% 1★, ~3.0% 2★, ~8.3% 3★, ~19.7% 4★, ~59.2% 5★).

- [ ] **Step 2: Append cell vào notebook**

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

- [ ] **Step 3: Validate JSON + syntax (cùng check như Task 3 Step 3)**

Chạy lại snippet validate `ast.parse` từ Task 3 Step 3. Kỳ vọng: `OK: 3 cells valid`.

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Add feature engineering (freight_ratio, same_state) and stratified split"
```

---

### Task 5: Preprocessing pipeline + helper class weights

**Files:**
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell)

**Interfaces:**
- Tiêu thụ: `NUMERIC_COLS`, `CATEGORICAL_COLS`, `X_train`, `y_train` (Task 4).
- Tạo ra: một hàm `make_preprocessor()` trả về một `ColumnTransformer` chưa fit, và một hàm `xgb_sample_weights(y)` trả về một `numpy.ndarray` weight cho từng dòng — Task 6, 7, 8 mỗi cái gọi `make_preprocessor()` mới (sklearn transformer là stateful một khi đã fit, không bao giờ share một instance đã fit qua nhiều pipeline) và Task 7 gọi `xgb_sample_weights`.

- [ ] **Step 1: Verify độc lập**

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
Kỳ vọng: `transformed shape: (76596, N)` với N = 8 numeric + độ rộng one-hot (không có N cố định kỳ vọng — cardinality của categorical quyết định nó; chỉ cần xác nhận không lỗi và là một mảng 2D). `sample_weight shape: (76596,)` và 5 giá trị weight distinct (một cho mỗi class), weight nhỏ nhất ứng với class đa số 5★ và lớn nhất ứng với class thiểu số 2★.

- [ ] **Step 2: Append cell**

Dùng cùng pattern append bằng hàm `cell()` như Task 4 Step 2 (load `nb`, append, dump), với source này:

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

- [ ] **Step 3: Validate (check ast.parse), kỳ vọng 4 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Add shared preprocessing pipeline and XGBoost sample-weight helper"
```

---

### Task 6: Optuna tuning — RandomForest

**Files:**
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell)

**Interfaces:**
- Tiêu thụ: `make_preprocessor()` (Task 5), `X_train`, `y_train` (Task 4).
- Tạo ra: biến `rf_study` (`optuna.Study`), `rf_best_pipeline` (`sklearn.Pipeline` chưa fit với hyperparameter thắng cuộc đã gắn vào) — Task 9 tiêu thụ `rf_study.best_value` và `rf_best_pipeline` bằng đúng các tên này.

- [ ] **Step 1: Verify độc lập (kỳ vọng chạy mất vài phút — 30 trials × 5-fold CV trên ~76K dòng)**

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
Kỳ vọng: in ra một best CV F1-macro (một float, có thể trong khoảng 0.3-0.5 do class imbalance — báo cáo đúng cái lần chạy thực tế cho ra) và một dict gồm 3 best hyperparameter. Không exception.

- [ ] **Step 2: Append cell** (cùng pattern append bằng `cell()`). Source của cell là đoạn `rf_objective`/`rf_study` ở trên, bỏ phần re-derive `df`/`X_train`/v.v. (chúng đã tồn tại ở cell trước trong notebook), cộng thêm phần build `rf_best_pipeline` từ params thắng cuộc:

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

Đồng thời thêm một import cell TRƯỚC cell này (hoặc mở rộng import cell của Task 5) cho: `import optuna`, `from sklearn.pipeline import Pipeline`, `from sklearn.ensemble import RandomForestClassifier`, `from sklearn.model_selection import StratifiedKFold, cross_val_score`, và ngay sau imports: `optuna.logging.set_verbosity(optuna.logging.WARNING)`.

- [ ] **Step 3: Validate (ast.parse), kỳ vọng 6 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Tune RandomForest with Optuna (30 trials, 5-fold CV F1-macro)"
```

---

### Task 7: Optuna tuning — XGBoost

**Files:**
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell)

**Interfaces:**
- Tiêu thụ: `make_preprocessor()`, `xgb_sample_weights()` (Task 5), `X_train`, `y_train` (Task 4).
- Tạo ra: `xgb_study`, `xgb_best_pipeline` — cùng hình dạng với output của Task 6, được Task 9 tiêu thụ.

- [ ] **Step 1: Verify độc lập**

Cùng harness như Task 6 Step 1, nhưng objective trở thành:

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

**Vì sao XGBoost không thể tái dùng `cross_val_score` trực tiếp như Task 6:** `XGBClassifier.fit()` cần truyền argument `sample_weight=` rõ ràng theo từng fold (không có param `class_weight=` ở constructor), và XGBoost yêu cầu label phải là `0..n_classes-1`, nhưng `review_score` là `1..5` — cả hai điều này cần xử lý thủ công theo từng fold, mà `cross_val_score` không expose ra. Chạy bước verify này và xác nhận nó hoàn tất không exception trước khi viết cell vào notebook — kỳ vọng chạy vài phút, tương tự Task 6.

- [ ] **Step 2: Append cell.** Source = đoạn `xgb_objective`/`xgb_study` ở trên cộng phần build `xgb_best_pipeline`:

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

Thêm `from xgboost import XGBClassifier` và `from sklearn.metrics import f1_score` vào cell imports dùng chung.

**Quan trọng — XGBoost label offset:** `xgb_best_pipeline` dựng như trên sẽ dự đoán label `0..4`, không phải `1..5`. Task 9 phải cộng 1 lại khi tính dự đoán test-set của XGBoost. Ghi lại điều này bằng một code comment trong cell của Task 9 — đừng để nó thành một giả định ngầm, không được ghi lại.

- [ ] **Step 3: Validate (ast.parse), kỳ vọng 8 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Tune XGBoost with Optuna (30 trials, manual 5-fold CV with sample weights)"
```

---

### Task 8: Optuna tuning — Logistic Regression

**Files:**
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell)

**Interfaces:**
- Tiêu thụ: `make_preprocessor()` (Task 5), `X_train`, `y_train` (Task 4).
- Tạo ra: `logreg_study`, `logreg_best_pipeline` — cùng hình dạng với Task 6/7, được Task 9 tiêu thụ.

- [ ] **Step 1: Verify độc lập**

Cùng pattern harness như Task 6, objective:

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

Runtime kỳ vọng: nhanh hơn Task 6/7 (LogisticRegression rẻ), nhưng `solver='saga'` có thể chậm hội tụ trên dữ liệu one-hot-encoded sparse với `max_iter=2000` — nếu một trial nào đó ném `ConvergenceWarning`, điều đó ổn (không phải lỗi), nhưng nếu một trial mất hơn ~30s, hãy ghi chú lại; đừng để nó âm thầm treo quá vài phút tổng cộng.

- [ ] **Step 2: Append cell.** Source = đoạn code ở trên cộng `logreg_best_pipeline`:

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

Thêm `from sklearn.linear_model import LogisticRegression` vào cell imports dùng chung.

- [ ] **Step 3: Validate (ast.parse), kỳ vọng 10 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Tune LogisticRegression with Optuna (30 trials, 5-fold CV)"
```

---

### Task 9: Chọn model, fit cuối cùng, đánh giá trên held-out test

**Files:**
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell)

**Interfaces:**
- Tiêu thụ: `rf_study`/`rf_best_pipeline` (Task 6), `xgb_study`/`xgb_best_pipeline` (Task 7), `logreg_study`/`logreg_best_pipeline` (Task 8), `X_train`/`X_test`/`y_train`/`y_test` (Task 4).
- Tạo ra: `best_model_name` (str), `best_pipeline` (`Pipeline` đã fit), `test_metrics` (dict với key `accuracy`, `f1_macro`, `auc_ovr`, `per_class_f1` — một dict `{class_label: f1}`) — Task 10 lưu `best_pipeline`, Task 11 đọc `test_metrics` và `best_model_name` để viết evaluation report.

- [ ] **Step 1: Verify độc lập**

Chạy toàn bộ logic so-sánh-pipeline-và-đánh-giá từ đầu tới cuối (đoạn này re-derive `rf_study`/`xgb_study`/`logreg_study` từ đầu bằng cách chạy đúng đoạn verify của Task 6-8 trước, rồi mới tới đoạn selection/eval bên dưới — đúng, cái này chạy lại ~10-20 phút tuning; đó là điều dự kiến, đây là smoke test toàn pipeline trước khi commit phiên bản notebook):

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

Chạy nó (qua cùng pattern script độc lập `python -c` như các task trước, với toàn bộ code của Task 4-8 prepend phía trước — đây là task duy nhất mà script verify độc lập dài; điều đó ổn, dán hết vào một file `.py` bằng tool Write, chạy bằng `python that_file.py`, rồi xóa file vứt đi).

Kỳ vọng: `test_metrics['f1_macro']` là một float thật. **Kiểm tra nó với acceptance criterion (> 0.35) ngay tại đây** — nếu không đạt, không được tiếp tục sang Task 10/11 với tuyên bố "đạt"; thay vào đó thêm một markdown cell trong notebook ghi rõ con số thực tế và rằng criterion không đạt, và báo cho user trước khi tiếp tục.

- [ ] **Step 2: Append cell** với cùng source như đoạn selection/eval ở Step 1 (chỉ chỉnh các ternary `is_xgb` cho khớp — giữ chúng lại, chúng đúng và cần thiết, không phải đường cú pháp tùy chọn).

- [ ] **Step 3: Validate (ast.parse), kỳ vọng 11 cells valid**

- [ ] **Step 4: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Select best-tuned model, evaluate on held-out test set"
```

---

### Task 10: Lưu model artifact và verify round-trip

**Files:**
- Tạo: `models/review_score_model.pkl`
- Sửa: `notebooks/04_modeling_review_score.ipynb` (append cell cuối)

**Interfaces:**
- Tiêu thụ: `best_pipeline`, `best_model_name`, `is_xgb` (Task 9).

- [ ] **Step 1: Tạo thư mục models/**

Chạy: `mkdir -p "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\models"` (Bash) hoặc tương đương — xác nhận bằng `ls models/` rằng nó tồn tại và rỗng trước Step 2.

- [ ] **Step 2: Verify round-trip save/load độc lập**

Sau khi script verify của Task 9 đã có `best_pipeline` fit trong bộ nhớ, append và chạy:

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

**Vì sao artifact là một dict, không phải một pipeline trần:** acceptance criterion nói "load được bằng `joblib.load()` không lỗi" — một `Pipeline` trần cũng thỏa điều đó, nhưng một consumer tương lai (trang predict của Phase 6) cần biết có phải cộng 1 vào dự đoán hay không (XGBoost) hay không (RF/LogReg). Lưu `is_xgb` và `model_name` cùng với pipeline để tránh điều đó trở thành tri thức truyền miệng.

Kỳ vọng: `Round-trip OK: [...]` không có `AssertionError`.

- [ ] **Step 3: Append cell vào notebook** (cùng source như Step 2, với path `../models/` — bản thân notebook chạy từ `notebooks/`, cùng convention như các path `../data/` của `Import_Dataset.ipynb`).

- [ ] **Step 4: Validate (ast.parse), kỳ vọng 12 cells valid**

- [ ] **Step 5: Commit**

```bash
git add notebooks/04_modeling_review_score.ipynb
git commit -m "Save review_score_model.pkl, verify joblib round-trip"
```

(Không commit bản thân `models/review_score_model.pkl` trừ khi `.gitignore` đã loại `models/` — kiểm tra `.gitignore` trước; theo spec, file này là build artifact giống `data/`, nhiều khả năng nên để untracked. Nếu `.gitignore` chưa có rule `models/`, thêm một cái trước khi commit bất cứ gì ở Task 12, và hỏi user xác nhận chứ đừng tự giả định.)

---

### Task 11: Viết reports/evaluation_report.md với số thật

**Files:**
- Tạo: `reports/evaluation_report.md`

**Interfaces:**
- Tiêu thụ: `test_metrics`, `best_model_name`, `rf_study.best_params`/`xgb_study.best_params`/`logreg_study.best_params` (Task 7-9) — tất cả là giá trị thật từ lần chạy thực tế, không phải placeholder.

- [ ] **Step 1: Viết file**

Dùng các con số **thật** sinh ra ở lần chạy verify của Task 9 (thay vào — đừng bịa số). Cấu trúc:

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

Thay mọi `<...>` bằng giá trị thực tế in ra trong lần chạy verify của Task 9.

- [ ] **Step 2: Sanity-check report so với output thực tế của notebook**

Mở lại output terminal của lần chạy verify Task 9 (hoặc chạy lại) và đối chiếu bằng mắt từng con số trong report với nó. Phải có ZERO con số trong file này mà không truy ngược về được một giá trị đã in ra thực tế.

- [ ] **Step 3: Commit**

```bash
git add reports/evaluation_report.md
git commit -m "Write Model A evaluation report with real Optuna/test-set results"
```

---

### Task 12: Cập nhật README, `.gitignore`, chạy lại toàn notebook, báo cáo cuối cho user

**Files:**
- Sửa: `README.md`
- Sửa: `.gitignore` (chỉ khi `models/` chưa được loại — kiểm tra trước)
- Sửa: `notebooks/04_modeling_review_score.ipynb` (không đổi nội dung — chỉ check chạy lại toàn bộ)

**Interfaces:** không có (task kết thúc — đấu nối các artifact mới vào tài liệu cấp dự án và chứng minh toàn bộ notebook chạy sạch từ trên xuống dưới trong một lần, không chỉ từng cell riêng lẻ).

- [ ] **Step 1: Kiểm tra và cập nhật .gitignore**

Chạy: `grep -n "models" "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m\.gitignore"`. Nếu không khớp, thêm một dòng `models/` (theo mẫu pattern `**/data/` sẵn có) — hỏi user xác nhận trước khi commit thay đổi cụ thể này, vì nó ảnh hưởng tới cái mà người chấm thấy được trong repo (một artifact `.pkl` thiếu khỏi git có thể là điều dự kiến — xác nhận, đừng giả định).

- [ ] **Step 2: Cập nhật mục Cấu trúc và Setup của README**

Thêm vào danh sách bullet `## Cấu trúc`: `` `models/` — model artifact đã train (review_score_model.pkl), không commit (build artifact). `` Thêm một Setup step mới sau step dashboard sẵn có: `7. Chạy notebooks/04_modeling_review_score.ipynb để train + lưu models/review_score_model.pkl (cần sql/08_model_features.sql đã chạy ở bước 4).`

- [ ] **Step 3: Chạy lại toàn bộ từ trên xuống dưới**

Chạy:
```
cd "c:\Users\MYPC\OneDrive\Desktop\ADY201m_Project\ADY201m"
jupyter nbconvert --to notebook --execute --inplace notebooks/04_modeling_review_score.ipynb
```
Kỳ vọng: hoàn tất không có `CellExecutionError`. Đây là bằng chứng end-to-end thật — mỗi bước "verify standalone" của các task trước chỉ chứng minh code chạy được riêng lẻ; cái này chứng minh notebook đã ráp lại, theo thứ tự, không còn biến sót lại từ một lần chạy khác, thực sự chạy được. Kỳ vọng ~15-25 phút tổng runtime (3× Optuna study chiếm phần lớn).

Nếu nó fail với `NameError` cho một biến được định nghĩa ở cell của task trước, nghĩa là một cell bị append sai thứ tự hoặc sai tên biến ở đâu đó trong Task 3-10 — quay lại fix đúng cell đó bằng cùng kỹ thuật sửa JSON, chạy lại Step 3, đừng vá quanh bằng cách định nghĩa lại biến ở một cell sau.

- [ ] **Step 4: Xác nhận artifact đã lưu khớp với lần chạy cuối**

```
python -c "
import joblib
m = joblib.load('models/review_score_model.pkl')
print(m['model_name'], type(m['pipeline']).named_steps if hasattr(m['pipeline'], 'named_steps') else m['pipeline'])
"
```
Kỳ vọng: in ra tên model được chọn và tên các step của pipeline (`pre`, `clf`), không lỗi.

- [ ] **Step 5: Commit**

```bash
git add README.md .gitignore notebooks/04_modeling_review_score.ipynb
git commit -m "Phase 5 Model A complete: update README, full notebook re-execution verified"
```

- [ ] **Step 6: Báo cáo cho user**

Tóm tắt: model cuối cùng được chọn + F1-macro/Accuracy/AUC thật trên test của nó, có đạt acceptance criterion không, breakdown F1 theo từng class (chỉ rõ class nào yếu nhất), và danh sách file (`sql/08_model_features.sql`, `notebooks/04_modeling_review_score.ipynb`, `models/review_score_model.pkl`, `reports/evaluation_report.md`).

---

## Self-Review Notes (Ghi chú tự rà soát)

- **Spec coverage:** mọi mục của design spec (quyết định leakage, feature table, split, preprocessing, 3 algorithm, Optuna search space, quy tắc selection, acceptance criterion, cả 4 artifact) đều map tới một task ở trên. "Open risk" của spec (F1 của class thiểu số) được mang rõ ràng vào per-class F1 của Task 9 và mục interpretation của Task 11 — không bị bỏ rơi.
- **Đã check nhất quán type/tên:** `NUMERIC_COLS`/`CATEGORICAL_COLS` (Task 4) → được tiêu thụ y hệt trong `make_preprocessor()` (Task 5) → được tiêu thụ y hệt trong các objective của Task 6-8. `rf_study`/`rf_best_pipeline`, `xgb_study`/`xgb_best_pipeline`, `logreg_study`/`logreg_best_pipeline` (Task 6-8) → được tiêu thụ bằng đúng tên trong dict `candidates` của Task 9. `best_pipeline`/`best_model_name`/`is_xgb`/`test_metrics` (Task 9) → được tiêu thụ bởi Task 10-11.
- **XGBoost 0-index offset** được gọi tên rõ ràng ở Task 7, 9, và 10 (ba chỗ riêng biệt nó có thể âm thầm hỏng) thay vì giả định một lần rồi quên.
- **Không placeholder:** mọi code block đều đầy đủ và chạy được như đã trình bày; Task 11 là chỗ duy nhất có các slot template `<...>`, và Step 1/Step 2 của task đó yêu cầu rõ ràng phải thay bằng số thật, đã verify, trước khi commit — điều này được ghi là một thao tác thay-thế bắt buộc, không để lại như một TODO chưa giải quyết.
