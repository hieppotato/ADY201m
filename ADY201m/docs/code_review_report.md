# Code Review & Fix Report — ADY201m Pipeline

Ngày: 2026-06-21
Phạm vi: `SQL/01-08`, `SQL/type_parsing/`, `dashboard/` (app.py, pages/, utils/).

## Đã sửa

### 1. `SQL/08_rfm_aggregation.sql`
- **Reference date dùng raw table thay vì view sạch.** CTE `ReferenceDate` đổi từ
  `FROM olist_orders_dataset` → `FROM Cleaned_Orders`.
  *Lý do:* bảng thô chứa cả đơn hủy/timestamp lỗi mà `Cleaned_Orders` đã lọc bỏ,
  khiến mốc Recency bị lệch cho toàn bộ khách hàng.
- **INNER JOIN làm mất khách hàng có thanh toán giá trị 0.** `JOIN Cleaned_Orders_Payments`
  → `LEFT JOIN`, và `SUM(p.payment_value)` → `ISNULL(SUM(...), 0)`.
  *Lý do:* `Cleaned_Orders_Payments` chỉ giữ `payment_value > 0`; khách hàng chỉ
  thanh toán bằng voucher sẽ biến mất khỏi RFM thay vì có `monetary_total = 0`.

### 2. `SQL/07_delivery_tracking.sql`
- `JOIN Cleaned_Customers` → `LEFT JOIN`.
  *Lý do:* `Cleaned_Customers` lọc `customer_unique_id IS NOT NULL`; INNER JOIN
  khiến đơn hàng của khách bị lọc đó biến mất hoàn toàn khỏi thống kê giao hàng
  theo bang.

### 3. `SQL/06_revenue_analysis.sql`
- `JOIN Cleaned_Orders_Items` → `LEFT JOIN`.
  *Lý do:* `Cleaned_Orders_Items` lọc `price > 0`; đơn hàng có item lỗi giá bị
  loại khỏi `orders_count`/`total_revenue` thay vì tính là 0.

### 4. `SQL/02_data_cleaning_orders.sql`
- Thêm cột `delivery_delay_days = DATEDIFF(day, order_estimated_delivery_date, order_delivered_customer_date)`.
  *Lý do:* `dashboard/utils/charts.py::chart_ontime_donut()` đọc cột này nhưng
  nó chưa từng được tạo ở bất kỳ view nào — chart luôn rơi vào nhánh "Unknown".
  Thêm ở tầng SQL (đúng tầng dữ liệu) thay vì patch tạm trong Python.

### 5. `dashboard/app.py`
- Thêm guard `dropna()` + `st.error()/st.stop()` trước khi gọi `.min().date()`/`.max().date()`.
  *Lý do:* nếu `order_purchase_timestamp` toàn bộ không parse được (đã từng xảy
  ra — commit "fix DB driver mismatch"), code cũ crash với `AttributeError` trên
  `NaT.date()`.

### 6. `dashboard/pages/1_overview.py`
- `avg_pay` thêm điều kiện `if not pay_f.empty else 0`.
  *Lý do:* khi filter sidebar làm rỗng `pay_f`, `.mean()` trả `NaN`, hiển thị
  "R$ nan" trên KPI card.

### 7. `dashboard/pages/1_overview.py`, `2_customer_map.py`, `3_payments.py`
- Đổi `st.session_state.get(key, load_table(...))` →
  `st.session_state[key] if key in st.session_state else load_table(...)`.
  *Lý do:* `dict.get(key, default)` luôn evaluate `default` trước khi kiểm tra
  key tồn tại, nên `load_table()` (truy vấn DB) luôn bị gọi lại dù dữ liệu đã
  có sẵn trong `session_state` từ `app.py`.

## Không sửa — cần quyết định thêm
- **Trùng logic tính AOV/GMV** giữa `1_overview.py` (tính từ `Cleaned_Orders_Payments`)
  và `3_payments.py` (tính từ `Cleaned_Orders_Items`). Đây là hai định nghĩa
  doanh thu khác nhau (theo thanh toán vs theo sản phẩm), không chắc là bug nên
  chưa tự refactor.

## Hành động thủ công cần làm
Các view (`Cleaned_Orders`, `Revenue_Analysis`, `Delivery_Tracking`,
`RFM_Aggregation`) đã tồn tại sẵn trong DB (vì `CREATE VIEW` trong script bị
comment lại sau khi đã tạo view 1 lần). **Sửa file `.sql` không tự cập nhật
view đang chạy trong SQL Server.** Cần chạy `ALTER VIEW` (hoặc `DROP` + tạo
lại) cho các file `02`, `06`, `07`, `08` để DB khớp với code mới trong repo.
