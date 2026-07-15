# Giải thích dự án cho người mới bắt đầu

> File này giải thích **toàn bộ dự án từ A đến Z** bằng ngôn ngữ đời thường,
> dành cho người **chưa biết gì** về lập trình, SQL hay Machine Learning.
> Đọc xong file này bạn sẽ hiểu: dự án làm gì, vì sao làm, và mỗi thư mục/file
> đóng vai trò gì.

---

## Phần 0. Nói thật ngắn gọn: Dự án này là gì?

Tưởng tượng bạn là chủ một sàn thương mại điện tử (giống Shopee/Lazada) tên là
**Olist** ở Brazil. Mỗi ngày có hàng chục nghìn đơn hàng. Sau khi nhận hàng,
khách chấm sao (1 → 5 ⭐) và đôi khi để lại bình luận.

**Vấn đề:** Review xấu (1–3 ⭐) làm mất uy tín. Phần lớn nguyên nhân review xấu
là do **giao hàng trễ/lâu**. Nếu biết trước đơn nào *sắp* bị chê, đội chăm sóc
khách hàng (CSKH) có thể gọi điện xin lỗi, ưu tiên giao nhanh → cứu được review.

Dự án này xây một **"dây chuyền dữ liệu" (pipeline)** hoàn chỉnh để:

1. **Dự đoán đơn nào sắp bị review xấu** — *trước khi* khách kịp chấm sao.
2. **Chia khách hàng thành các nhóm** (mới, trung thành, sắp rời bỏ...) để chăm
   sóc đúng cách.

Đây là một **đồ án môn học (ADY201m)** kiểu "portfolio" — tức là làm bài bản
như một dự án thật ở công ty để chứng minh năng lực, không chỉ chạy cho có.

---

## Phần 1. Các từ ngữ cần biết (giải thích siêu đơn giản)

Trước khi đi sâu, đây là vài thuật ngữ sẽ gặp liên tục:

| Thuật ngữ | Giải thích dễ hiểu |
|---|---|
| **Data / Dữ liệu** | Thông tin được lưu lại: đơn hàng, khách, giá, ngày giao... |
| **CSV** | File bảng tính (như Excel) lưu dữ liệu thô, mỗi dòng 1 bản ghi. |
| **SQL Server** | Một **kho chứa dữ liệu** khổng lồ và thông minh. Ta "hỏi" nó bằng ngôn ngữ **SQL** (ví dụ: "cho tôi tổng doanh thu tháng 3"). |
| **Python** | Ngôn ngữ lập trình dùng để tính toán, vẽ biểu đồ, huấn luyện AI. |
| **Pipeline** | "Dây chuyền sản xuất" dữ liệu: thô → sạch → phân tích → mô hình → sản phẩm. Từng công đoạn nối tiếp nhau. |
| **EDA** | *Exploratory Data Analysis* — "đi dạo" trong dữ liệu, vẽ biểu đồ để hiểu nó nói gì. |
| **Machine Learning (ML)** | Dạy máy tính **tự tìm quy luật** từ dữ liệu cũ để dự đoán cái mới. |
| **Model / Mô hình** | "Bộ não" đã học xong, nhận đầu vào → cho ra dự đoán. |
| **Feature** | Đặc trưng = các cột thông tin dùng làm đầu vào cho model (giá, số ngày giao...). |
| **Train / Huấn luyện** | Cho model "học" từ dữ liệu cũ. |
| **Notebook (.ipynb)** | File vừa viết code vừa ghi chú vừa hiện biểu đồ — như một "bài thí nghiệm" có lời giải thích. |
| **API** | "Cửa sổ dịch vụ": chương trình khác gửi câu hỏi vào, nhận kết quả ra. |
| **Dashboard** | Trang web hiển thị biểu đồ đẹp cho người không biết code xem. |

---

## Phần 2. Bức tranh tổng thể: dữ liệu đi qua 6 chặng

Hãy hình dung dữ liệu như nguyên liệu thô đi qua một nhà máy:

```
①  9 file CSV thô (tải từ Kaggle)
        │  nạp vào kho
        ▼
②  SQL SERVER  ──  làm sạch dữ liệu + tạo "VIEW" (bảng đã xử lý sẵn)
        │  Python đọc dữ liệu sạch ra
        ▼
③  EDA  ──  vẽ biểu đồ để hiểu dữ liệu (doanh thu, giao hàng, bản đồ...)
        │
        ▼
④  FEATURE ENGINEERING  ──  chế biến dữ liệu thành "đặc trưng" cho AI học
        │
        ▼
⑤  MACHINE LEARNING  ──  huấn luyện 2 mô hình (dự đoán review + chia nhóm khách)
        │  lưu "bộ não" ra file .pkl
        ▼
⑥  SẢN PHẨM  ──  API (FastAPI) + Dashboard (Streamlit) để dùng thật
```

