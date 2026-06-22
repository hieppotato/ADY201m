# Olist E-Commerce Analytics (ADY201m)

Pipeline phân tích dữ liệu Olist Brazilian E-Commerce: SQL Server cho data cleaning/transformation, Python (notebooks + Streamlit) cho EDA và dashboard.

## Cấu trúc

- `sql/` — script tạo schema, làm sạch dữ liệu (01-06) theo thứ tự chạy. `sql/00_ingest_check.sql` chạy ngay sau khi nạp CSV để audit row count/% NULL/duplicate. `sql/07_views/` chứa 5 view phân tích (revenue, delivery, rfm_aggregation, payment_methods, rfm_segments). `sql/08_model_features.sql` tạo view feature cho ML (Phase 5). `sql/type_parsing/` chứa script kiểm tra/parse kiểu dữ liệu.
- `notebooks/` — notebook import dữ liệu, EDA, modeling (Phase 5): `04_modeling_review_score.ipynb` (Model A — dự đoán review score / "không hài lòng"), `05_clustering_kmeans.ipynb` (Model B — phân cụm khách hàng KMeans).
- `src/` — module Python dùng chung giữa notebook và dashboard. `db.py` (kết nối SQL Server) + pipeline ML Phase 5 tách theo trách nhiệm: `extract.py` (đọc view feature), `features.py` (feature engineering + preprocessor), `train.py` (tuning Optuna 2 model), `evaluate.py` (metric + threshold), `predict.py` (nạp `.pkl` + dự đoán đơn mới). Notebook 04 chỉ orchestrate các module này.
- `dashboard/` — Streamlit app (`app.py`, `pages/`, `utils/`).
- `data/` — CSV gốc từ Kaggle + artifact sinh ra từ notebook (không commit, xem `.gitignore`).
- `models/` — model artifact đã train (`review_score_model.pkl` cho 5-class, `dissatisfaction_model.pkl` cho nhị phân "không hài lòng", `kmeans_model.pkl` cho phân cụm khách hàng), không commit (build artifact, xem `.gitignore`) — chạy `notebooks/04_*` và `notebooks/05_*` để tự sinh ra.
- `reports/` — kết quả audit/evaluation sinh ra từ pipeline (`audit_report.txt`, `evaluation_report.md`).
- `docs/` — báo cáo thiết kế pipeline, giải thích project, báo cáo EDA, spec/plan cho Phase 5 (`docs/superpowers/`).

## Setup

1. Cài Python dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Tạo database SQL Server, chạy `notebooks/Import_Dataset.ipynb` để nạp 9 file CSV vào bảng raw (xem ghi chú "Vì sao dùng pandas để ingest" ở dưới).
3. Chạy `sql/00_ingest_check.sql` để audit dữ liệu vừa nạp (kết quả tham khảo: `reports/audit_report.txt`).
4. Chạy các file trong `sql/01_setup_and_keys.sql` → `sql/06_data_cleaning_reviews.sql` theo thứ tự số, rồi chạy 5 file trong `sql/07_views/` để tạo PK/FK, làm sạch dữ liệu và tạo các view (`Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Payments`, `Cleaned_Orders_Items`, `Cleaned_Order_Reviews`, `Revenue_Analysis`, `Delivery_Tracking`, `RFM_Aggregation`, `Payment_Methods_Analysis`, `RFM_Segments`).
5. Copy `.env.example` thành `.env` và chỉnh lại `DB_SERVER` / `DB_NAME` / `DB_DRIVER` nếu khác máy mặc định. Kết nối dùng Windows Authentication, không cần user/pass.
6. Chạy dashboard:
   ```
   streamlit run dashboard/app.py
   ```
7. (Phase 5) Hai model:
   - **Model A** — chạy `sql/08_model_features.sql` để tạo view `Model_Features`
     (đã enrich: timestamp đơn hàng, thuộc tính sản phẩm, tổng thanh toán), rồi
     chạy `notebooks/04_modeling_review_score.ipynb` để tune (Optuna) + train
     5-class review_score (`review_score_model.pkl`) và nhị phân "không hài lòng"
     (`dissatisfaction_model.pkl`, deliverable chính — ROC-AUC ≈ 0.72).
   - **Model B** — chạy `notebooks/05_clustering_kmeans.ipynb` để phân cụm khách
     hàng bằng KMeans trên RFM gốc (view `RFM_Aggregation`): Elbow chọn K=4, lưu
     `kmeans_model.pkl`.

   Kết quả thật: xem `reports/evaluation_report.md`.

## Vì sao dùng pandas để ingest CSV, không dùng `BULK INSERT`

Pipeline này chủ động chọn nạp CSV vào SQL Server bằng `pandas.to_sql()`
(`notebooks/Import_Dataset.ipynb`) thay vì `BULK INSERT` thuần SQL. Lý do:
`BULK INSERT` yêu cầu chính tài khoản service của SQL Server phải có quyền
đọc trực tiếp file CSV trên đĩa — dễ vỡ khi đổi máy/đổi quyền hệ thống, khó
tái lập cho người khác clone repo về chạy thử. `pandas.to_sql()` qua
SQLAlchemy chỉ cần Python + ODBC driver, chạy được trên mọi máy có cài
`requirements.txt`, đánh đổi lại một chút hiệu năng nạp dữ liệu (không đáng
kể với quy mô dataset này, ~600K dòng tổng cộng).
