# Tài Liệu Kiến Trúc Pipeline — Olist E-Commerce (As-Built)

> **Dự án:** Brazilian E-Commerce (Olist) — pipeline Data Science end-to-end.
> **Tài liệu này mô tả:** kiến trúc và cấu trúc thư mục **thực tế** của dự án sau khi
> hoàn thiện — vai trò từng tầng, từng folder, từng file, và ranh giới trách nhiệm
> giữa SQL Server và Python.
>
> Đối tượng đọc: người review code / kỹ thuật. Cần giải thích bình dân xem
> [`GIAI_THICH_DU_AN.md`](../GIAI_THICH_DU_AN.md); cần số liệu model xem
> [`reports/evaluation_report.md`](../reports/evaluation_report.md).

---

## 1. Mục tiêu

Xây một pipeline hoàn chỉnh đi từ **9 file CSV thô** (Kaggle) tới **sản phẩm dùng được**
(REST API + dashboard), trong đó:

- **SQL Server** đảm nhận toàn bộ tầng dữ liệu: nạp, làm sạch, và đóng gói business
  logic thành các VIEW.
- **Python** đảm nhận tầng Machine Learning, phân tích, trực quan hóa và phục vụ.

Hai bài toán nghiệp vụ được giải quyết:
1. **Dự đoán đơn sắp bị review tiêu cực** (≤3★) *trước khi* khách chấm sao → can thiệp sớm.
2. **Phân cụm khách hàng** (RFM) → chăm sóc đúng nhóm.

---

## 2. Sơ đồ kiến trúc tổng thể

```
┌─────────────────────────────────────────────────────────────────┐
│  9 CSV thô (data/)                                                │
└───────────────┬─────────────────────────────────────────────────┘
                │  notebook 00_import_dataset → BULK load
                ▼
┌─────────────────────────────────────────────────────────────────┐
│  TẦNG DỮ LIỆU — SQL Server (DB: ADY201m_Project_AI2012)          │
│   00 ingest check → 01 keys (PK/FK)                              │
│   02–06 data cleaning (mỗi bảng 1 script) → Cleaned_* views      │
│   07_views/  → Analysis views (Revenue, Delivery, RFM, Payment)  │
│   08_model_features → Model_Features (95.746 đơn, 1 dòng/đơn)     │
└───────────────┬─────────────────────────────────────────────────┘
                │  src/db.py  →  pd.read_sql()   (chỉ ĐỌC view sạch)
                ▼
┌─────────────────────────────────────────────────────────────────┐
│  TẦNG LOGIC + ML — Python (src/ + notebooks/)                    │
│   src/  : module dùng chung (db, extract, features, train, ...)  │
│   nb/   : EDA (01–03), modeling (04–05), chẩn đoán/cải tiến (06–08)│
│   → artifacts: models/*.pkl                                      │
└───────────────┬─────────────────────────────────────────────────┘
                │  load_model() — tái dùng logic src/, không viết lại
                ▼
┌─────────────────────────────────────────────────────────────────┐
│  TẦNG SẢN PHẨM — Python                                          │
│   server/      : FastAPI REST API + Streamlit demo (MLOps)        │
│   dashboard/  : Streamlit multi-page (Overview, Map, Payments)   │
└─────────────────────────────────────────────────────────────────┘
```

---

## 3. Nguyên tắc thiết kế cốt lõi

1. **Tách tầng rõ ràng:** SQL lo *data quality + business logic*; Python lo *ML + presentation*.
   Không làm sạch dữ liệu bằng pandas trong pipeline chính (`dropna`/`fillna` chỉ dùng
   trong preprocessing ML có kiểm soát, không phải để "vá" data thô).
2. **Raw data bất khả xâm phạm:** 9 CSV gốc không bao giờ bị sửa — luôn là điểm khôi phục.
3. **Một nguồn sự thật cho mỗi việc:** kết nối DB chỉ ở [`src/db.py`](../src/db.py);
   feature engineering chỉ ở [`src/features.py`](../src/features.py); notebook/dashboard/API
   đều **import lại** chứ không copy logic.
4. **VIEW là lớp abstraction:** mọi nơi chỉ `SELECT * FROM <view>`; đổi cách tính chỉ sửa VIEW.
5. **Đánh số file theo thứ tự chạy:** nhìn tên là biết chạy gì trước.
6. **Tránh data leakage:** model chỉ dùng thông tin *known-at-prediction-time* (bỏ cột review comment).