**Nguyên tắc vàng của dự án:**
- **SQL Server lo phần dữ liệu** (làm sạch, tính toán logic kinh doanh).
- **Python lo phần AI** (huấn luyện model, vẽ biểu đồ, làm sản phẩm).
- **Dữ liệu thô không bao giờ bị sửa** — luôn giữ bản gốc để làm lại khi cần.

---

## Phần 3. Dữ liệu gốc — 9 cái bảng

Dữ liệu thật của Olist, tải từ Kaggle, gồm **9 bảng** (~100.000 đơn hàng, ~600.000
dòng tổng cộng). Hình dung như 9 sheet Excel liên kết với nhau bằng mã ID:

| Bảng | Chứa gì |
|---|---|
| `orders` | Đơn hàng + các mốc thời gian (đặt, giao, hẹn giao) |
| `order_items` | Sản phẩm trong đơn (giá, phí ship) |
| `order_payments` | Thanh toán (loại thẻ, trả góp) |
| `order_reviews` | **Số sao review** ← đây là cái ta muốn dự đoán |
| `customers` | Khách hàng + bang đang ở |
| `products` | Thông tin sản phẩm |
| `sellers` | Người bán |
| `geolocation` | Tọa độ địa lý (vẽ bản đồ) |
| `category_translation` | Dịch tên ngành hàng từ tiếng Bồ → tiếng Anh |

Các bảng nối với nhau qua mã chung, ví dụ: 1 `order` có 1 `customer`, có nhiều
`order_items`, có 1 `review`...

---

## Phần 4. Đi qua từng thư mục (cấu trúc dự án)

Khi mở thư mục `ADY201m/`, bạn sẽ thấy:

### 📁 `data/` — Dữ liệu thô
9 file CSV gốc + vài file kết quả (bản đồ HTML, file địa lý). Đây là "kho nguyên
liệu". **Không bao giờ sửa trực tiếp.**

### 📁 `sql/` — Phần xử lý dữ liệu (SQL Server)
Các file `.sql` được **đánh số theo thứ tự chạy**:
- `00_ingest_check.sql` → kiểm tra dữ liệu vừa nạp có đúng/đủ không.
- `01_setup_and_keys.sql` → tạo khóa chính/khóa ngoại (liên kết các bảng).
- `02`...`06_data_cleaning_*.sql` → **làm sạch** từng bảng: ép đúng kiểu ngày
  tháng, xóa dòng hỏng, xóa review trùng lặp.
- `07_views/` → tạo các **VIEW**. VIEW giống như một "bảng ảo" đã tính sẵn, ví dụ:
  - `revenue_analysis` → doanh thu theo tháng.
  - `delivery_tracking` → thời gian giao hàng theo bang.
  - `rfm_aggregation` / `rfm_segments` → phân tích khách hàng (xem Phần 6).
  - `payment_methods` → thống kê thanh toán.
- `08_model_features.sql` → gom tất cả thành **bảng đặc trưng** cho AI học
  (95.746 đơn, mỗi đơn 1 dòng).

> **Vì sao tách VIEW?** Để mọi nơi khác (notebook, dashboard) chỉ cần gõ
> `SELECT * FROM tên_view` là có ngay dữ liệu sạch, không phải viết lại logic
> phức tạp. Khi đổi cách tính, chỉ sửa 1 chỗ.

### 📁 `src/` — "Bộ công cụ" Python dùng chung
Đây là **trái tim code** của dự án. Mỗi file làm **đúng 1 việc** (dễ sửa, dễ test):

| File | Nhiệm vụ |
|---|---|
| `db.py` | Kết nối tới SQL Server. Mọi nơi cần dữ liệu đều gọi vào đây. |
| `clean.py` | Chạy toàn bộ các file SQL làm sạch chỉ bằng **1 lệnh**. |
| `extract.py` | Lấy dữ liệu từ VIEW ra dạng bảng Python (DataFrame). |
| `features.py` | "Chế biến" thêm đặc trưng (tỷ lệ ship/giá, giao trễ hay không...). |
| `train_model.py` | Huấn luyện + dò tham số tốt nhất cho model. |
| `evaluate.py` | Chấm điểm model (đo độ chính xác). |
| `segment.py` | Chia nhóm khách hàng (Model B). |
| `predict.py` | Dùng model đã học để dự đoán đơn/khách mới. |
| `diagnostics.py` | Kiểm tra model có "học vẹt" (overfit) hay "học dốt" (underfit). |
| `interpret.py` | Giải thích **vì sao** model dự đoán như vậy (SHAP). |

