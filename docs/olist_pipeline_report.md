# Báo Cáo Thiết Kế Pipeline Data Science
## Dự Án: Brazilian E-Commerce (Olist) — End-to-End Pipeline

> **Mục tiêu tổng quan:** Xây dựng pipeline Data Science hoàn chỉnh từ dữ liệu thô (9 bảng CSV từ Kaggle) đến sản phẩm triển khai thực tế (Streamlit Dashboard + ML Model), sử dụng SQL Server làm tầng xử lý dữ liệu và Python làm tầng Machine Learning.

---

## Mục Lục

1. [Tổng Quan Kiến Trúc](#1-tổng-quan-kiến-trúc)
2. [Cây Thư Mục Dự Án](#2-cây-thư-mục-dự-án)
3. [Phase 1 — Schema Design & Ingestion](#phase-1--schema-design--ingestion)
4. [Phase 2 — Làm Sạch Dữ Liệu bằng SQL](#phase-2--làm-sạch-dữ-liệu-bằng-sql)
5. [Phase 3 — SQL VIEWs (Tầng Transformation)](#phase-3--sql-views-tầng-transformation)
6. [Phase 4 — EDA & Trực Quan Hóa](#phase-4--eda--trực-quan-hóa)
7. [Phase 5 — Machine Learning](#phase-5--machine-learning)
8. [Phase 6 — Streamlit Dashboard](#phase-6--streamlit-dashboard)
9. [Phân Chia Trách Nhiệm SQL vs Python](#9-phân-chia-trách-nhiệm-sql-vs-python)
10. [Checklist Hoàn Thành](#10-checklist-hoàn-thành)

---

## 1. Tổng Quan Kiến Trúc

```
9 CSV files (raw)
      │
      ▼
[SQL Server — Tầng Data]
  ├── 9 bảng staging (raw data)
  ├── Cleaning: NULL, duplicate, datetime cast
  └── 6 VIEWs (transformation logic)
            │
            ▼ pd.read_sql()
[Python — Tầng ML & Visualization]
  ├── EDA & charting (notebooks)
  ├── Feature engineering (scaling, encoding)
  ├── Model training (Random Forest, XGBoost, KMeans)
  └── Artifacts (.pkl)
            │
            ▼
[Streamlit — Tầng Sản Phẩm]
  ├── Dashboard 5 trang (Revenue, Delivery, RFM, Payments, Prediction)
  └── Live prediction form
```

**Nguyên tắc thiết kế cốt lõi:**
- SQL Server chịu trách nhiệm toàn bộ data quality và business logic transformation
- Python chịu trách nhiệm statistical modeling, ML, và presentation
- Không làm sạch dữ liệu bằng pandas (`df.dropna()`, `df.fillna()` bị cấm trong pipeline chính)
- Raw data không bao giờ bị chỉnh sửa trực tiếp

---

## 2. Cây Thư Mục Dự Án

```
olist_ecommerce/
│
├── data/
│   ├── raw/
│   └── exports/
│
├── sql/
│   ├── 01_schema_create.sql
│   ├── 02_ingest_check.sql
│   ├── 03_clean.sql
│   ├── 04_views/
│   │   ├── vw_revenue_monthly.sql
│   │   ├── vw_delivery_by_state.sql
│   │   ├── vw_rfm_base.sql
│   │   ├── vw_rfm_segments.sql
│   │   ├── vw_payment_methods.sql
│   │   └── vw_model_features.sql
│   └── 05_audit_queries.sql
│
├── notebooks/
│   ├── 01_EDA.ipynb
│   ├── 02_geo_map.ipynb
│   ├── 03_rfm_analysis.ipynb
│   ├── 04_modeling_review_score.ipynb
│   └── 05_clustering_kmeans.ipynb
│
├── src/
│   ├── db.py
│   ├── extract.py
│   ├── features.py
│   ├── train.py
│   ├── evaluate.py
│   └── predict.py
│
├── dashboard/
│   ├── app.py
│   ├── pages/
│   │   ├── 01_revenue.py
│   │   ├── 02_delivery.py
│   │   ├── 03_rfm.py
│   │   ├── 04_payments.py
│   │   └── 05_prediction.py
│   └── components/
│       ├── charts.py
│       └── maps.py
│
├── models/
│   ├── review_score_model.pkl
│   └── kmeans_model.pkl
│
├── reports/
│   ├── audit_report.txt
│   └── evaluation_report.md
│
├── .env
├── requirements.txt
├── README.md
└── .gitignore
```

### Giải thích từng folder

#### 📁 `data/`

| Sub-folder | Nội dung | Mục tiêu |
|---|---|---|
| `raw/` | 9 file CSV gốc từ Kaggle | Giữ nguyên bản dữ liệu gốc — không bao giờ chỉnh sửa. Đây là điểm khôi phục nếu pipeline lỗi |
| `exports/` | CSV output từ SQL (rfm_segments, revenue_monthly, model_features) | Vùng trung gian khi cần share data với người không có quyền truy cập SQL Server |

> ⚠️ Toàn bộ folder `data/` phải có trong `.gitignore`. Không commit data lên GitHub.

---

#### 📁 `sql/`

| File / Sub-folder | Nội dung | Mục tiêu |
|---|---|---|
| `01_schema_create.sql` | CREATE TABLE cho 9 bảng, khai báo PK/FK, kiểu dữ liệu | Đặt nền móng cấu trúc database. Chạy một lần duy nhất khi setup project |
| `02_ingest_check.sql` | Kiểm tra row count, % NULL, duplicate key sau khi load CSV | Xác nhận data được nạp đúng và đầy đủ trước khi làm bất cứ thứ gì tiếp theo |
| `03_clean.sql` | Xử lý NULL, cast datetime, chuẩn hóa category | Tầng làm sạch chính thức — toàn bộ logic ở đây, không phải trong Python |
| `04_views/` | 6 file SQL tạo VIEW riêng biệt | Tầng transformation: mỗi VIEW là một đơn vị logic độc lập, tái sử dụng được |
| `05_audit_queries.sql` | Ad-hoc queries kiểm tra chất lượng data | Document hóa quá trình kiểm tra — giúp người review code hiểu bạn đã kiểm soát gì |

**Tại sao đánh số `01_`, `02_`?**
Thứ tự thực thi rõ ràng. Người mới vào team nhìn vào biết ngay chạy file nào trước mà không cần đọc README.

**Tại sao `04_views/` là subfolder riêng?**
Mỗi VIEW là một logic độc lập. Tách thư mục giúp nhiều người làm song song mà không conflict, dễ tìm và sửa từng VIEW đơn lẻ.

---

#### 📁 `notebooks/`

| File | Nội dung | Mục tiêu |
|---|---|---|
| `01_EDA.ipynb` | Query VIEW → chart doanh thu, giao hàng, thanh toán | Khám phá dữ liệu, phát hiện pattern và anomaly |
| `02_geo_map.ipynb` | Bản đồ phân bố khách hàng theo lat/lon | Trực quan hóa địa lý — insight mà bảng số không thể hiện được |
| `03_rfm_analysis.ipynb` | Visualize RFM segments: scatter, bar chart | Hiểu phân bổ khách hàng theo giá trị kinh doanh |
| `04_modeling_review_score.ipynb` | Train model dự đoán review score (1–5 sao) | Thử nghiệm, so sánh model, chọn thuật toán tốt nhất |
| `05_clustering_kmeans.ipynb` | Elbow method, train KMeans, visualize clusters | Phân cụm không giám sát — tìm nhóm khách hàng tự nhiên trong data |

**Nguyên tắc quan trọng:**
Notebook chỉ chứa: import, gọi hàm từ `src/`, vẽ chart, in kết quả. Logic phức tạp đã được trích xuất vào `src/`. Đây là ranh giới phân biệt portfolio project với production project.

---

#### 📁 `src/`

| File | Nội dung | Mục tiêu |
|---|---|---|
| `db.py` | SQLAlchemy engine, đọc connection string từ `.env` | Một điểm duy nhất quản lý kết nối DB — khi đổi DB engine chỉ sửa file này |
| `extract.py` | Hàm query từng VIEW → trả về pandas DataFrame | Tách biệt tầng data access khỏi tầng logic — dễ mock khi viết unit test |
| `features.py` | StandardScaler, OneHotEncoder, train/test split | Toàn bộ preprocessing ML tập trung một chỗ — notebook và dashboard cùng import |
| `train.py` | Train model, lưu artifact `.pkl` | Script có thể chạy độc lập từ terminal: `python src/train.py` |
| `evaluate.py` | Tính metrics, vẽ SHAP, confusion matrix | Tách evaluation khỏi training — có thể re-evaluate model cũ mà không train lại |
| `predict.py` | Hàm `predict(input_dict) → result` | Giao diện thống nhất cho cả dashboard và API tương lai |

**Tại sao tách thành 6 file thay vì 1 file lớn?**
Nguyên tắc Single Responsibility: mỗi file làm đúng một việc. Khi cần thay đổi cách kết nối DB, chỉ sửa `db.py` — không ảnh hưởng đến `train.py` hay `predict.py`. Khi muốn đổi model từ Random Forest sang LightGBM, chỉ sửa `train.py`.

---

#### 📁 `dashboard/`

| File / Sub-folder | Nội dung | Mục tiêu |
|---|---|---|
| `app.py` | Streamlit entry point, cấu hình sidebar navigation | Điểm khởi động duy nhất: `streamlit run dashboard/app.py` |
| `pages/01_revenue.py` | Trang doanh thu: KPI cards, line chart theo tháng, bar chart theo quý | Cung cấp cái nhìn tổng quan về hiệu quả kinh doanh theo thời gian |
| `pages/02_delivery.py` | Trang giao hàng: bar chart theo bang, tỷ lệ giao đúng hẹn | Giúp stakeholder xác định bang nào có vấn đề logistics |
| `pages/03_rfm.py` | Trang RFM: scatter Recency vs Monetary, bảng summary segment | Visualize phân khúc khách hàng để hỗ trợ quyết định marketing |
| `pages/04_payments.py` | Trang thanh toán: donut chart, bar chart số kỳ trả góp | Phân tích hành vi thanh toán để tối ưu checkout experience |
| `pages/05_prediction.py` | Trang live prediction: form input → dự đoán điểm đánh giá | Demo ML model trực tiếp cho stakeholder phi kỹ thuật |
| `components/charts.py` | Hàm vẽ chart tái sử dụng, color palette toàn dashboard | Đảm bảo visual consistency — đổi màu toàn bộ dashboard chỉ cần sửa 1 chỗ |
| `components/maps.py` | Hàm vẽ bản đồ plotly mapbox | Tách map logic ra khỏi page logic |

**Tại sao `pages/` và `components/` tách riêng?**
`pages/` là nơi Streamlit tự động tạo navigation sidebar — chuẩn của Streamlit multi-page app. `components/` là library nội bộ của project — các hàm được tái sử dụng qua nhiều trang, không copy-paste code.

---

#### 📁 `models/`

| File | Nội dung | Mục tiêu |
|---|---|---|
| `review_score_model.pkl` | Trained model dự đoán review score | Artifact của Phase 5 — được load bởi `predict.py` và dashboard |
| `kmeans_model.pkl` | Trained KMeans model phân cụm khách hàng | Artifact của Phase 5 — có thể dùng để gán cluster cho khách hàng mới |

> `models/` cũng nên có trong `.gitignore` — file `.pkl` có thể nặng hàng trăm MB. Trong thực tế, model được lưu trên model registry (MLflow) hoặc cloud storage.

---

#### 📁 `reports/`

| File | Nội dung | Mục tiêu |
|---|---|---|
| `audit_report.txt` | Kết quả kiểm tra data quality: row count, % NULL, phân bố | Document hóa tình trạng data trước và sau cleaning — đưa cho stakeholder xem |
| `evaluation_report.md` | Metrics của model: Accuracy, F1, AUC, confusion matrix | Bằng chứng định lượng về hiệu quả model — không phải ai cũng đọc được code |

---

#### Files ở root

| File | Nội dung | Mục tiêu |
|---|---|---|
| `.env` | SQL Server connection string, API keys | Tách credentials khỏi code — không bao giờ commit lên Git |
| `requirements.txt` | Toàn bộ Python dependencies với version | Người khác clone về chạy `pip install -r requirements.txt` là đủ để setup |
| `README.md` | Hướng dẫn setup, chạy project, mô tả kiến trúc | Tài liệu đầu tiên người mới đọc — viết tốt = project chuyên nghiệp |
| `.gitignore` | Loại `data/`, `models/`, `.env`, `__pycache__/` | Bảo vệ credentials và tránh commit file lớn không cần thiết |

---

## Phase 1 — Schema Design & Ingestion

### Nội dung

- Viết `sql/01_schema_create.sql`: CREATE TABLE cho 9 bảng với đúng kiểu dữ liệu SQL Server, PRIMARY KEY và FOREIGN KEY relationship
- Viết `sql/02_ingest_check.sql`: kiểm tra row count từng bảng, % NULL từng cột, duplicate trên các key ID quan trọng
- Viết `src/db.py`: SQLAlchemy engine kết nối SQL Server qua pyodbc, đọc connection string từ `.env`

### Mục tiêu

Đảm bảo toàn bộ 9 bảng được nạp vào SQL Server đúng và đầy đủ trước khi bắt đầu bất kỳ bước xử lý nào. Row count sau khi import phải khớp với số dòng trong CSV gốc. Kiểu dữ liệu phải được khai báo đúng ngay từ đầu — sửa sau tốn gấp đôi công.

### Artifacts tạo ra

- `sql/01_schema_create.sql`
- `sql/02_ingest_check.sql`
- `src/db.py`

---

## Phase 2 — Làm Sạch Dữ Liệu bằng SQL

### Nội dung

- Viết `sql/03_clean.sql`:
  - Cast các cột timestamp (`order_purchase_timestamp`, `order_delivered_customer_date`, `order_estimated_delivery_date`) sang kiểu DATETIME
  - Xóa duplicate `order_id`, giữ lại bản ghi mới nhất
  - Xử lý NULL trong cột ngày giao hàng: giữ nguyên là NULL, không impute (flag để xử lý ở Phase 5)
  - Chuẩn hóa `product_category_name` từ tiếng Bồ Đào Nha sang tiếng Anh bằng JOIN với bảng translation

### Mục tiêu

Tạo ra một tập dữ liệu sạch và nhất quán trong SQL Server mà mọi bước tiếp theo đều có thể tin tưởng. Toàn bộ logic làm sạch được viết bằng SQL — không phải pandas — để đảm bảo tính reproducible và khả năng audit. Bất kỳ ai có quyền truy cập SQL Server đều có thể kiểm tra lại kết quả mà không cần chạy Python.

### Artifacts tạo ra

- `sql/03_clean.sql`

---

## Phase 3 — SQL VIEWs (Tầng Transformation)

### Nội dung

Tạo 6 VIEW trong `sql/04_views/`. Mỗi VIEW phải chạy độc lập mà không phụ thuộc VIEW khác.

| VIEW | Nội dung |
|---|---|
| `vw_revenue_monthly` | Doanh thu theo tháng và quý: SUM payment_value, order count, average order value |
| `vw_delivery_by_state` | Thời gian giao hàng trung bình theo bang (DATEDIFF ngày), tỷ lệ giao đúng hẹn |
| `vw_rfm_base` | Recency (ngày từ lần mua cuối), Frequency (số đơn), Monetary (tổng chi tiêu) cho từng khách hàng |
| `vw_rfm_segments` | RFM score 1–5 bằng NTILE(5), gán nhãn segment: Champions, Loyal, At Risk, Lost |
| `vw_payment_methods` | Số lượng và % từng payment_type, trung bình số kỳ trả góp |
| `vw_model_features` / `Model_Features` | Feature pool cho ML: 1 dòng/order, target `review_score`; `src/features.py` lọc còn 16 feature ý nghĩa nhất cho deliverable chính `negative_review = review_score <= 3` |

### Mục tiêu

Tạo tầng abstraction giữa raw tables và tầng Python. Thay vì mỗi notebook viết lại SQL phức tạp, tất cả chỉ cần `SELECT * FROM vw_ten_view`. Khi business logic thay đổi (ví dụ: cách tính RFM), chỉ sửa VIEW — toàn bộ notebooks và dashboard tự động cập nhật mà không cần sửa Python code.

### Artifacts tạo ra

- `sql/04_views/vw_revenue_monthly.sql`
- `sql/04_views/vw_delivery_by_state.sql`
- `sql/04_views/vw_rfm_base.sql`
- `sql/04_views/vw_rfm_segments.sql`
- `sql/04_views/vw_payment_methods.sql`
- `sql/04_views/vw_model_features.sql`

---

## Phase 4 — EDA & Trực Quan Hóa

### Nội dung

**`01_EDA.ipynb`** — Phân tích tổng quan:
- Kết nối SQL Server qua `src/db.py`, query từng VIEW bằng `pd.read_sql()`
- Line chart doanh thu theo tháng, bar chart theo quý (plotly)
- Horizontal bar chart thời gian giao hàng theo bang
- Donut chart phân bố phương thức thanh toán
- Correlation matrix được cập nhật theo `Model_Features`: dùng nhóm numeric/binary feature chính, thêm target nhị phân `negative_review = review_score <= 3`. Correlation chỉ dùng để định hướng/giải thích tín hiệu, không phải input trực tiếp của model.
- Với categorical feature còn giữ trong model (`seller_state`, `product_category`), EDA nên đọc bằng group/rate như tỷ lệ `negative_review` theo nhóm thay vì chỉ dựa vào Pearson correlation.

**`02_geo_map.ipynb`** — Bản đồ địa lý:
- Query lat/lon từ bảng geolocation
- Vẽ scatter map mật độ khách hàng bằng `plotly.express.scatter_mapbox`
- Tô màu theo bang, kích thước theo số đơn hàng

**`03_rfm_analysis.ipynb`** — Phân tích RFM:
- Query `vw_rfm_segments`
- Scatter plot Recency vs Monetary, tô màu theo segment
- Bar chart số lượng khách hàng mỗi segment

### Mục tiêu

Trả lời các câu hỏi kinh doanh bằng visualization trước khi đưa ra bất kỳ quyết định nào về modeling. EDA không phải bước "làm cho xong" — đây là nơi phát hiện anomaly, outlier, và data quality issue mà Phase 2 có thể bỏ sót. Kết quả EDA cũng là nội dung chính của dashboard Phase 6.

### Artifacts tạo ra

- `notebooks/01_EDA.ipynb` (có inline charts)
- `notebooks/02_geo_map.ipynb` (có bản đồ plotly)
- `notebooks/03_rfm_analysis.ipynb` (có scatter + bar chart)

---

## Phase 5 — Machine Learning

### Nội dung

**Model A — Dự đoán Review Score / Không hài lòng** (`04_modeling_review_score.ipynb`):
- Source data: `Model_Features` qua `pd.read_sql()` / `src.extract.load_features()`
- Feature set chính: 16 feature leak-free trước OneHot, được lọc từ feature pool theo EDA/correlation với `negative_review` và SHAP. Nhóm giữ lại gồm delivery/logistics, độ phức tạp đơn, seller/product context; review text bị loại để tránh data leakage.
- Target phụ: `review_score` — phân loại 5 class (1 đến 5 sao). Kết quả F1-macro 0.304 nên không đạt ngưỡng 0.35.
- Target chính: `negative_review = review_score <= 3` — nhị phân "không hài lòng", đúng business goal dự báo rủi ro review xấu.
- Preprocessing trong Python: SimpleImputer + StandardScaler cho 13 numeric feature, OneHotEncoder cho 3 categorical/binary feature (`delivered_late`, `seller_state`, `product_category`).
- Train 3 model với Optuna tuning: RandomForest, XGBoost, LogisticRegression; xử lý imbalance bằng class_weight / scale_pos_weight.
- Sau khi lọc feature, cần chạy lại notebook 04 để sinh `models/review_score_model.pkl` và `models/dissatisfaction_model.pkl` theo reduced feature set.

**Model B — Phân Cụm Khách Hàng** (`05_clustering_kmeans.ipynb`):
- Source data: `vw_rfm_base` — dùng giá trị R, F, M gốc (không phải score)
- Scale bằng StandardScaler
- Xác định K tối ưu bằng Elbow method (K=2 đến 10, vẽ inertia curve)
- Train KMeans với K được chọn, gán nhãn cluster vào DataFrame
- Visualize 3D scatter (trục R, F, M) bằng plotly
- Lưu model vào `models/kmeans_model.pkl`

### Mục tiêu

Tạo ra hai model có thể giải thích được — không phải black box. Model A chính dự báo xác suất khách hàng không hài lòng trước khi review tồn tại, dựa trên các feature đã biết tại thời điểm dự đoán. KMeans segmentation cung cấp phân khúc khách hàng khách quan, bổ sung cho RFM rule-based của Phase 3. Các model được lưu dưới dạng artifact để tái sử dụng ở API/dashboard mà không cần train lại.

### Acceptance Criteria

- 5-class review_score được đánh giá trung thực; nếu không đạt F1-macro > 0.35 thì reframe sang bài toán nhị phân.
- Model nhị phân "không hài lòng" cần được chạy lại sau feature selection; mục tiêu là ROC-AUC >= 0.70 và F1 lớp negative >= 0.45.
- KMeans elbow plot được vẽ và K được xác nhận trước khi train
- Cả ba nhóm artifact (`review_score`, `dissatisfaction`, `kmeans`) load được từ `.pkl` mà không lỗi

### Artifacts tạo ra

- `notebooks/04_modeling_review_score.ipynb`
- `notebooks/05_clustering_kmeans.ipynb`
- `models/review_score_model.pkl`
- `models/dissatisfaction_model.pkl`
- `models/kmeans_model.pkl`
- `models/kmeans_log_model.pkl`
- `reports/evaluation_report.md`

---

## Phase 6 — Streamlit Dashboard

### Nội dung

**`dashboard/app.py`** — Entry point và cấu hình chung: navigation sidebar, color palette, kết nối DB.

**5 trang dashboard:**

| Trang | Nội dung | Insight cung cấp |
|---|---|---|
| `01_revenue.py` | KPI cards (tổng doanh thu, tổng đơn, AOV), line chart tháng, bar chart quý | Xu hướng doanh thu theo thời gian, so sánh quý |
| `02_delivery.py` | Horizontal bar chart avg delivery days theo bang (màu xanh/vàng/đỏ), tỷ lệ đúng hẹn | Bang nào có vấn đề logistics, cần cải thiện |
| `03_rfm.py` | Scatter Recency vs Monetary theo segment, bảng summary, bộ lọc segment | Phân bổ giá trị khách hàng, hỗ trợ quyết định marketing |
| `04_payments.py` | Donut chart % payment type, bar chart avg installments | Hành vi thanh toán, tối ưu checkout |
| `05_prediction.py` | Form nhập liệu (sliders + dropdowns) → dự đoán rating + SHAP force plot | Demo ML model trực tiếp, giải thích dự đoán cho stakeholder |

**`dashboard/components/charts.py`** — Định nghĩa color palette và các hàm vẽ chart tái sử dụng.

**`dashboard/components/maps.py`** — Hàm vẽ scatter mapbox tái sử dụng.

### Constraints quan trọng

- Tất cả data PHẢI đọc từ SQL Server VIEWs qua `src/db.py` — không hardcode DataFrame
- Dùng `st.cache_data` trên tất cả hàm query SQL (TTL = 3600 giây)
- Color palette nhất quán toàn dashboard — định nghĩa một lần trong `components/charts.py`

### Mục tiêu

Biến toàn bộ kết quả phân tích và ML model thành sản phẩm có thể sử dụng được bởi người không biết code. Dashboard phải đủ tốt để demo trong buổi phỏng vấn hoặc trình bày cho stakeholder phi kỹ thuật. Trang Prediction là điểm khác biệt lớn nhất so với portfolio thông thường — nó chứng minh pipeline thực sự end-to-end.

### Artifacts tạo ra

- `dashboard/app.py`
- `dashboard/pages/01_revenue.py` đến `05_prediction.py`
- `dashboard/components/charts.py`
- `dashboard/components/maps.py`

---

## 9. Phân Chia Trách Nhiệm SQL vs Python

| Tác vụ | SQL Server | Python |
|---|---|---|
| Load raw CSV | ✅ BULK INSERT | ❌ |
| Kiểm tra NULL, duplicate | ✅ Audit queries | ❌ |
| Cast datetime, join bảng | ✅ `03_clean.sql` | ❌ |
| Tính doanh thu, delivery time | ✅ VIEW | ❌ |
| Tính RFM score (NTILE) | ✅ VIEW | ❌ |
| Gán nhãn RFM segment | ✅ CASE WHEN trong VIEW | ❌ |
| Train/test split | ❌ | ✅ `features.py` |
| StandardScaler, OneHotEncoder | ❌ | ✅ `features.py` |
| Cross-validation, train model | ❌ | ✅ `train.py` |
| SHAP, confusion matrix | ❌ | ✅ `evaluate.py` |
| Live prediction | ❌ | ✅ `predict.py` |
| Visualization, dashboard | ❌ | ✅ notebooks + Streamlit |

**Quy tắc phán xét nhanh:**
- Nếu logic có thể viết bằng SQL và không cần thư viện Python → SQL
- Nếu cần numpy, sklearn, hay bất kỳ ML library nào → Python
- Nếu không chắc → SQL (dễ audit hơn, dễ debug hơn, ít phụ thuộc hơn)

---

## 10. Checklist Hoàn Thành

### Phase 1 — Ingestion
- [ ] 9 bảng load vào SQL Server với row count khớp CSV gốc
- [ ] `02_ingest_check.sql` chạy không lỗi, kết quả được lưu vào `reports/audit_report.txt`
- [ ] `src/db.py` kết nối thành công, đọc connection string từ `.env`

### Phase 2 — Cleaning
- [ ] `03_clean.sql` chạy không lỗi
- [ ] Timestamp columns đúng kiểu DATETIME trong SQL Server
- [ ] Duplicate orders đã được xử lý
- [ ] `product_category_name` đã được dịch sang tiếng Anh

### Phase 3 — VIEWs
- [ ] Cả 6 VIEW chạy không lỗi trong SQL Server Management Studio
- [ ] `vw_rfm_segments` trả về đúng 5 nhãn segment phân biệt
- [ ] `vw_model_features` không có NULL ở cột `review_score` và `delivery_days`

### Phase 4 — EDA
- [ ] 3 notebook chạy từ đầu đến cuối không lỗi
- [ ] Bản đồ phân bố khách hàng hiển thị đúng
- [ ] Charts có title, axis label, legend rõ ràng
- [x] Correlation chart trong `01_EDA.ipynb` đã bám theo reduced feature set và target `negative_review`, không còn diễn giải correlation như quan hệ nhân quả.

### Phase 5 — ML
- [ ] Chạy lại notebook 04 với reduced feature set 16 cột; cập nhật F1-macro 5-class và ROC-AUC/F1 của model nhị phân trước khi chốt kết quả.
- [x] Elbow plot được vẽ và K được xác nhận trước khi train KMeans (K=4)
- [ ] Sinh lại `review_score_model.pkl` và `dissatisfaction_model.pkl` với `feature_cols`/`feature_count = 16` trong artifact.
- [ ] `reports/evaluation_report.md` cập nhật metric mới sau khi rerun notebook 04.

### Phase 6 — Dashboard
- [ ] `streamlit run dashboard/app.py` chạy không lỗi
- [ ] Cả 5 trang load được dữ liệu từ SQL Server
- [ ] Trang Prediction trả về kết quả hợp lệ (1–5 sao) cho bất kỳ input nào
- [ ] `st.cache_data` được áp dụng trên tất cả hàm query SQL

---

*Report này được tạo cho dự án Olist Brazilian E-Commerce DS Pipeline.*
*Stack: SQL Server · Python · pandas · scikit-learn · XGBoost · Streamlit · plotly*