---

## 4. Cây thư mục dự án (thực tế)

```
ADY201m/
├── data/                      # 9 CSV thô + output phụ (gitignored)
│
├── sql/                       # TẦNG DỮ LIỆU — chạy theo số thứ tự
│   ├── 00_ingest_check.sql        # kiểm tra row count / NULL sau khi nạp
│   ├── 01_setup_and_keys.sql      # PK/FK, ràng buộc khóa
│   ├── 02_data_cleaning_orders.sql
│   ├── 03_data_cleaning_customers.sql
│   ├── 04_data_cleaning_payments.sql
│   ├── 05_data_cleaning_items.sql
│   ├── 06_data_cleaning_reviews.sql   # dedup review, giữ bản mới nhất
│   ├── 07_views/                  # Analysis Views (5 view nghiệp vụ)
│   │   ├── revenue_analysis.sql
│   │   ├── delivery_tracking.sql
│   │   ├── rfm_aggregation.sql
│   │   ├── rfm_segments.sql
│   │   └── payment_methods.sql
│   ├── 08_model_features.sql      # gom đặc trưng cho ML → Model_Features
│   └── type_parsing/              # helper ép kiểu (date/numeric) + diagnostic
│
├── src/                       # TẦNG LOGIC dùng chung (10 module)
│   ├── db.py                      # SQLAlchemy engine (Windows Auth)
│   ├── clean.py                   # chạy toàn bộ SQL cleaning bằng 1 lệnh
│   ├── extract.py                 # query VIEW → DataFrame
│   ├── features.py                # preprocessing + engineer_features (22 đặc trưng)
│   ├── train_model.py             # train + tuning (Optuna + CV)
│   ├── evaluate.py                # metrics, threshold theo chi phí
│   ├── segment.py                 # KMeans / RFM (Model B)
│   ├── predict.py                 # giao diện dự đoán thống nhất
│   ├── diagnostics.py             # overfit/underfit, learning curve
│   └── interpret.py               # SHAP (TreeSHAP)
│
├── notebooks/                 # TẦNG PHÂN TÍCH (10 notebook)
│   ├── 00_connect_sql_server.ipynb   # setup kết nối
│   ├── 00_import_dataset.ipynb       # nạp 9 CSV vào SQL Server
│   ├── 01_EDA.ipynb                  # khám phá tổng quan
│   ├── 02_customer_map.ipynb         # bản đồ địa lý khách hàng
│   ├── 03_payments.ipynb             # phân tích thanh toán
│   ├── 04_modeling_review_score.ipynb# Model A (review/dissatisfaction)
│   ├── 05_clustering_kmeans.ipynb    # Model B (KMeans RFM)
│   ├── 06_overfit_underfit_check.ipynb
│   ├── 07_model_a_interpretability.ipynb
│   └── 08_clustering_improve.ipynb   # cải tiến Model B (log-transform)
│
├── models/                    # Artifacts .pkl (gitignored)
│   ├── dissatisfaction_model.pkl     # Model A chính (nhị phân)
│   ├── review_score_model.pkl        # Model A phụ (5-class)
│   ├── kmeans_model.pkl              # Model B (RFM thô)
│   └── kmeans_log_model.pkl          # Model B (log-transform, dùng cho API)
│
├── server/                     # TẦNG SẢN PHẨM — MLOps
│   ├── api.py                     # FastAPI REST API (4 endpoint)
│   └── streamlit_demo.py          # form demo dự đoán trực tiếp
│
├── dashboard/                 # TẦNG SẢN PHẨM — báo cáo
│   ├── app.py                     # entry: sidebar filter → session_state
│   ├── pages/
│   │   ├── 1_overview.py
│   │   ├── 2_customer_map.py
│   │   └── 3_payments.py
│   └── utils/
│       ├── db.py                  # load_table / load_view (+ cache)
│       └── charts.py              # hàm vẽ tái sử dụng
│
├── reports/
│   ├── audit_report.txt           # chất lượng dữ liệu
│   └── evaluation_report.md       # số liệu model đầy đủ
├── docs/
│   └── olist_pipeline_report.md   # (file này)
├── .env / .env.example        # connection string (gitignored)
├── requirements.txt
└── README.md
```

---

## 5. Chi tiết từng tầng

### 5.1. Tầng dữ liệu — `sql/`

Chạy tuần tự theo số thứ tự (nên dùng [`src/clean.py`](../src/clean.py): `python -m src.clean`
chạy hết `00`→`08` bằng 1 lệnh).