> **Tại sao quan trọng?** Notebook chỉ **gọi** các hàm này rồi hiện kết quả.
> Logic thật nằm gọn trong `src/`. Đây là dấu hiệu của một dự án **chuyên nghiệp**
> (giống cách công ty thật làm) chứ không phải code lộn xộn trong notebook.

### 📁 `notebooks/` — Các "bài thí nghiệm" có lời giải
File `.ipynb` chạy từng bước, có biểu đồ và giải thích:
- `00_*` → nạp dữ liệu + kết nối SQL (chạy 1 lần lúc setup).
- `01_EDA`, `02_customer_map`, `03_payments` → **khám phá dữ liệu** bằng biểu đồ.
- `04_modeling_review_score` → huấn luyện **Model A** (dự đoán review).
- `05_clustering_kmeans` → huấn luyện **Model B** (chia nhóm khách).
- `06_overfit_underfit_check` → kiểm tra sức khỏe Model A.
- `07_model_a_interpretability` → giải thích Model A + chọn ngưỡng theo chi phí.
- `08_clustering_improve` → cải thiện Model B.

### 📁 `models/` — "Bộ não" đã huấn luyện
Các file `.pkl` là model đã học xong, lưu lại để dùng ngay mà không phải học lại:
- `dissatisfaction_model.pkl` → dự đoán review xấu (model chính).
- `review_score_model.pkl` → dự đoán 1–5 sao (model phụ).
- `kmeans_model.pkl` / `kmeans_log_model.pkl` → chia nhóm khách.

> Các file này **không** được đưa lên GitHub (có thể nặng) — ai cần thì chạy
> notebook để tạo lại.

### 📁 `server/` — Đóng gói thành dịch vụ (MLOps)
- `api.py` → biến model thành **API** (FastAPI). Gửi thông tin 1 đơn → nhận về
  xác suất bị review xấu.
- `streamlit_demo.py` → trang web demo để bấm thử trực tiếp.

### 📁 `dashboard/` — Trang web báo cáo (Streamlit)
- `app.py` + `pages/` → dashboard nhiều trang: tổng quan, bản đồ khách, thanh toán.
- `utils/` → các hàm vẽ biểu đồ + kết nối DB dùng chung.

### 📁 `reports/` & `docs/`
- `reports/evaluation_report.md` → **báo cáo kết quả model** (số liệu thật).
- `reports/audit_report.txt` → báo cáo chất lượng dữ liệu.
- `docs/olist_pipeline_report.md` → tài liệu thiết kế chi tiết toàn pipeline.

### Vài file ở thư mục gốc
- `requirements.txt` → danh sách thư viện cần cài (`pip install -r requirements.txt`).
- `.env` → chứa thông tin kết nối SQL Server (không đưa lên GitHub).
- `README.md` → bản tóm tắt dự án.
- `.gitignore` → danh sách file **không** đưa lên GitHub (data, model, mật khẩu).

---

## Phần 5. Model A — Dự đoán review xấu (giải thích cơ chế chi tiết)

Đây là **sản phẩm chính** của dự án. Phần này sẽ đi sâu vào **cách mọi thứ hoạt
động bên trong**, không chỉ kết quả.

### 5.1. Ý tưởng cốt lõi: "học từ quá khứ để đoán tương lai"
Model giống một nhân viên mới được cho xem ~95.000 đơn cũ kèm số sao khách đã
chấm. Nó tự rút ra quy luật kiểu *"đơn giao trễ + phí ship cao thường bị 1-2
sao"*. Sau khi học xong, đưa cho nó 1 đơn **mới** (chưa có review), nó **đoán
trước** khả năng bị chê. Đây gọi là **học có giám sát** (supervised learning):
có sẵn "đáp án" (số sao) để học theo.

### 5.2. Mẹo quan trọng nhất: tránh "gian lận" (data leakage)
Dữ liệu có cột **bình luận** của khách. Nếu cho model đọc bình luận, nó đoán
"chuẩn" gần 100% — **nhưng vô dụng trong thực tế**, vì tại thời điểm cần dự đoán
(ngay sau khi giao), khách *chưa* viết bình luận! Cho model học từ thông tin
"đến từ tương lai" gọi là **data leakage** (rò rỉ dữ liệu) → điểm số đẹp giả tạo.

