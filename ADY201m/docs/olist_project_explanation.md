# 📘 Hướng Dẫn Giải Thích Chi Tiết Toàn Bộ Dự Án
## Đồ án: Olist E-Commerce Analytics (ADY201m - Class: AI2012)

Chào mừng bạn đến với tài liệu hướng dẫn và giải thích toàn diện dự án. Tài liệu này được biên soạn chi tiết nhằm giúp bạn hiểu rõ kiến trúc hệ thống, cấu trúc cơ sở dữ liệu, chi tiết logic của từng đoạn code (SQL & Python), tiến trình phân tích dữ liệu khám phá (EDA) và các giá trị thông tin (insights) cốt lõi được rút ra từ dữ liệu thực tế.

---

## 📌 BẢN ĐỒ NỘI DUNG GIẢI THÍCH

1. [Tổng Quan Kiến Trúc Dự Án (End-to-End Pipeline)](#1-tổng-quan-kiến-trúc-dự-án-end-to-end-pipeline)
2. [Chi Tiết Cơ Sở Dữ Liệu Quan Hệ (Database Schema)](#2-chi-tiết-cơ-sở-dữ-liệu-quan-hệ-database-schema)
3. [Giải Thích Logic Các File Code SQL (Data Preparation & Processing)](#3-giải-thích-logic-các-file-code-sql-data-preparation--processing)
4. [Giải Thích Chi Tiết Các File Jupyter Notebook (Python EDA)](#4-giải-thích-chi-tiết-các-file-jupyter-notebook-python-eda)
5. [Các Insights Quan Trọng Rút Ra Từ EDA](#5-các-insights-quan-trọng-rút-ra-từ-eda)
6. [Giải Thích Mã Nguồn Streamlit Dashboard](#6-giải-thích-mã-nguồn-streamlit-dashboard)

---

## 1. Tổng Quan Kiến Trúc Dự Án (End-to-End Pipeline)

Dự án Brazilian E-Commerce (Olist) được xây dựng theo mô hình **End-to-End Data Science Pipeline** chuẩn doanh nghiệp. Thay vì làm sạch và biến đổi dữ liệu trực tiếp bằng Python/Pandas (dễ gây tràn bộ nhớ RAM và không thể audit), toàn bộ phần nặng về xử lý dữ liệu được offload (đẩy xuống) cho **SQL Server**.

### Luồng Di Chuyển Của Dữ Liệu (Data Flow)

1. **Ingestion Layer (Nạp dữ liệu):** File notebook [Import_Dataset.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/Import_Dataset.ipynb) đọc 9 file CSV thô và dùng Pandas `to_sql()` để nạp vào SQL Server. Lúc này, tất cả các cột đều có kiểu dữ liệu là `VARCHAR`.
2. **Type Parsing Layer (Chuẩn hóa kiểu dữ liệu):**
   * [Date_Parsing.SQL](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/Type%20Parsing/Date_Parsing.SQL) chuyển đổi các chuỗi ngày tháng sang `DATETIME2`.
   * [Numeric_Parsing.SQL](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/Type%20Parsing/Numeric_Parsing.SQL) chuyển đổi giá cả, chi phí, số lượng sang `DECIMAL` và `INT`.
3. **Relation & Index Layer (Liên kết và Tối ưu):** [01_setup_and_keys.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/01_setup_and_keys.sql) tạo Primary Key (PK), Foreign Key (FK), tạo Index để tối ưu hóa truy vấn JOIN và convert tọa độ địa lý sang `FLOAT`.
4. **Data Cleaning Layer (Làm sạch dữ liệu):** Tạo 4 Cleaned Views (`Cleaned_Orders`, `Cleaned_Customers`, `Cleaned_Orders_Payments`, `Cleaned_Orders_Items`) nhằm lọc bỏ dữ liệu nhiễu.
5. **Aggregation Layer (Tổng hợp số liệu):** Tạo 3 Analysis Views (`Revenue_Analysis`, `Delivery_Tracking`, `RFM_Aggregation`) để gom nhóm và tính sẵn các metric phục vụ báo cáo.
6. **Presentation Layer (Trực quan hóa & Dashboard):** Các Jupyter Notebooks và Streamlit Dashboard đọc dữ liệu đã được tổng hợp sẵn từ các VIEW thông qua kết nối SQLAlchemy.

---

## 2. Chi Tiết Cơ Sở Dữ Liệu Quan Hệ (Database Schema)

Hệ thống quản lý thông tin thương mại điện tử Olist gồm 9 bảng chính:

1. **`olist_orders_dataset` (Bảng trung tâm):** Quản lý trạng thái và mốc thời gian của đơn hàng. Khóa chính là `order_id`. Liên kết với khách hàng qua `customer_id`.
2. **`olist_customers_dataset`:** Quản lý thông tin địa lý khách hàng. Lưu ý: `customer_id` là mã số duy nhất cho mỗi lượt mua, trong khi `customer_unique_id` là mã định danh thực tế của một khách hàng (một người có thể mua nhiều lần tạo ra nhiều `customer_id` nhưng chung một `customer_unique_id`).
3. **`olist_order_items_dataset`:** Quản lý chi tiết từng mặt hàng trong đơn. Một đơn hàng có thể có nhiều sản phẩm. Sử dụng Composite Key `(order_id, order_item_id)` làm khóa chính.
4. **`olist_order_payments_dataset`:** Quản lý thông tin thanh toán. Một đơn hàng có thể được thanh toán bằng nhiều hình thức kết hợp (ví dụ: Credit Card + Voucher).
5. **`olist_order_reviews_dataset`:** Quản lý điểm đánh giá (review_score từ 1-5 sao) và bình luận phản hồi của khách hàng.
6. **`olist_products_dataset`:** Danh mục sản phẩm bao gồm tên danh mục (tiếng Bồ Đào Nha), mô tả và thông số kích thước vật lý.
7. **`olist_sellers_dataset`:** Thông tin của những người bán đăng ký trên sàn.
8. **`olist_geolocation_dataset`:** Lưu trữ tọa độ vĩ độ/kinh độ của các mã bưu chính (zip code).
9. **`product_category_name_translation`:** Bảng tra cứu dịch thuật danh mục tiếng Bồ Đào Nha sang tiếng Anh.

---

## 3. Giải Thích Logic Các File Code SQL (Data Preparation & Processing)

### 3.1. Phân tích Kiểu Dữ Liệu (Type Parsing)
* **[Date_Parsing.SQL](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/Type%20Parsing/Date_Parsing.SQL):**
  * *Mục tiêu:* Chuyển đổi định dạng văn bản sang định dạng ngày giờ chuẩn.
  * *Logic:* Sử dụng kỹ thuật tạo cột tạm (ví dụ: `order_purchase_timestamp_temp`), dùng hàm `TRY_CAST(cột_cũ AS DATETIME2)` để ép kiểu an toàn (nếu chuỗi lỗi sẽ trả về `NULL` thay vì crash truy vấn). Sau đó, xóa cột cũ và đổi tên cột tạm thành tên cột chính thức.
* **[Numeric_Parsing.SQL](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/Type%20Parsing/Numeric_Parsing.SQL):**
  * *Mục tiêu:* Chuyển đổi định dạng số từ chuỗi `VARCHAR` sang kiểu số chính xác.
  * *Logic:* Sử dụng cùng kỹ thuật cột tạm và `TRY_CAST` để chuyển `price`, `freight_value` và `payment_value` thành `DECIMAL(10,2)` (kiểu số thập phân có độ chính xác cao chuyên dùng cho tài chính). Các trường số lượng, ảnh, kỳ trả góp được đưa về `INT`.

### 3.2. Thiết lập Ràng Buộc & Khóa Ngoại
* **[01_setup_and_keys.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/01_setup_and_keys.sql):**
  * *Loại bỏ trùng lặp Geolocation:* Bảng địa lý thô có hơn 1 triệu dòng do ghi nhận nhiều tọa độ cho cùng một zip code. Code SQL sử dụng hàm cửa sổ `ROW_NUMBER() OVER (PARTITION BY geolocation_zip_code_prefix ORDER BY geolocation_zip_code_prefix)` để lọc giữ lại duy nhất 1 tọa độ đại diện cho mỗi zip code, giảm kích thước bảng xuống còn ~19,000 dòng.
  * *Định nghĩa Khóa Chính (Primary Keys):* Tạo các ràng buộc `PRIMARY KEY` cho các cột ID để ngăn ngừa dữ liệu trùng lặp và tăng tốc độ tìm kiếm.
  * *Đồng bộ kiểu Foreign Key:* Cập nhật kiểu dữ liệu của các cột liên kết (khóa ngoại) về cùng kiểu `VARCHAR(50)` để tránh lỗi không tương thích kích thước khi tạo liên kết (FK).
  * *Định nghĩa Khóa Ngoại (Foreign Keys):* Tạo 7 ràng buộc liên kết để đảm bảo tính toàn vẹn thực thể (ví dụ: không thể thêm một đơn hàng có ID khách hàng không tồn tại trong bảng Customers).
  * *Tối ưu hóa chỉ mục (Indexes):* Tạo các `NONCLUSTERED INDEX` trên tất cả các cột khóa ngoại. Khi chạy các câu lệnh `JOIN` giữa Orders, Customers, và Items, SQL Server sẽ tìm kiếm dựa trên cây chỉ mục (B-Tree) thay vì quét toàn bộ bảng (Table Scan), tăng tốc độ truy vấn lên gấp hàng chục lần.
  * *Sửa kiểu tọa độ địa lý:* Chuyển đổi cột vĩ độ và kinh độ của bảng Geolocation từ `VARCHAR` sang kiểu `FLOAT` để cho phép chạy các so sánh khoảng cách địa lý toán học (`BETWEEN -35 AND 5`).

### 3.3. Tầng Làm Sạch Dữ Liệu (Cleaned Views)
* **[02_data_cleaning_orders.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/02_data_cleaning_orders.sql) (`Cleaned_Orders`):**
  * Chỉ giữ các đơn hàng đã hoàn thành giao nhận (`order_status = 'delivered'`) và ngày nhận thực tế không phải là rỗng. Loại bỏ các trạng thái không đóng góp vào doanh thu như `canceled` hoặc `processing`.
  * Tính toán thời gian giao hàng thực tế bằng ngày nhận trừ ngày đặt: `DATEDIFF(day, order_purchase_timestamp, order_delivered_customer_date) AS delivery_duration_days`.
* **[03_data_cleaning_customers.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/03_data_cleaning_customers.sql) (`Cleaned_Customers`):**
  * Loại bỏ khách hàng bị khuyết thông tin địa điểm (thành phố, bang).
* **[04_data_cleaning_payments.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/04_data_cleaning_payments.sql) (`Cleaned_Orders_Payments`):**
  * Loại bỏ các dòng thanh toán có giá trị lỗi bằng 0 hoặc có kiểu thanh toán không xác định.
* **[05_data_cleaning_items.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/05_data_cleaning_items.sql) (`Cleaned_Orders_Items`):**
  * Lớp quản lý trung gian cho các mặt hàng, đảm bảo tính kế thừa dữ liệu.

### 3.4. Tầng Tổng Hợp Phân Tích (Analysis Views)
* **[06_revenue_analysis.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/06_revenue_analysis.sql) (`Revenue_Analysis`):**
  * Nhóm theo hàm thời gian `YEAR()`, `DATEPART(quarter)`, `MONTH()` của ngày đặt hàng.
  * Tính tổng doanh thu sản phẩm (`product_revenue`), tổng doanh thu vận chuyển (`freight_revenue`), và tổng doanh thu thực tế (`total_revenue`).
* **[07_delivery_tracking.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/07_delivery_tracking.sql) (`Delivery_Tracking`):**
  * Nhóm theo bang khách hàng (`customer_state`).
  * Sử dụng các hàm tổng hợp `AVG`, `MIN`, `MAX` trên cột số ngày giao hàng thực tế.
  * Lọc thời gian giao hàng thực tế trong khoảng từ 0 đến 60 ngày để loại bỏ các trường hợp lỗi hoặc các đơn hàng giao trễ đột biến (outliers).
* **[08_rfm_aggregation.sql](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/SQL/08_rfm_aggregation.sql) (`RFM_Aggregation`):**
  * Tính toán 3 chỉ số RFM cho từng khách hàng duy nhất:
    * **Recency (R):** Số ngày tính từ đơn hàng cuối cùng của khách đến ngày mốc (được tính bằng ngày đặt hàng lớn nhất trong toàn bộ hệ thống cộng thêm 1 ngày): `DATEDIFF(day, MAX(order_purchase_timestamp), @ref_date)`.
    * **Frequency (F):** Tổng số đơn đặt hàng duy nhất của khách: `COUNT(DISTINCT order_id)`.
    * **Monetary (M):** Tổng số tiền khách hàng tích lũy chi trả: `SUM(payment_value)`.

---

## 4. Giải Thích Chi Tiết Các File Jupyter Notebook (Python EDA)

Các notebook sử dụng SQLAlchemy để kết nối trực tiếp đến SQL Server trên `localhost` bằng Windows Authentication.

### 4.1. [P2_01_EDA.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/P2_01_EDA.ipynb) — Báo Cáo Tổng Quan & RFM
* **Cell 2 (Doanh thu danh mục):** Đọc dữ liệu từ `Cleaned_Orders_Items`, liên kết với bảng sản phẩm và bảng dịch tên danh mục. Nhóm theo tên tiếng Anh, sắp xếp giảm dần và lấy 15 nhóm hàng đầu để vẽ biểu đồ thanh ngang.
* **Cell 3 (Thời gian mua sắm):** Trích xuất giờ đặt hàng (`dt.hour`), thứ trong tuần (`dt.day_name`), tháng đặt hàng. Gom nhóm tạo ma trận đếm số đơn theo từng giờ đặt và từng thứ, reindex từ Thứ Hai đến Chủ Nhật để vẽ bản đồ nhiệt Plotly `px.imshow()`. Tiếp tục gom nhóm theo tháng đặt hàng để vẽ biểu đồ đường xu hướng đơn hàng.
* **Cell 4 (AOV & Ma Trận Tương Quan):**
  * Gom nhóm sản phẩm theo đơn để tính giá trị của từng đơn hàng. Tính trung bình tổng giá trị đơn để ra chỉ số Giá trị đơn hàng trung bình (AOV). Lọc các đơn < R$ 1000 và vẽ biểu đồ phân phối histogram kết hợp vạch đường thẳng AOV trung bình.
  * Ghép cặp giá trị đơn hàng, số lượng sản phẩm, tổng tiền ship của đơn đó với điểm đánh giá và số ngày giao hàng thực tế. Chạy hàm `.corr()` của Pandas để tính ma trận tương quan Pearson và vẽ heatmap nhiệt.
* **Cell 5 (Phân khúc RFM):**
  * Sử dụng hàm `pd.qcut()` để chia đều tập khách hàng thành 5 nhóm phân vị (nhận điểm từ 1-5).
  * Đối với Recency: Số ngày không mua hàng càng ít (gần đây) thì điểm càng cao (nhận điểm 5).
  * Đối với Frequency & Monetary: Tần suất mua và số tiền tiêu dùng càng nhiều thì điểm càng cao (nhận điểm 5).
  * Viết hàm điều kiện phân loại khách hàng dựa trên điểm số R và F:
    * Khách hàng Champions (Điểm R >= 4 và F >= 4): Mua hàng thường xuyên, chi tiêu lớn, hoạt động gần đây.
    * Khách hàng Loyal Customers (R >= 3 và F >= 3): Khách hàng trung thành.
    * Khách hàng Lost (R <= 2 và F <= 2): Khách hàng đã mất, không mua lại từ rất lâu.
  * Vẽ biểu đồ phân tán (Scatter Plot) với trục X là Recency, trục Y là Monetary (thang Logarit) để phân biệt các cụm phân khúc bằng màu sắc.
* **Cell 6 (Đo lường Vận chuyển & Đánh giá):**
  * Vẽ biểu đồ thanh sắp xếp các bang có tốc độ giao hàng từ nhanh đến chậm nhất.
  * Join dữ liệu đơn hàng sạch với bảng đánh giá. Lọc bỏ các đơn giao trên 60 ngày để tránh nhiễu. Vẽ biểu đồ hộp (Box Plot) so sánh số ngày giao hàng tương ứng với từng mức sao đánh giá (1-5 sao).

### 4.2. [P2_02_customer_map.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/P2_02_customer_map.ipynb) — Bản Đồ Địa Lý
* **Cell 0:** Tải tệp bản đồ ranh giới các bang Brazil (GeoJSON) từ internet và lưu cục bộ thành `brazil_geo.json` trong thư mục `Data`.
* **Cell 1:** Tính toán số lượng đơn hàng và số lượng khách hàng duy nhất theo từng bang. Sử dụng Plotly `px.choropleth()` ghép với GeoJSON để tô màu phân bổ bản đồ.
* **Cell 2:** Trích xuất 50,000 tọa độ địa lý. Lọc bỏ các tọa độ bị sai lệch nằm ngoài đất nước Brazil (ví dụ: vĩ độ > 5 hoặc < -35, kinh độ > -34 hoặc < -75). Sử dụng thư viện Folium và plugin `HeatMap` để tạo bản đồ nhiệt độ phân bổ dân cư mua sắm. Lưu bản đồ dưới dạng HTML cục bộ.

### 4.3. [P2_03_payments.ipynb](file:///D:/Project%20made%20by%20me/ADY/ADY201m_Project_AI2012/ADY201m/ADY201m/Notebook/P2_03_payments.ipynb) — Hành Vi Thanh Toán
* Đọc dữ liệu từ `Cleaned_Orders_Payments` đã được làm sạch.
* **Biểu đồ 1:** Vẽ hình donut biểu thị tỷ lệ phần trăm số lượng giao dịch của các phương thức thanh toán.
* **Biểu đồ 2:** Lọc riêng các giao dịch bằng thẻ tín dụng (Credit Card), đếm tần suất của số kỳ trả góp (installments), giới hạn hiển thị 12 kỳ trả góp phổ biến nhất.
* **Biểu đồ 3:** Ghép dữ liệu thanh toán với tháng đặt hàng từ đơn hàng, gom nhóm tính tổng doanh thu theo tháng và loại thanh toán, dùng Plotly `px.area()` vẽ biểu đồ diện tích chồng (Stacked Area GMV Trend).
* **Biểu đồ 4:** Vẽ biểu đồ hộp so sánh phân phối giá trị thanh toán thực tế của từng loại hình thanh toán.

---

## 5. Các Insights Quan Trọng Rút Ra Từ EDA

Từ các biểu đồ phân tích thực tế, chúng ta rút ra các kết luận kinh doanh cốt lõi sau:

### 5.1. Logistics & Sự Hài Lòng Của Khách Hàng (Sự Thật Về 1-Sao)
* **Thời gian giao hàng là yếu tố sống còn:** Từ biểu đồ Box plot so sánh số ngày giao hàng với điểm đánh giá, chúng ta thấy rõ mối quan hệ tỷ lệ nghịch. 
  * Khách hàng đánh giá **5 sao** có thời gian nhận hàng trung bình cực nhanh: **10.2 ngày**.
  * Trong khi đó, các khách hàng đánh giá **1 sao** phải chờ đợi trung bình lên tới **21.8 ngày** (lên tới hơn 3 tuần).
  * *Hành động đề xuất:* Olist cần tối ưu hóa logistics ở các chặng đường xa hoặc thiết lập trung tâm phân phối gần các khu vực phía Bắc để rút ngắn thời gian giao hàng, từ đó cải thiện điểm số sao đánh giá.

### 5.2. Sự Chênh Lệch Logistics Địa Lý
* **Sự chậm trễ ở các bang biên giới:** Bang trung tâm São Paulo (SP) có thời gian giao hàng cực tốt (trung bình **8.3 ngày**). Ngược lại, các bang vùng xa như Roraima (RR) trung bình mất tới **28.9 ngày**, Amapá (AP) mất **26.7 ngày**.
* Phí vận chuyển (Freight Value) đến các bang vùng xa này cũng cao hơn gấp 2-3 lần so với khu vực Đông Nam.

### 5.3. Sự Centralization (Tập Trung Hóa) Địa Lý
* **Thị trường cốt lõi:** Bang São Paulo đóng vai trò trung tâm kinh tế của nền tảng khi chiếm tới **42% tổng lượng đơn hàng** toàn Brazil và tập trung gần **60% người bán (sellers)**.
* Sự mismatch này chỉ ra cơ hội: Olist nên mở rộng mạng lưới sellers tại các bang vùng Nam và Đông Bắc khác để rút ngắn khoảng cách vận chuyển tới khách hàng ở các vùng lân cận đó.

### 5.4. Hành Vi Tài Chính & Trả Góp
* **Thẻ tín dụng thống trị dòng tiền:** Thẻ tín dụng chiếm **73.9% tổng số giao dịch**, nhưng đóng góp tới hơn **80% tổng giá trị GMV** do giá trị trung bình của đơn thẻ tín dụng cao hơn nhiều so với Boleto hay Debit Card.
* **Thói quen trả góp:** Người tiêu dùng Brazil cực kỳ ưa chuộng hình thức trả góp. Mặc dù trả thẳng 1 lần phổ biến nhất (35%), có tới **48% người mua chọn chia nhỏ thanh toán từ 2 đến 6 kỳ**.
* *Hành động đề xuất:* Olist cần giữ vững sự ổn định của cổng thanh toán thẻ tín dụng và đưa ra các chương trình kích cầu, miễn phí lãi suất trả góp cho các đơn hàng có giá trị cao.

---

## 6. Giải Thích Mã Nguồn Streamlit Dashboard

Ứng dụng Streamlit Dashboard được thiết kế theo cấu trúc chuyên nghiệp, phân tách rõ ràng phần kết nối dữ liệu và phần hiển thị trang giao diện.

### 6.1. Module Kết Nối Cơ Sở Dữ Liệu (`utils/db.py`)
* Sử dụng decorator `@st.cache_resource` trên hàm khởi tạo `get_engine()`. Điều này đảm bảo ứng dụng Streamlit chỉ khởi tạo kết nối cơ sở dữ liệu duy nhất một lần khi khởi động, tránh việc tạo lại engine gây lãng phí tài nguyên trên mỗi lượt tương tác của người dùng.
* Sử dụng decorator `@st.cache_data(ttl=3600)` trên các hàm truy vấn dữ liệu (`load_table`, `load_view`, `run_query`). Khi người dùng thay đổi bộ lọc trên sidebar, Streamlit sẽ quét lại file code để vẽ lại giao diện. Nhờ có `st.cache_data`, dữ liệu truy vấn từ SQL Server sẽ được lưu tạm trong bộ nhớ RAM trong vòng 1 giờ, giúp trang tải lại ngay lập tức mà không cần kết nối lại SQL Server để kéo dữ liệu.

### 6.2. File Khởi Động (`app.py`)
* Định cấu hình bố cục trang Streamlit là màn hình rộng (`layout="wide"`) và trạng thái thanh sidebar mở rộng.
* Đọc bảng đơn hàng và khách hàng để xác định phạm vi ngày tháng lớn nhất/nhỏ nhất và danh sách các bang phục vụ bộ lọc trên sidebar.
* Khi người dùng điều chỉnh bộ lọc ngày hoặc chọn các bang:
  * Ứng dụng lọc dữ liệu dựa trên Pandas và lưu kết quả vào `st.session_state["filtered_orders"]` và `st.session_state["filtered_customers"]`.
  * Dùng lệnh `st.switch_page("pages/1_overview.py")` để định tuyến người dùng tự động chuyển sang trang tổng quan.

### 6.3. Trang Tổng Quan (`pages/1_overview.py`)
* Đọc DataFrame đã được lọc từ `st.session_state`.
* Tính toán nhanh các chỉ số KPI:
  * `gmv`: Tổng giá trị thanh toán của các đơn trong bộ lọc.
  * `total_orders`: Tổng đơn hàng.
  * `aov`: Trung bình đơn hàng (`gmv / total_orders`).
  * `delivery_rate`: Tỷ lệ giao hàng thành công.
* Hiển thị các chỉ số này lên các thẻ KPI trực quan bằng `st.columns` và `st.metric`.
* Gọi các hàm vẽ biểu đồ từ module `utils/charts.py` và hiển thị bằng lệnh `st.plotly_chart(fig, use_container_width=True)`.

### 6.4. Trang Phân Bố Địa Lý (`pages/2_customer_map.py`)
* Chứa tối ưu hóa tải map ngoại tuyến (Offline Optimization) như đã giải thích ở chương trước, giúp ứng dụng không bị crash khi không có mạng.
* Hiển thị bản đồ Choropleth và tích hợp bản đồ nhiệt độ Folium Heatmap động bằng lệnh `st_folium(m, width="100%", height=500)`.

### 6.5. Trang Phân Tích Thanh Toán (`pages/3_payments.py`)
* Hiển thị hành vi trả góp bằng biểu đồ thanh dọc.
* Vẽ biểu đồ hộp phân phối giá trị đơn và biểu đồ diện tích chồng thể hiện xu hướng dòng tiền.
* Hiển thị thêm biểu đồ Histogram phân phối giá trị các đơn hàng nhỏ dưới R$ 1000.
