# Olist E-Commerce Analytics (ADY201m)

Pipeline phân tích dữ liệu Olist Brazilian E-Commerce: SQL Server cho data cleaning/transformation, Python (notebooks + Streamlit) cho EDA và dashboard.

## Cấu trúc

- `SQL/` — script tạo schema, làm sạch dữ liệu (01-05) và các view phân tích (06-08), theo thứ tự chạy. `SQL/type_parsing/` chứa script kiểm tra/parse kiểu dữ liệu.
- `Notebook/` — notebook import dữ liệu, EDA, preprocessing.
- `dashboard/` — Streamlit app (`app.py`, `pages/`, `utils/`).
- `Data/` — CSV gốc từ Kaggle + artifact sinh ra từ notebook (không commit, xem `.gitignore`).
- `docs/` — báo cáo thiết kế pipeline, giải thích project, báo cáo EDA.

## Setup

1. Cài Python dependencies:
   ```
   pip install -r requirements.txt
   ```
2. Tạo database SQL Server, chạy các file trong `SQL/` theo thứ tự số (01 → 08) để tạo bảng, làm sạch dữ liệu và tạo các view (`Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Payments`, `Cleaned_Orders_Items`, `Revenue_Analysis`, `Delivery_Tracking`, `RFM_Aggregation`).
3. Copy `.env.example` thành `.env` và chỉnh lại `DB_SERVER` / `DB_NAME` / `DB_DRIVER` nếu khác máy mặc định. Kết nối dùng Windows Authentication, không cần user/pass.
4. Chạy dashboard:
   ```
   streamlit run dashboard/app.py
   ```