Dự án **cố tình bỏ** cột bình luận, chỉ dùng thông tin **đã biết tại thời điểm
giao hàng** (known-at-prediction-time): số ngày giao, giao trễ bao nhiêu, giá,
phí ship, loại thanh toán... → ban đầu enrich **28 đặc trưng**, sau đó **tỉa còn 22
cột** thực sự có ích (theo *permutation importance*, bỏ cột trùng lặp/vô nghĩa mà
accuracy không đổi — xem `src/features.py`).

### 5.3. Bước "chế biến nguyên liệu" — Preprocessing (cơ chế)
Máy tính **chỉ hiểu số**, và các thuật toán cần dữ liệu ở dạng "chuẩn hóa". Trong
[features.py](src/features.py), một **preprocessor** (`ColumnTransformer`) xử lý
2 loại cột khác nhau:

**a) Cột số (numeric)** — ví dụ `price`, `delivery_days`:
- `SimpleImputer(median)`: vài cột thiếu dữ liệu (< 1.4%) → **điền giá trị giữa
  (median)** vào chỗ trống, để không bị lỗi.
- `StandardScaler`: **đưa mọi cột về cùng "thang đo"**. Vì sao cần? `price` có thể
  hàng trăm, `item_count` chỉ 1-2. Không chuẩn hóa thì model tưởng `price` "quan
  trọng" hơn chỉ vì con số to. Scaler biến mỗi cột thành "lệch bao nhiêu so với
  trung bình" (trung bình = 0, độ lệch chuẩn = 1) → công bằng.

**b) Cột hạng mục (categorical)** — ví dụ `payment_type`, `customer_state`:
- `OneHotEncoder`: máy không hiểu chữ "credit_card". Kỹ thuật này **biến mỗi giá
  trị thành 1 cột 0/1**. Ví dụ cột `payment_type` thành các cột `là_credit_card?`,
  `là_boleto?`... với giá trị 1 (đúng) hoặc 0 (sai). Sau bước này, 22 đặc trưng
  "nở" ra thành ~150 cột số.
- `handle_unknown='ignore'`: gặp giá trị lạ chưa từng thấy lúc học → bỏ qua, không
  crash.

> **Cơ chế Pipeline:** preprocessor + thuật toán được gói chung thành 1 "dây
> chuyền" (`Pipeline`). Khi gọi `.predict()`, dữ liệu **tự động** chạy qua chế
> biến rồi mới tới model — không bao giờ quên bước nào, và đơn mới được xử lý
> **y hệt** lúc train.

### 5.4. Ba thuật toán được thử (cơ chế từng loại)

Dự án thử **3 cách học khác nhau** rồi chọn cái tốt nhất:

**① Logistic Regression (Hồi quy Logistic)** — *đơn giản nhất*
Vẽ một "đường ranh giới" phân chia đơn tốt/xấu. Mỗi đặc trưng được gán một
**trọng số** (giao trễ → trọng số dương lớn = đẩy về "xấu"). Cộng tất cả lại,
ép qua một hàm để ra **xác suất 0→1**. Nhanh, dễ hiểu, nhưng chỉ vẽ được ranh
giới "thẳng" → kém khi quy luật phức tạp.

**② Random Forest (Rừng ngẫu nhiên)** — *nhiều cây bỏ phiếu*
- "Cây quyết định" (decision tree) là chuỗi câu hỏi Có/Không: *"giao trễ > 5
  ngày? → Có → phí ship cao? → Có → khả năng xấu"*.
- Random Forest trồng **hàng trăm cây**, mỗi cây học từ một phần dữ liệu + một
  phần đặc trưng **ngẫu nhiên** khác nhau. Khi dự đoán, **tất cả cây bỏ phiếu**,
  lấy đa số. Nhiều cây "khác góc nhìn" gộp lại → giảm sai lầm cá nhân, bắt được
  quy luật cong/phức tạp.
- Tham số chính: `n_estimators` (số cây), `max_depth` (cây sâu bao nhiêu),
  `min_samples_leaf` (mỗi lá tối thiểu mấy mẫu — chặn cây học vẹt).

**③ XGBoost (Gradient Boosting)** — *cây học sửa lỗi nhau* — **thắng cuộc**
- Cũng dùng cây, nhưng **trồng tuần tự**: cây sau **chuyên sửa lỗi** của các cây
  trước. Mỗi vòng tập trung vào những đơn mà model hiện tại đang đoán sai → dần
  dần mạnh lên. Đây là kỹ thuật mạnh nhất cho dữ liệu dạng bảng.
