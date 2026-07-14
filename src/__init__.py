"""Olist analytics — thư viện ML/dữ liệu dùng chung cho notebook, API và dashboard.

Tách theo trách nhiệm (notebook/API chỉ gọi hàm, không viết logic):
- db          : kết nối SQL Server (engine, Windows Auth)
- clean       : chạy lớp làm sạch dữ liệu (SQL scripts sql/01–06) theo thứ tự
- extract     : đọc feature view / RFM ra DataFrame
- features    : feature engineering + preprocessor (Model A)
- train_model : tuning Optuna + huấn luyện (review_score & nhị phân)
- evaluate    : metric, chọn threshold (F1 / theo chi phí)
- segment     : phân cụm khách hàng KMeans (Model B, có bản log-transform)
- predict     : nạp .pkl + dự đoán / gán cluster cho bản ghi mới
- diagnostics : chẩn đoán overfit/underfit (gap + learning curve)
- interpret   : TreeSHAP diễn giải Model A
"""