| File / thư mục | Vai trò |
|---|---|
| `00_ingest_check.sql` | Xác nhận 9 bảng nạp đủ/đúng (row count, % NULL, duplicate key). |
| `01_setup_and_keys.sql` | Khai báo PRIMARY KEY / FOREIGN KEY liên kết các bảng. |
| `02`–`06_data_cleaning_*.sql` | Làm sạch **theo từng bảng** (orders, customers, payments, items, reviews): ép kiểu datetime, chuẩn hóa, dedup review. Mỗi script sinh ra một **Cleaned View** (`Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Payments`, `Cleaned_Orders_Items`, `Cleaned_Order_Reviews`). |
| `07_views/` | **5 Analysis View** đóng gói business logic, build trên các Cleaned View. |
| `08_model_features.sql` | Gom tất cả thành bảng đặc trưng `Model_Features` — 95.746 đơn, 1 dòng/đơn, là đầu vào ML. |
| `type_parsing/` | Helper ép kiểu ngày/số an toàn + `diagnostic_check` kiểm tra. |

**5 Analysis View (`07_views/`):**

| VIEW | Nội dung |
|---|---|
| `Revenue_Analysis` | Doanh thu theo tháng/quý, số đơn, AOV. |
| `Delivery_Tracking` | Thời gian giao trung bình theo bang, tỷ lệ giao đúng hẹn. |
| `RFM_Aggregation` | Recency / Frequency / Monetary thô cho từng khách (không có nhãn segment). |
| `RFM_Segments` | Build trên `RFM_Aggregation`, thêm điểm R/F/M + nhãn segment. |
| `Payment_Methods_Analysis` | Phân bố loại thanh toán, số kỳ trả góp trung bình. |

> **Lưu ý kế thừa:** dùng `RFM_Aggregation` khi cần giá trị R/F/M gốc (đầu vào KMeans);
> dùng `RFM_Segments` khi cần nhãn/lọc theo segment (chart, dashboard).

### 5.2. Tầng logic dùng chung — `src/`

Mỗi module làm đúng một việc (Single Responsibility). Notebook / dashboard / API chỉ
**gọi** các hàm này.

| Module | Vai trò |
|---|---|
| `db.py` | Engine SQLAlchemy (DB `ADY201m_Project_AI2012`, Windows Auth, ODBC Driver 17), `get_engine()` cache 1 lần; helper `load_table` / `load_view` / `run_query`. |
| `clean.py` | Chạy toàn bộ SQL cleaning `00`→`08` bằng 1 lệnh. |
| `extract.py` | Query VIEW → DataFrame (tách tầng data access). |
| `features.py` | Preprocessing (ColumnTransformer: impute+scale numeric, one-hot categorical) + `engineer_features` tạo 22 đặc trưng, xử lý imbalance. |
| `train_model.py` | Train + dò tham số (Optuna TPE + StratifiedKFold CV). |
| `evaluate.py` | Metrics, confusion matrix, chọn ngưỡng theo chi phí. |
| `segment.py` | Model B — KMeans trên RFM. |
| `predict.py` | Giao diện dự đoán thống nhất (`load_model`, `predict_dissatisfaction`, `predict_review_score`, `assign_cluster`) cho cả dashboard và API. |
| `diagnostics.py` | Kiểm tra overfit/underfit, learning curve. |
| `interpret.py` | Giải thích model bằng SHAP (TreeSHAP sẵn trong XGBoost). |

### 5.3. Tầng phân tích — `notebooks/`

Notebook chỉ chứa: import, gọi hàm `src/`, vẽ chart, in kết quả — logic nặng đã ở `src/`.

| Nhóm | Notebook | Vai trò |
|---|---|---|
| Setup | `00_connect_sql_server`, `00_import_dataset` | Kết nối + nạp 9 CSV (chạy 1 lần). |
| EDA | `01_EDA`, `02_customer_map`, `03_payments` | Khám phá dữ liệu + trực quan hóa. |
| Modeling | `04_modeling_review_score`, `05_clustering_kmeans` | Train Model A + Model B. |
| Chẩn đoán / cải tiến | `06_overfit_underfit_check`, `07_model_a_interpretability`, `08_clustering_improve` | Kiểm tra sức khỏe Model A, SHAP, cải tiến Model B. |

### 5.4. Tầng mô hình — `models/`