- Tham số chính: `learning_rate` (sửa lỗi nhanh/chậm), `subsample` &
  `colsample_bytree` (mỗi cây chỉ dùng một phần dữ liệu/cột < 100% → chống học
  vẹt), `max_depth`.

### 5.5. Xử lý "dữ liệu lệch" (imbalance) — cơ chế quan trọng
Vấn đề: **59% đơn là 5 sao**, chỉ ~21% là "không hài lòng". Nếu cứ đoán bừa "đơn
nào cũng tốt" thì đã đúng ~79% — model "lười" sẽ làm vậy và **bỏ sót hết đơn
xấu** (đúng cái ta cần bắt!).

Cách chữa — **phạt nặng hơn khi đoán sai lớp hiếm**:
- RF & LogReg: `class_weight='balanced'` → lớp hiếm được "tính điểm" cao hơn.
- XGBoost: `scale_pos_weight` (bài nhị phân) hoặc `sample_weight` nghịch đảo tần
  suất (bài 5-class) — xem `xgb_sample_weights()` trong [features.py](src/features.py).
  Thiếu bước này, F1-macro tụt từ ~0.30 → ~0.24 (model sụp về đoán toàn 5★).

### 5.6. Dò tham số tốt nhất — Optuna + Cross-Validation (cơ chế)
Mỗi thuật toán có nhiều "núm vặn" (tham số). Dò tay rất lâu → dùng **Optuna** tự
động (xem [train_model.py](src/train_model.py)):

- **Optuna (TPE sampler):** thử 30 bộ tham số mỗi model, nhưng **không mò ngẫu
  nhiên** — nó *học từ các lần thử trước* để đoán vùng tham số hứa hẹn, hội tụ
  nhanh tới bộ tốt.
- **Cross-Validation 5-fold (StratifiedKFold):** để chấm điểm một bộ tham số mà
  **không gian lận**, chia tập train thành 5 phần. Lần lượt: học trên 4 phần,
  kiểm tra trên 1 phần còn lại → làm 5 lần, lấy điểm trung bình. "Stratified"
  = mỗi phần giữ đúng tỷ lệ lớp (21% xấu) để công bằng. Cách này cho biết model
  **tổng quát hóa** tốt không, chứ không chỉ thuộc lòng.
- **Seed = 42 cố định:** để chạy lại ra kết quả gần như giống nhau (tái lập được).

### 5.7. Hai phiên bản bài toán & vì sao chọn bản 2 lớp
1. **A1 — Đoán đúng số sao 1–5** (5 lớp): **rất khó**, F1-macro chỉ **0.304**
   (không đạt mốc 0.35). Lý do cơ chế: macro-F1 coi 5 lớp **ngang nhau**, mà
   2★/3★ quá hiếm và đặc trưng giao dịch không đủ tách 2★ với 3★ với 4★. Đây là
   **trần thật** của bài toán (đã chứng minh ở mục 5.9), không phải lỗi tuning.
2. **A2 — Đoán "hài lòng" / "không hài lòng"** (2 lớp: review ≤ 3 sao = xấu):
   gộp về 2 lớp **bỏ được** chuyện phân biệt các mức giữa khó nhằn, tập trung
   vào tín hiệu rõ nhất → **đạt cả 2 mốc** và đúng câu hỏi kinh doanh. Đây là
   **deliverable chính**.

### 5.8. Hiểu các chỉ số đánh giá (đây là phần hay gây rối)
Trước hết, 4 loại kết quả của một dự đoán nhị phân (**confusion matrix**):

| | Thực tế: XẤU | Thực tế: TỐT |
|---|---|---|
| **Đoán XẤU** | TP (bắt đúng) ✅ | FP (báo nhầm) ⚠️ |
| **Đoán TỐT** | FN (bỏ sót) ❌ | TN (đúng) ✅ |

- **Precision (độ chính xác)** = trong số đơn model **báo xấu**, bao nhiêu % đúng
  thật = TP / (TP+FP). Cao = ít báo nhầm.
- **Recall (độ phủ)** = trong số đơn **thật sự xấu**, model bắt được bao nhiêu %
  = TP / (TP+FN). Cao = ít bỏ sót.
- **F1** = trung bình điều hòa của Precision và Recall — một con số cân bằng cả
  hai. Báo nhầm nhiều *hoặc* bỏ sót nhiều đều kéo F1 xuống.
- **ROC-AUC** = khả năng **xếp hạng** đúng (đơn xấu có điểm rủi ro cao hơn đơn
  tốt). 0.5 = đoán bừa, 1.0 = hoàn hảo. Dự án đạt **0.713**.
- **PR-AUC** = giống ROC-AUC nhưng tập trung vào lớp hiếm — phù hợp dữ liệu lệch.
  Đạt 0.506, **gấp ~2.4×** mức ngẫu nhiên (0.21).

**Kết quả Model A (bản 2 lớp, XGBoost) — ĐẠT ✅**

| Chỉ số | Giá trị | Mốc | |
|---|---|---|---|
| ROC-AUC | **0.713** | ≥ 0.70 | ✅ |
| F1 (lớp xấu) | **0.457** | ≥ 0.45 | ✅ |
| PR-AUC | 0.506 | ~2.4× baseline | ✅ |
| Accuracy | 0.76 | — | |

Confusion matrix thật: `[[12778, 2339], [2046, 1987]]` → bắt được **1.987/4.033 ≈
49%** đơn xấu ở ngưỡng cân bằng F1.

### 5.9. Kiểm tra "sức khỏe" model: Overfit vs Underfit (cơ chế chẩn đoán)
Xem [diagnostics.py](src/diagnostics.py) + notebook 06. Hai "bệnh" của model:
- **Overfit (học vẹt):** thuộc lòng dữ liệu train kể cả nhiễu → giỏi trên train
  nhưng **dốt trên dữ liệu mới**. Dấu hiệu: điểm train **cao hơn hẳn** điểm test.
- **Underfit (học dốt):** model quá đơn giản → **cả train lẫn test đều thấp**.

**Cách đo 1 — Train-vs-test gap:**

| Bài toán | Train | Test | Gap | Kết luận |
|---|---|---|---|---|
| 5-class F1-macro | 0.317 | 0.318 | ~0 | Không overfit, nhưng cả 2 thấp → **underfit/chạm trần** (high bias) |
| Nhị phân ROC-AUC | 0.758 | 0.763 | ~0 | **Tổng quát hóa tốt** |

Gap ≈ 0 ở cả hai → **loại trừ overfit**. 5-class thấp là do **trần của bài toán**
(thiếu tín hiệu để tách các mức sao), không phải học vẹt → tune thêm vô ích.

**Cách đo 2 — Learning curve:** vẽ điểm theo lượng dữ liệu tăng dần. Bài nhị phân:
2 đường (train & validation) **hội tụ** khi đủ dữ liệu → khỏe mạnh. Bài 5-class:
cả 2 **bão hòa ở mức thấp** → thêm dữ liệu cũng không cứu được (giới hạn bias).

> **Kỹ thuật chống overfit đã dùng:** cross-validation, giới hạn độ phức tạp cây
> (`max_depth`, `min_samples_leaf`), regularization (`C`, `subsample`), giữ tập
> test 20% chỉ chạm **đúng 1 lần** cuối cùng, và bỏ data leakage.

### 5.10. Chọn ngưỡng theo chi phí kinh doanh (cơ chế)
Model cho ra **xác suất** (0→1). Cần một **ngưỡng**: trên ngưỡng → cảnh báo "xấu".
Xem `threshold_*` trong [evaluate.py](src/evaluate.py):
- Ngưỡng mặc định 0.5 không phải lúc nào cũng tốt nhất.
- Mặc định dự án chọn ngưỡng **tối đa F1** (~0.52) trên dữ liệu train (không đụng
  test → không gian lận).
- **Theo chi phí:** nếu bỏ sót 1 khách bực (FN) tốn **gấp 5 lần** báo nhầm 1 đơn
  (FP), ta quét mọi ngưỡng tìm cái có **tổng chi phí `5·FN + FP` nhỏ nhất** → ra
  ngưỡng **0.42**. Hạ ngưỡng = cảnh báo "rộng tay" hơn → **recall tăng 0.51 →
  0.71** (bắt thêm ~800 đơn rủi ro). Đây là "núm vặn vận hành" tùy chiến lược.

### 5.11. Giải thích "vì sao" — SHAP (cơ chế)
Model không nên là "hộp đen". Xem [interpret.py](src/interpret.py):
- **SHAP** chia điểm dự đoán của từng đơn thành **đóng góp của từng đặc trưng**:
  feature này đẩy +bao nhiêu (về phía "xấu"), feature kia kéo −bao nhiêu (về "tốt").
  Nền tảng từ lý thuyết trò chơi (chia "công" công bằng cho từng người chơi).
- Dự án dùng **TreeSHAP sẵn trong XGBoost** (`pred_contribs=True`) → không cần cài
  thêm thư viện.