| Artifact | Mô tả |
|---|---|
| `dissatisfaction_model.pkl` | **Model A chính** — phân loại nhị phân "không hài lòng" (review ≤3★). |
| `review_score_model.pkl` | Model A phụ — dự đoán 1–5★ (5-class). |
| `kmeans_model.pkl` | Model B — KMeans trên RFM thô. |
| `kmeans_log_model.pkl` | Model B cải tiến (log-transform) — **bản dùng cho API**. |

> Bài toán 5-class chạm trần (F1-macro 0.304) nên được **reframe** sang nhị phân làm
> deliverable chính (đạt mốc). Chi tiết số liệu: [`evaluation_report.md`](../reports/evaluation_report.md).

### 5.5. Tầng sản phẩm — `server/` & `dashboard/`

**`server/` — MLOps (FastAPI):** đóng gói model thành REST API; tái dùng
`src.features` + `src.predict`, không viết lại logic. 4 endpoint:

| Endpoint | Chức năng |
|---|---|
| `GET /health` | Kiểm tra API sống + model nào đã nạp. |
| `POST /predict/dissatisfaction` | Đơn hàng → xác suất bị review tiêu cực + mức rủi ro. |
| `POST /predict/review-score` | Đơn hàng → dự đoán số sao 1–5. |
| `POST /predict/segment` | R/F/M → cụm khách + tên segment (suy ra từ tâm cụm, không hard-code). |

`streamlit_demo.py`: form bấm thử trực tiếp các endpoint trên.

**`dashboard/` — Streamlit multi-page:** `app.py` là entry point, dựng sidebar filter
(khoảng ngày, bang) → lưu vào `session_state` → chuyển sang trang `1_overview`. Ba trang:
`1_overview`, `2_customer_map`, `3_payments`. Hàm dùng chung ở `utils/` (`db.py` đọc
table/view có cache, `charts.py` vẽ chart).

> Dữ liệu dashboard luôn đọc từ SQL Server qua `utils/db.py` — không hardcode DataFrame.
> Chạy: `cd dashboard && streamlit run app.py`.

### 5.6. `reports/` & `docs/`

| File | Vai trò |
|---|---|
| `reports/audit_report.txt` | Báo cáo chất lượng dữ liệu (row count, NULL, phân bố). |
| `reports/evaluation_report.md` | Số liệu model đầy đủ (Model A + B). |
| `docs/olist_pipeline_report.md` | Tài liệu kiến trúc này. |

---

## 6. Phân chia trách nhiệm SQL vs Python

| Tác vụ | SQL Server | Python |
|---|---|---|
| Nạp 9 CSV thô | ✅ (notebook `00_import_dataset`) | — |
| Kiểm tra NULL / duplicate / row count | ✅ `00_ingest_check` | — |
| PK/FK, ép datetime, dedup, dịch category | ✅ `01`–`06` | — |
| Tính doanh thu / delivery / RFM / payment | ✅ Analysis Views | — |
| Gom bảng đặc trưng cho ML | ✅ `08_model_features` | — |
| Train/test split, scale, one-hot | — | ✅ `features.py` |
| Tuning + train model | — | ✅ `train_model.py`, `segment.py` |
| Đánh giá, chẩn đoán, SHAP | — | ✅ `evaluate.py`, `diagnostics.py`, `interpret.py` |
| Dự đoán trực tiếp | — | ✅ `predict.py`, `server/api.py` |
| Trực quan hóa / dashboard | — | ✅ notebooks + `dashboard/` |

**Quy tắc phán xét nhanh:** logic viết được bằng SQL thuần → để SQL (dễ audit, dễ debug);
cần numpy/sklearn/xgboost → Python; lưỡng lự → SQL.

---

## 7. Luồng chạy end-to-end

```
1. pip install -r requirements.txt
2. Tạo DB trên SQL Server, copy .env.example → .env (chỉnh DB_SERVER nếu cần)
3. notebook 00_import_dataset      → nạp 9 CSV vào SQL Server
4. python -m src.clean            → chạy SQL 00→08 (clean + views + features)
5. notebook 04, 05, 08            → train, sinh models/*.pkl
6. uvicorn server.api:app --reload → bật REST API (http://127.0.0.1:8000/docs)
7. cd dashboard && streamlit run app.py  → bật dashboard
```

---

*Stack: SQL Server · Python · pandas · scikit-learn · XGBoost · Optuna · SHAP · FastAPI · Streamlit · plotly · folium*