- **Kết quả:** đặc trưng đẩy rủi ro mạnh nhất là **nhóm giao hàng** —
  `delivery_delay_days` (giao trễ) > `delivery_days` (giao lâu) > `item_count`.
  → **Đòn bẩy hành động:** giao nhanh hơn + đặt kỳ vọng giao sát thực tế sẽ giảm
  review xấu. (Lưu ý: SHAP cho biết *tương quan* model học được, không khẳng định
  *nhân quả*.)

---

## Phần 6. Model B — Chia nhóm khách hàng (RFM + KMeans, cơ chế)

Khác Model A, đây là **học KHÔNG giám sát**: **không có "đáp án"** cho trước, model
tự tìm các nhóm khách giống nhau ẩn trong dữ liệu.

### 6.1. RFM — ba con số mô tả một khách hàng
Mỗi khách được tóm tắt bằng 3 số (tính sẵn bằng SQL ở view `RFM_Aggregation`):
- **R**ecency: lần cuối mua cách đây bao nhiêu ngày? (nhỏ = tốt, mới mua)
- **F**requency: đã mua bao nhiêu lần? (lớn = tốt, trung thành)
- **M**onetary: tổng chi tiêu bao nhiêu? (lớn = tốt, khách sộp)

Dữ liệu: **93.350 khách**, mỗi khách 1 dòng.

### 6.2. KMeans hoạt động thế nào (cơ chế từng bước)
KMeans gom khách thành K cụm. Với K=4, nó lặp lại:
1. **Đặt đại 4 "tâm cụm"** (centroid) ngẫu nhiên.
2. **Gán** mỗi khách vào tâm **gần nhất** (đo bằng khoảng cách trong không gian R/F/M).
3. **Dời mỗi tâm** về vị trí trung bình của các khách vừa gán cho nó.
4. Lặp lại 2–3 cho tới khi các tâm **không dịch nữa** → xong.

Kết quả: 4 nhóm khách "tự nhiên", khách trong cùng cụm giống nhau, khác cụm thì
khác nhau. (`n_init=10`: chạy 10 lần với điểm khởi đầu khác nhau, lấy kết quả tốt
nhất — tránh xui rủi khởi đầu xấu.) Xem [segment.py](src/segment.py).

### 6.3. Vì sao phải Scale trước? (cơ chế bắt buộc)
KMeans đo **khoảng cách**, nên rất nhạy với thang đo. `monetary` cỡ hàng trăm,
`frequency` chỉ 1-2 → nếu không xử lý, khoảng cách bị `monetary` thống trị,
`frequency` gần như vô hình. `StandardScaler` đưa cả 3 về cùng thang → công bằng.
Scaler **nằm trong pipeline** nên khách mới được xử lý y hệt lúc train.

### 6.4. Chọn K = mấy cụm? (2 phương pháp xác nhận chéo)
**a) Elbow method (khuỷu tay):** vẽ **inertia** (tổng khoảng cách từ khách tới tâm
cụm của nó — càng nhỏ cụm càng "chặt") theo K = 2→10. Inertia luôn giảm khi K
tăng, nhưng tới một điểm thì giảm chậm hẳn — tạo hình "khuỷu tay". Ở đây gãy rõ
tại **K=4** (K3→4 giảm ~45k, K4→5 chỉ −15k) → chọn K=4.

**b) Silhouette & Davies-Bouldin (xác nhận khách quan):** trong nhóm K≥3, **K=4**
cho silhouette cao nhất (0.49 — cụm tách rõ) và Davies-Bouldin thấp (0.68 — cụm
gọn). → Xác nhận lựa chọn K=4 từ Elbow.

### 6.5. Cải tiến quan trọng: phép biến đổi log (cơ chế & lý do)
**Vấn đề bản thô:** `monetary` lệch phải rất nặng (median 108 nhưng max 13.664).
Vài nghìn khách siêu chi → KMeans **lãng phí cả 1 cụm chỉ để cô lập ~2.400 khách
outlier**, còn ~88k khách bị nhồi vào 2 cụm chỉ khác mỗi recency.

**Cách chữa — `log1p`:** áp hàm logarit lên R/F/M trước khi scale. Log **nén cái
đuôi** giá trị cực lớn lại, khiến chênh lệch giữa khách chi 100 và 1.000 trở nên
"vừa phải". Kết quả: monetary **phân tầng cho TOÀN BỘ khách** (thấp/trung/cao)
thay vì phí 1 cụm cho outlier. (`log1p` = log(1+x), chịu được giá trị 0.)

> Silhouette bản log **thấp hơn** một chút — nhưng đó là vì đã bỏ "độ tách giả"
> do outlier tạo ra. Đánh đổi đúng: lấy **ý nghĩa kinh doanh** thay cho con số đẹp.
> Lưu 2 model: `kmeans_model.pkl` (thô) + `kmeans_log_model.pkl` (cải tiến, dùng
> cho API).

### 6.6. Kết quả: 4 nhóm khách hàng + hành động (bản log)

| Nhóm | Đặc điểm (R/F/M) | Nên làm gì |
|---|---|---|
| Khách mới / đang hoạt động | Mới mua (R gần), 1 lần | Onboarding, gợi ý mua thêm (upsell) |
| Giá trị thấp đang nguội | Lâu không mua, chi ít | Win-back rẻ tiền (email, ưu đãi nhẹ) |
| Giá trị cao đang nguội | Lâu không mua, **từng chi nhiều** | Ưu tiên chăm sóc cá nhân — mất nhóm này **tốn nhất**! |
| Trung thành / mua lặp lại | Mua nhiều lần (F~2.1) | Loyalty, giới thiệu bạn bè (referral) |

> **Cách API tự đặt tên cụm:** trong [api.py](server/api.py), nó lấy tâm cụm, "giải
> log + giải scale" về R/F/M gốc, rồi suy ra tên theo luật (F≥1.5 → "trung thành";
> R<120 → "khách mới"...) — không hard-code, nên đúng kể cả khi train lại.

---

## Phần 7. Làm sao chạy được dự án này?

### Bước chuẩn bị
```bash
pip install -r requirements.txt        # cài thư viện
```
1. Cài SQL Server, tạo database.
2. Chạy `notebooks/00_import_dataset.ipynb` để nạp 9 file CSV vào SQL Server.
3. Làm sạch dữ liệu: `python -m src.clean` (chạy hết các file SQL `01`→`06`).
4. Chạy `sql/08_model_features.sql` để tạo bảng đặc trưng.
5. Copy `.env.example` → `.env`, chỉnh tên server nếu máy bạn khác.

### Xem biểu đồ (Dashboard EDA)
```bash
streamlit run dashboard/app.py
```

### Huấn luyện model
Chạy lần lượt `notebooks/04`, `05`, `08` → tạo ra các file `.pkl` trong `models/`.

### Demo dự đoán trực tiếp (MLOps)
```bash
uvicorn server.api:app --reload                  # bật API tại http://127.0.0.1:8000/docs
streamlit run server/streamlit_demo.py           # bật demo (cửa sổ khác)
```

API có 4 "cửa":
- `GET /health` → kiểm tra API sống không.
- `POST /predict/dissatisfaction` → gửi đơn → nhận xác suất bị review xấu.
- `POST /predict/review-score` → đoán số sao.
- `POST /predict/segment` → gửi R/F/M → nhận nhóm khách.

---

## Phần 8. Vì sao dự án này "xịn"? (điểm cộng cho người chấm)

1. **End-to-end thật:** từ CSV thô → tận sản phẩm dùng được (API + dashboard),
   không dừng ở "train xong là thôi".
2. **Code sạch:** logic gom trong `src/`, notebook chỉ gọi hàm — đúng chuẩn công ty.
3. **Trung thực với số liệu:** chỗ nào không đạt mốc (5-class F1) thì **nói thẳng**
   kèm chẩn đoán vì sao, rồi chuyển hướng sang bài toán đạt được — đây là tư duy
   khoa học, không "phông bạt" số đẹp.
4. **Chống gian lận dữ liệu (leakage):** cố tình bỏ bình luận để model **dùng được
   thật** ngoài đời.
5. **Giải thích được:** dùng SHAP để nói rõ "vì sao", không phải hộp đen.
6. **Gắn với hành động kinh doanh:** mỗi kết quả đều quy ra "nên làm gì".

---

## Phần 9. Tóm tắt 1 câu

> Dự án lấy dữ liệu thật của một sàn TMĐT Brazil, **làm sạch bằng SQL**, **phân
> tích & huấn luyện AI bằng Python** để (1) **báo trước đơn nào sắp bị chê** nhằm
> can thiệp sớm và (2) **chia khách thành 4 nhóm** để chăm sóc đúng cách — rồi
> đóng gói thành **API + dashboard** dùng được ngay.

---

*Muốn tìm hiểu sâu hơn:* đọc `README.md` (tóm tắt), `docs/olist_pipeline_report.md`
(thiết kế chi tiết), và `reports/evaluation_report.md` (số liệu model đầy đủ).
