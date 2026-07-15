# Project Review — Olist E-Commerce Analytics & ML (ADY201m)

> **Người review:** senior DS/ML Engineer, góc nhìn technical interviewer.
> **Phạm vi:** review end-to-end 6 giai đoạn, dựa **hoàn toàn trên code đã đọc** trong repo.
> **Nguyên tắc:** mọi nhận xét trỏ tới file:dòng cụ thể; chỗ chưa đọc/không chắc ghi rõ `[chưa verify]`.
> **Ngày review:** 2026-07-14.

### Ghi chú phương pháp (minh bạch)

Đã đọc đầy đủ: toàn bộ `sql/` (15 file), notebooks `00_import`/`01`→`08`, toàn bộ `src/` (11 module),
`server/api.py`, `server/streamlit_demo.py`, `dashboard/app.py` + `utils/db.py` + 3 trang `pages/`,
`README.md`, `docs/olist_pipeline_report.md`, `docs/.../phase5-...-design.md`, `reports/evaluation_report.md`,
`reports/audit_report.txt`, `.env.example`, `.gitignore`, `requirements.txt`.
**Chưa đọc line-by-line** (ngoại vi, không ảnh hưởng kết luận ML/leakage — đánh dấu để không suy diễn):
`GIAI_THICH_DU_AN.md` (bản giải thích bình dân), `docs/.../phase5-...-plan.md` (trùng nội dung với spec),
`dashboard/utils/charts.py` (hàm vẽ thuần), `notebooks/00_connect_sql_server.ipynb` (1 cell trivial).

---

## Tóm tắt điều hành

Đây là một portfolio **trên trung bình khá rõ** so với mặt bằng fresher/junior: kỷ luật **data leakage** rất tốt
(loại review text, mọi feature known-at-prediction-time), **chọn metric đúng** (F1-macro cho 5-class, PR-AUC cho
nhị phân imbalance — không rơi vào bẫy accuracy), **train/test split trước tuning**, threshold tune trên
out-of-fold của train (không đụng test), có cả **overfit/underfit diagnostics + learning curve + SHAP + cost-based
threshold**, và **train–serving skew được chặn về mặt kiến trúc** (toàn bộ preprocessing nằm trong sklearn Pipeline
được joblib hoá, serving tái dùng đúng `engineer_features`). EDA **dẫn tới quyết định modeling** thật sự (import
thẳng feature set của model, dạy đúng bài học "correlation ≠ importance"). Code tách module sạch, không hardcode
credential.

**3 rủi ro nghiêm trọng nhất cần fix TRƯỚC khi đưa recruiter:**

1. **Pipeline tái lập bị gãy ngay bước đầu.** `python -m src.clean` chạy trên DB mới sẽ **lỗi** vì các view
   `02–05` + vài view `07_views/` dùng `ALTER VIEW` (không phải `CREATE OR ALTER`) → không thể ALTER view chưa
   tồn tại. Đúng cái claim "reproducible 1 lệnh" là chỗ vỡ đầu tiên.
2. **Lệnh chạy trong tài liệu đã sai đường dẫn.** Thư mục serving đã đổi `serve/` → `server/` nhưng README,
   `olist_pipeline_report.md`, `evaluation_report.md` và cả docstring trong `server/*.py` vẫn ghi `uvicorn serve.api:app`
   → recruiter làm theo sẽ `ModuleNotFoundError`.
3. **Số liệu headline không khớp code hiện tại.** Metric trong `evaluation_report.md` (ROC-AUC 0.724, F1 0.475) là
   từ lần chạy **28 cột**, trong khi feature set đã tỉa còn **22 cột** (tác giả có tự thú, nhưng vẫn để số cũ làm
   headline) → interviewer sẽ hỏi ngay "đây có phải số model bạn đang commit không?".

Ba rủi ro trên **không** phải lỗi mô hình học máy — mô hình đúng về mặt kỹ thuật. Chúng là lỗi **reproducibility &
housekeeping**, nhưng lại rơi đúng vào thứ recruiter kiểm tra đầu tiên (clone về, chạy thử, đối chiếu số). Fix rẻ,
tác động lớn.

---

## ✅ Cập nhật khắc phục (2026-07-14)

**Critical (1/1 ✅):** `ALTER VIEW`→`CREATE OR ALTER VIEW` ở 7 file (02–05 + 3 view trong 07_views) → `python -m src.clean` chạy được trên DB mới.

**Major (7/7 ✅):**
- `serve/`→`server/` trong mọi doc + docstring (README, olist_pipeline_report, GIAI_THICH, evaluation_report, `server/*.py`).
- `src/clean.py` mở rộng chạy `01→08` (thêm 07_views + 08, đều idempotent) + docstring nêu `type_parsing`/nb00 là pre-step; `01` bọc `IF NOT EXISTS` cho mọi PK/FK → idempotent.
- `requirements.txt` pin version toàn bộ + thêm `seaborn`/`pydantic`/`pytest`.
- Thêm `sql/00_create_tables.sql` (DDL all-VARCHAR, `IF OBJECT_ID IS NULL` idempotent) → ingestion tái lập trên DB mới.
- Ghi rõ giới hạn "delivered-only + reviewed-only" + cửa sổ dự đoán trong `evaluation_report.md`.
- Headline 28→22 cột + `load_features` ORDER BY (đã làm ở đợt trước).

**Minor (phần lớn ✅):** `same_state` chuẩn hoá `seller_state` (08) · API `Field(gt=0)`+try/except+lifespan · **19 unit test `tests/` PASS** (features/evaluate/predict/diagnostics) · dedup geolocation deterministic (ORDER BY lat,lng) · doc drift 28→22 + `cluster.py`→`segment.py`/`train.py`→`train_model.py` (nb04/05/06/08) + audit note Phase 2 + narrative `has_voucher` (nb03) · comment order_month cyclic / two-split chủ ý / LogReg lệch spec.

**Đã làm thêm (2026-07-14 đợt 2):** re-run `04→06→07` trên **split ổn định** → số overfit/cost/SHAP hợp lệ (lộ ra 5-class XGBoost overfit train 0.51/test 0.33; nhị phân GOOD gap 6%) · **temporal-split validation** thêm vào nb06 + report (ROC 0.72→0.67 theo thời gian) · khung "hậu-tương-quan bỏ/giữ/giảm chiều" + phân tích RFM (silhouette rule-based −0.05 vs KMeans 0.49) theo nhận xét giảng viên.

**Còn treo (chủ ý / lớn hơn):** `type_parsing` full-idempotent (hiện documented pre-step, thực tế đã idempotent cho full-run nhờ guard 2.0/4.5) · Docker (không build-test được trong môi trường này → không ship artifact chưa verify).

---

## Giai đoạn 1 — Data Collection / Ingestion

Files: `notebooks/00_import_dataset.ipynb`, `sql/00_ingest_check.sql`, `reports/audit_report.txt`, `src/db.py`,
`.env.example`, `.gitignore`, `requirements.txt`.

### ✅ Làm tốt

- **Nạp CSV theo thứ tự cha→con** (`00_import_dataset.ipynb`): DELETE ngược từ bảng con lên cha rồi APPEND xuôi —
  tôn trọng FK, cho phép reload lặp lại. Đây là chuẩn industry cho idempotent reload.
- **Chọn `pandas.to_sql` thay vì `BULK INSERT` có lý do** (README:145-150): BULK INSERT cần service account SQL Server
  đọc được file trên đĩa (dễ vỡ khi đổi máy/quyền); `to_sql` chỉ cần Python+ODBC. Đây là trade-off portability được
  suy nghĩ, không phải làm bừa — interviewer thích câu trả lời này.
- **`00_ingest_check.sql` là audit thật, không trang trí:** row count + %NULL + duplicate key, và **hiểu rõ giá trị
  của từng check** — comment (dòng 9-14) nói thẳng rằng bảng đã có PK thì "0 duplicate" là hệ quả cấu trúc, không
  phải bằng chứng data sạch; check thật sự có giá trị nằm ở 3 bảng không có constraint (reviews/payments/translation).
  Mức độ tự nhận thức này hiếm ở fresher.
- **Bảo mật kết nối ổn:** `src/db.py` dùng Windows Auth qua `.env`, `.env` đã gitignore (`.gitignore:17`),
  `.env.example` không chứa secret. Một nguồn connection duy nhất (`get_engine()` có `lru_cache`).
- `audit_report.txt` ghi nhận trung thực quirk 789 `review_id` trùng của Olist gốc thay vì giấu.

### ⚠️ Vấn đề

**[Major] Không có DDL tạo bảng gốc → ingestion không tự tái lập.**
`00_import_dataset` dùng `to_sql(..., if_exists='append')` (cell `b9b2f39c`) — **append đòi bảng phải tồn tại sẵn**.
Trong repo không có script `CREATE TABLE` nào tạo schema (VARCHAR) ban đầu.
- *Cơ chế + hậu quả:* clone repo về DB rỗng → chạy notebook 00 → lỗi "Invalid object name" vì bảng chưa có. Bảng gốc
  gần như chắc chắn được tạo tay bằng SSMS Import Wizard `[chưa verify: không có DDL trong repo để khẳng định]`. Người
  khác không lặp lại được bước 1.
- *Fix:* thêm `sql/00_create_tables.sql` (CREATE TABLE tất cả VARCHAR) chạy trước notebook 00; hoặc đổi cell import
  sang `if_exists='replace'` cho lần đầu rồi mới add key.

**[Major] `requirements.txt` không pin version nào.**
Toàn bộ dependency để trần (`requirements.txt:1-28`): `scikit-learn`, `xgboost`, `optuna`... không có `==`.
- *Cơ chế + hậu quả:* sklearn/xgboost đổi API và default giữa các version; clone lại sau 6 tháng có thể (a) không cài
  được, (b) chạy ra số khác, (c) không load được `.pkl` cũ (pickle nhạy version). Trực tiếp phá reproducibility mà cả
  dự án đang cố bán.
- *Fix:* pin version (`pip freeze` lọc lại) hoặc thêm lockfile. Bổ sung `seaborn` (được import ở `01_EDA` nhưng thiếu
  trong requirements).

**[Minor] `type_parsing/` mutate bảng raw in-place và không nằm trong flow tái lập.**
`date_parsing.sql` / `numeric_parsing.sql` thêm cột `_parsed`, `sp_rename` swap, rồi DROP `_old` (mutate trực tiếp bảng
import). Không được gọi trong `src/clean.py`, không nêu rõ thứ tự chạy trong README.
- *Hậu quả:* Phase 3 (rename) **không idempotent** — chạy lần 2 lỗi vì cột đã đổi tên. Và về nguyên tắc, nó **sửa
  bảng dữ liệu** (dù CSV gốc vẫn nguyên) — hơi lệch với tuyên bố "raw bất khả xâm phạm" (`olist_pipeline_report.md:66`).
- *Fix:* gộp type_parsing vào một orchestrator có kiểm tra "đã convert chưa"; hoặc convert ngay lúc `to_sql` bằng
  dtype mapping.

✅ **Giai đoạn 1 (Ingestion) — done.**

---

## Giai đoạn 2 — Data Cleaning & Preparation (SQL)

Files: `sql/01_setup_and_keys.sql`, `sql/02`→`06`, `sql/07_views/`, `sql/type_parsing/`, `src/clean.py`.

### ✅ Làm tốt

- **`Cleaned_Orders` (02:8-27) lọc đúng:** chỉ `delivered` + `order_delivered_customer_date IS NOT NULL` + `delivered >=
  purchase` (loại ngày giao âm = lỗi dữ liệu). Không impute ngày giao cho đơn chưa giao (đúng nguyên tắc: không bịa nhãn
  thời gian).
- **Dedup review đúng pattern (06):** `ROW_NUMBER() OVER (PARTITION BY order_id ORDER BY review_creation_date DESC)` giữ
  review mới nhất/đơn — xử lý case 1 order có nhiều review resubmission.
- **RFM dùng `customer_unique_id` chứ không phải `customer_id` (07/rfm_aggregation:8).** Đây là **bẫy kinh điển** của
  Olist (mỗi order có customer_id riêng; chỉ `customer_unique_id` mới nối được khách mua lặp). Tác giả tránh được →
  frequency/monetary tính đúng theo người thật.
- Bộ lọc validity hợp lý: `payment_value>0 AND type!='not_defined'` (04), `price>0 AND freight>=0` (05).
- PK/FK (01) áp ràng buộc toàn vẹn tham chiếu.

### ⚠️ Vấn đề

**[Critical] View `02–05` + vài view `07_views/` dùng `ALTER VIEW` thay vì `CREATE OR ALTER VIEW` → pipeline tái lập gãy.**
Bằng chứng: `02:8` `ALTER VIEW Cleaned_Orders`, `03:2` `ALTER VIEW Cleaned_Customers`, `04:7` `ALTER VIEW
Cleaned_Orders_Payments`, `05:2` `ALTER VIEW Cleaned_Orders_Items`, `07_views/revenue_analysis.sql:1`,
`07_views/delivery_tracking.sql:1`, `07_views/rfm_aggregation.sql:1` — đều `ALTER VIEW`. (Chỉ `06`, `08`,
`rfm_segments`, `payment_methods` mới dùng đúng `CREATE OR ALTER`.)
- *Cơ chế + hậu quả:* trên **DB mới**, `ALTER VIEW` một view chưa tồn tại → lỗi ngay. `src/clean.py` chạy `01`→`06`
  tuần tự (`clean.py:17-24`) nên **`python -m src.clean` fail tại `02`**. Đúng cái tính năng bán hàng "tái lập 1 lệnh"
  (README:49) là chỗ vỡ đầu tiên. Sở dĩ máy tác giả chạy được vì view đã tồn tại từ lần CREATE tay trước đó.
- *Fix:* đổi tất cả `ALTER VIEW` → `CREATE OR ALTER VIEW`. Sửa 7 dòng, hết lỗi.

**[Major] `src/clean.py` chỉ chạy `01–06`, nhưng tài liệu nói chạy `00→08`.**
`clean.py:17-24` (`CLEANING_SCRIPTS`) **không** gồm `type_parsing/`, `07_views/`, `08_model_features.sql`. Trong khi
`olist_pipeline_report.md:161-162` khẳng định `python -m src.clean` "chạy hết 00→08 bằng 1 lệnh" và `:285` "chạy SQL
00→08 (clean + views + features)".
- *Cơ chế + hậu quả:* làm theo tài liệu → **không sinh ra `Model_Features` lẫn analysis views** → notebook 04/05
  không có view để đọc. Mismatch code-vs-doc kiểu này interviewer soi ra là mất điểm "cẩn thận".
- *Fix:* hoặc mở rộng `CLEANING_SCRIPTS` cho đủ (kèm `type_parsing` + `07_views/*` + `08`), hoặc sửa tài liệu cho khớp
  đúng phạm vi `01–06`.

**[Major] Thứ tự phụ thuộc của `type_parsing` không được quản lý.**
`Cleaned_Orders` (02) làm `DATEDIFF` trên cột ngày; `07/revenue` làm `SUM(price)`. Các thao tác này giả định cột đã
là DATETIME2/DECIMAL (do `type_parsing` convert), nhưng `type_parsing` không nằm trong `clean.py` và không có thứ tự
bắt buộc so với `01–08`.
- *Hậu quả:* nếu chạy sai thứ tự, view tính trên VARCHAR → implicit convert (có thể "chạy được" nhưng dễ sai âm thầm,
  hoặc fail tùy dữ liệu). Không có cơ chế đảm bảo convert xong mới build view.
- *Fix:* đưa `type_parsing` vào orchestrator với guard "đã convert chưa", đặt trước `02`.

**[Minor] Dedup geolocation giữ dòng ngẫu nhiên (01:8-16).**
`ROW_NUMBER() OVER (PARTITION BY zip ORDER BY (SELECT NULL))` → **giữ 1 dòng bất kỳ/zip** (1M+ → 19,177,
`audit_report.txt:23`), mất lat/lng chính xác và **không tái lập** (mỗi lần chạy có thể giữ dòng khác). Thêm nữa,
`01:20-31` INSERT zip từ customers/sellers với **lat/lng NULL** để thỏa FK → làm bẩn bảng geolocation.
- *Hậu quả:* chỉ ảnh hưởng heatmap/map (geolocation không phải feature model), impact thấp — nhưng là điểm sloppy.
- *Fix:* `AVG(lat)/AVG(lng)` theo zip thay vì giữ dòng ngẫu nhiên; hoặc `ORDER BY` một cột xác định để tái lập.

**[Minor] `clean.py` không idempotent.** `01` `ADD CONSTRAINT PK...` fail ở lần chạy thứ 2 (PK đã tồn tại) → "1 lệnh"
chỉ chạy sạch được đúng 1 lần. Fix: bọc `IF NOT EXISTS` quanh việc tạo PK/FK.

✅ **Giai đoạn 2 (Cleaning) — done.**

---

## Giai đoạn 3 — Feature Engineering + Data Leakage

Files: `sql/08_model_features.sql`, `src/features.py`.

### ✅ Làm tốt

- **Kỷ luật leakage là điểm mạnh nhất dự án.** `review_comment_message`/`title` bị loại tường minh, giải thích ở
  `features.py:7-9`, spec, và report — vì text viết **cùng lúc** chấm sao (paraphrase nhãn), không tồn tại tại thời
  điểm dự đoán. Mọi feature còn lại đều known-at-prediction-time.
- **Ranh giới SQL vs Python nhất quán:** SQL gom aggregate per-order leak-free (`08_model_features.sql`), Python chỉ
  thêm feature tỷ lệ/boolean (`features.py:32-41`). Đúng bảng phân chia trách nhiệm.
- **Chống chia 0 nhờ filter thượng nguồn:** `freight_ratio`, `price_per_item`, `payment_to_price_ratio` chia cho
  `price`/`item_count`, mà `price>0` (guaranteed bởi `Cleaned_Orders_Items` filter) và `item_count=COUNT(*)>=1` →
  không có `/0`. Đây là loại lỗi hay gặp mà tác giả đã chặn.
- **1 dòng/đơn, không fan-out** (đã verify: 95,746 rows = 95,746 distinct order_id, notebook 04 cell `f10041c5`). Các
  aggregate (SUM/COUNT/AVG) làm trong SQL với `GROUP BY order_id` đúng cách (`ItemAgg`, `PaymentAgg`).
- **Tỉa feature theo permutation importance có hiểu biết:** loại các cột |r|≈1 trùng lặp (`features.py:16-22`).
  Đáng khen: nhận ra `estimate_buffer_days ≡ −delivery_delay_days` về mặt toán học (estimated−delivered) và giữ
  `item_count` dù |r| chỉ 0.12 vì perm-imp #2 — hiểu đúng "correlation ≠ importance".

### ⚠️ Vấn đề

**[Major — vấn đề framing/selection, không phải bug] Model chỉ áp dụng cho đơn ĐÃ GIAO + ĐÃ CÓ REVIEW.**
`Model_Features` INNER JOIN `Cleaned_Orders` (delivered-only) và `Cleaned_Order_Reviews` (`08_model_features.sql:73-82`).
- *Cơ chế + hậu quả:* (a) feature #1 là `delivery_days`/`delivery_delay_days` — **chỉ biết SAU khi giao**. Nên "dự báo
  TRƯỚC khi khách review" thực chất là **cửa sổ hẹp giữa lúc giao xong và lúc review**, không phải cảnh báo sớm từ lúc
  đặt hàng. (b) Đơn bị **hủy/không giao** — nhóm nhiều khả năng bất mãn nhất — bị loại khỏi cả train lẫn phạm vi dự đoán.
  (c) Chỉ train trên đơn có review (~99% đơn có review nên selection bias nhỏ, nhưng phải nói ra).
- *Interviewer sẽ đào:* "delivery_days chỉ có sau giao, vậy cảnh báo sớm của bạn sớm được bao lâu, và mô hình làm gì với
  đơn chưa từng giao tới?" → cần chuẩn bị câu trả lời rõ (cửa sổ = từ lúc giao đến lúc review; đơn chưa giao cần model
  khác dùng feature lúc đặt hàng).
- *Fix (định hướng):* nêu rõ giới hạn phạm vi trong report; nếu muốn cảnh báo sớm thật, huấn luyện thêm biến thể chỉ
  dùng feature known-at-order-time (`estimated_delivery_days`, `handover_days`, giá, seller...) và bỏ `delivery_days`.

**[Minor] Nguy cơ skew định nghĩa `same_state`.** `customer_state` được `UPPER(TRIM())` trong `Cleaned_Customers`
(`03:7-8`) nhưng `seller_state` lấy raw từ `olist_sellers_dataset` (`08_model_features.sql:78`, không chuẩn hóa).
`same_state=(customer_state==seller_state)` (`features.py:36`). Thực tế mã bang Olist đều 2 ký tự hoa nên rủi ro thấp,
nhưng về nguyên tắc cần chuẩn hóa 2 vế cùng cách.

**[Minor] `order_month` (MONTH 1-12) OneHot hóa** (`features.py:29`) → mất tính chu kỳ (tháng 12 và tháng 1 kề nhau bị
coi là xa). Với tree model thì OK; nếu chuyển LogReg nên cân nhắc sin/cos encoding.

**Kết luận leakage giai đoạn này: KHÔNG phát hiện leakage nhãn trong feature set.** (Chi tiết ở mục *Data Leakage Audit*.)

✅ **Giai đoạn 3 (Feature Engineering) — done.**

---

## Giai đoạn 4 — EDA

Files: `notebooks/01_EDA.ipynb`, `02_customer_map.ipynb`, `03_payments.ipynb`, `dashboard/`.

### ✅ Làm tốt

- **EDA dẫn tới quyết định modeling, không trang trí.** `01_EDA` cell `9734179e` **import thẳng `NUMERIC_COLS`/
  `CATEGORICAL_COLS` + `engineer_features` từ `src/features.py`** rồi tính correlation trên đúng feature set model dùng
  → heatmap tự cập nhật khi feature đổi. Đây là mức độ liên kết EDA↔model hiếm thấy ở fresher.
- **Dạy đúng bài học cốt lõi** (cell `877bd656`): `delivery_days` |r|=−0.33 mạnh nhất, nhưng nhấn mạnh "tương quan mạnh
  ≠ quan trọng với model" — `item_count` |r|=0.12 nhưng perm-imp #2. Chính xác về mặt ML.
- **Nguồn EDA khớp nguồn feature model** (cùng đọc view `Model_Features`) → tránh được bẫy "EDA một nguồn, model một
  nguồn". Correlation `delivery_days↔review_score=−0.34` trở thành giả thuyết cốt lõi cho Model A, được box plot
  (1★~20 ngày vs 5★~11 ngày, cell `d755cd04`) củng cố.
- Nhận diện đa cộng tuyến còn lại (`price↔price_per_item` 0.93) và kết luận đúng: tree chịu được, LogReg thì phải xử lý.

### ⚠️ Vấn đề

**[Minor] Ngôn ngữ hơi nghiêng nhân quả.** "Giao càng lâu điểm review càng thấp" (cell `b8f917fa`) và "đòn bẩy can
thiệp được" (nb 07). Phần lớn có rào ("giả thuyết", và nb 07/report có ghi "SHAP không khẳng định nhân quả") nên chấp
nhận được, nhưng nên đồng nhất disclaimer ở mọi chỗ suy diễn hành động từ tương quan.

**[Minor] Bất nhất narrative vs feature set cuối.** `03_payments` (cell `9dbc4db9`) nói `has_voucher`/payment features
"đã được đưa vào `Model_Features` làm feature" — nhưng `has_voucher` đã bị **tỉa khỏi model** (`features.py:16-22`).
Số nhỏ nhưng interviewer soi kỹ sẽ bắt.

**[Minor] Phụ thuộc mạng lúc chạy EDA.** `02_customer_map` (cell `a20bb587`) và `dashboard/pages/2_customer_map.py:31-49`
`requests.get` GeoJSON từ GitHub raw lúc runtime. Có fallback lưu local, nhưng lần đầu cần internet → repro phụ thuộc
host ngoài.

**[Minor] AOV tính 2 cách hơi khác:** `01_EDA` dùng **raw** items (AOV R$160.58, cell `5c4ea804`), dashboard
`3_payments.py:89-96` dùng `Cleaned_Orders_Items`. Chênh không đáng kể nhưng nên thống nhất mẫu số.

✅ **Giai đoạn 4 (EDA) — done.**

---

## Giai đoạn 5 — Modeling

Files: `notebooks/04`, `05`, `06`, `08`, `src/train_model.py`, `features.py`, `evaluate.py`, `diagnostics.py`, `segment.py`.

### ✅ Làm tốt (đây là phần mạnh)

- **Split TRƯỚC tuning, stratified, seed cố định** (`04` cell `c48d11de`): `train_test_split(..., stratify=y,
  random_state=42)`, test 20% chỉ chạm 1 lần ở cuối. **Không có leakage kiểu fit-scaler-trước-split** vì preprocessing
  nằm trong `Pipeline`/trong fold CV: với RF/LogReg qua `cross_val_score(pipe,...)`; với XGB CV thủ công thì
  `pre.fit_transform(X_tr)` rồi `pre.transform(X_val)` (`train_model.py:58-66`) — đúng chuẩn.
- **Chọn metric đúng và giải thích được:** F1-macro cho 5-class (nói rõ vì sao accuracy là bẫy trên imbalance), PR-AUC
  (`average_precision`) cho nhị phân lệch (`train_model.py:126`, `04` cell `aace4e3b`). Đây chính xác là điều interviewer
  muốn nghe.
- **Xử lý imbalance 3 lớp đúng ngữ cảnh:** `class_weight='balanced'` (RF/LogReg), `scale_pos_weight=n_neg/n_pos` (XGB nhị
  phân, `train_model.py:122`), `sample_weight` nghịch đảo tần suất (XGB 5-class, `features.py:70-75`). Và nhận ra XGB
  **lần fit cuối cũng phải truyền sample_weight** nếu không model sụp về đoán toàn 5★ (`train_model.py:100-112`) — chi
  tiết chỉ người từng debug thật mới biết.
- **Tuning bài bản:** Optuna TPE seed=42, 30 trials × 3 thuật toán, 5-fold StratifiedKFold; model chọn theo **CV cao
  nhất**, không theo test.
- **Threshold tuning không đụng test:** `tune_threshold` dùng `cross_val_predict` trên **train** (`evaluate.py:23-34`),
  và có cả **cost-based threshold** (`threshold_min_cost`, FN:FP) gắn chi phí kinh doanh (nb 07). Đây là mức độ chín
  hơn hẳn "để default 0.5".
- **Chẩn đoán overfit/underfit trung thực** (nb 06): gap train≈test (5-class rel_gap −0.3% → **UNDERFIT/bias-limited**,
  không phải overfit; nhị phân GOOD, train 0.758 ≈ test 0.763 ROC-AUC) + learning curve. Kết luận đúng: 5-class chạm
  **trần bias** của bài toán, không cứu được bằng tune thêm.
- **Trung thực tổng thể:** 5-class **không đạt** acceptance (F1-macro 0.304 < 0.35) và **nói thẳng**, rồi reframe sang
  nhị phân đúng business goal và đạt mốc (ROC-AUC 0.724, F1 0.475). Không giấu.
- **Model B (KMeans)** đặt scaler trong Pipeline (`segment.py:18-31`) → predict đơn mới không cần scale tay; chọn K bằng
  Elbow + silhouette + Davies-Bouldin (nb 05/08); bản log1p có lý do đúng (monetary lệch phải nặng làm KMeans phí 1 cụm
  cô lập outlier) và **thành thật** rằng silhouette giảm nhưng segment hữu dụng hơn.

### ⚠️ Vấn đề

**[Major] Số liệu report từ model 28 cột, code hiện tại 22 cột.**
`evaluation_report.md:53-54` tự thú "các metric test bên dưới là từ lần chạy 28 cột; chạy lại notebook 04 sẽ cho số
tương đương trên 22 cột" — nhưng vẫn để ROC-AUC 0.724/F1 0.475 làm **headline** (và README:71-73 lặp lại).
- *Hậu quả:* con số bán hàng chưa được sinh lại trên đúng model đang commit. Interviewer hỏi "đây có phải output của
  code hiện tại?" → phải trả lời "gần đúng" là mất thế. Tự thú là tốt, nhưng để số cũ ở headline là rủi ro không cần thiết.
- *Fix:* chạy lại `04` trên 22 cột, cập nhật report + README bằng số thật.
- ✅ **RESOLVED (2026-07-14):** đã chạy lại **04→06→07 cùng lượt trên 22 cột, split ỔN ĐỊNH** (sau fix `ORDER BY`);
  `evaluation_report.md` (A1/A2/cost/SHAP/overfit/temporal) + `README.md` cập nhật bằng số thật (headline A2: ROC-AUC
  **0.713** / F1 **0.457**, đạt cả 2 ngưỡng). Split ổn định còn **lộ ra**: 5-class XGBoost **overfit** (train 0.51 vs
  test 0.33) mà bản split-lệch trước che mất — đã ghi đúng vào mục overfit; nhị phân (deliverable) tổng quát tốt (gap ~6%).

**[Minor] Markdown notebook 04 lệch chính output của nó.** Markdown ghi CV F1 0.3053 / PR-AUC 0.5113 / threshold 0.515 /
PR-AUC 0.517 (cell `7b683645`, `46b2dc9d`), trong khi cell output là 0.3032 / 0.5101 / 0.523 / 0.5263. `evaluation_report`
đã đồng bộ theo output, nhưng phần chữ trong notebook trông cẩu thả. Fix: cập nhật markdown theo lần chạy cuối.
- ✅ **RESOLVED (2026-07-14):** markdown cell `7b683645`/`46b2dc9d` đã cập nhật khớp output lần chạy 22 cột mới nhất
  (XGBoost — CV F1-macro 0.3031 / CV PR-AUC 0.5150, split ổn định).

**[Minor] Không có temporal validation.** Olist có trục thời gian; random split để model "thấy" đơn ở giai đoạn tương lai
trong train so với test. Với một model cảnh báo vận hành, **time-based split** (train tháng sớm, test tháng muộn) mới là
đánh giá trung thực nhất — và gần như chắc chắn interviewer sẽ hỏi. Random-stratified chấp nhận được cho portfolio nhưng
nên (a) sẵn sàng bảo vệ, (b) lý tưởng là bổ sung 1 bảng kết quả theo temporal split.
- ✅ **RESOLVED (2026-07-14):** thêm **temporal validation** (nb06 cell + `evaluation_report.md`): time-based split (train
  2016-10→2018-05, test 2018-05→2018-08) cho ROC-AUC **0.72 → 0.67**, PR-AUC 0.52 → 0.37 → công bố rõ số random là lạc
  quan, đề xuất **retrain định kỳ** chống drift.

**[Major — phát hiện 2026-07-14] Split không tái lập giữa các notebook → nb06/07 rò rỉ train vào test.**
`load_features()` (`src/extract.py`) trước đây `SELECT *` KHÔNG `ORDER BY` → SQL Server trả dòng theo thứ tự tuỳ query plan
(đo được: 2 lần load lệch 95.6k/95.7k vị trí). Hệ quả: `train_test_split(random_state=42)` ra split KHÁC nhau giữa nb04
(fit `.pkl`) và nb06/07 (dựng lại split) → "test" của 06/07 lẫn phần lớn dữ liệu train của model → số test bị thổi phồng
(nb06 ROC-AUC 0.749 vs nb04 thật 0.715; F1-macro 0.352 vs 0.299). **Vô hiệu hoá chẩn đoán overfit** (không thể phát hiện
overfit nếu test ⊇ train). nb04 tự-chứa (load 1 lần/split 1 lần) nên KHÔNG dính; headline A1/A2 vẫn hợp lệ.
- ✅ **Fix (đã làm):** thêm `ORDER BY order_id` vào `load_features()` → split tái lập được (verify: 2 lần load khớp 100%).
- ✅ **RESOLVED (2026-07-14 đợt 2):** đã chạy lại `04→06→07` cùng lượt trên split ổn định → `.pkl` + số overfit/cost/SHAP
  khớp và **hợp lệ**. Kết quả đáng chú ý: split đúng làm **lộ 5-class XGBoost overfit** (train 0.51/test 0.33) mà bản
  split-lệch trước che mất (tưởng train≈test≈0.35); nhị phân vẫn GOOD (0.76/0.71, gap 6%).

**[Minor] Hai lần `train_test_split` khác nhau** (stratify=y vs stratify=y_bin, `04` cell `c48d11de`) tạo **2 phân hoạch
khác nhau** → 1 dòng trong test 5-class có thể nằm trong train nhị phân. **Không phải leakage** (2 model độc lập, mỗi
model train/eval trong đúng split của nó), nhưng gây rối; nb 06/07 phải tái tạo đúng split nhị phân để khớp `.pkl` — và
họ làm đúng. Nên comment rõ đây là chủ ý.

**[Minor] LogReg lệch spec:** spec ghi `solver='saga'`, `penalty∈{l1,l2}`; code dùng `lbfgs`/l2 (`train_model.py:72-73`).
Có giải thích (saga hội tụ chậm trên ~160 cột sau OneHot) → chấp nhận được, nhưng nghĩa là bỏ nhánh sparsity l1.

✅ **Giai đoạn 5 (Modeling) — done.**

---

## Giai đoạn 6 — Evaluation & Deployment

Files: `server/api.py`, `server/streamlit_demo.py`, `src/predict.py`, `models/`, `README.md`, `docs/`.

### ✅ Làm tốt

- **Train–serving skew được chặn về kiến trúc.** Toàn bộ preprocessing (impute/scale/OneHot) nằm **trong sklearn
  Pipeline** được joblib hoá; serving tái dùng **cùng `engineer_features`** và cùng object pipeline (`server/api.py:17,
  109-110`). Không có chỗ nào scale/encode lại thủ công ở serve → không skew. Đây là thứ interviewer đào #1 và tác giả
  làm đúng.
- `OneHotEncoder(handle_unknown='ignore')` (`features.py:66`) → category lạ lúc serve không làm vỡ. Threshold lưu **kèm**
  model dict và áp nhất quán (`predict.py:26-30`). Offset +1 của XGB xử lý nhất quán giữa train/predict/evaluate.
- **Round-trip assertion** (save→load→predict bằng nhau) ở mọi notebook lưu model (`04` cell `51893324`, `05`, `08`) —
  một kiểm tra reproducibility thật.
- Model artifact gitignore (build artifact, `.gitignore:8`) có lý do; API tái dùng logic `src/` không copy; tên segment
  suy từ tâm cụm không hardcode (`api.py:44-59`).
- Tách tầng sạch: dashboard đọc SQL view có cache (`dashboard/utils/db.py`), **không** coupling với model — không có
  train-serving concern lẫn vào EDA.

### ⚠️ Vấn đề

**[Major] Lệnh chạy trong tài liệu đã sai đường dẫn `serve/` → `server/`.**
Git cho thấy `serve/api.py`, `serve/streamlit_demo.py` bị **xóa**, `server/` là thư mục mới. Nhưng README:104-106,
`olist_pipeline_report.md:229-239,287`, `evaluation_report.md:313`, và cả **docstring trong `server/api.py:4`** +
`server/streamlit_demo.py:4-5,22` vẫn ghi `uvicorn serve.api:app` / `serve/streamlit_demo.py`.
- *Hậu quả:* recruiter chạy theo README → `ModuleNotFoundError: No module named 'serve'`. Đây đúng kiểu lỗi "có tự chạy
  lệnh của chính mình không" mà nhà tuyển dụng trừ điểm.
- *Fix:* thay toàn bộ `serve` → `server` trong docs + docstring (`uvicorn server.api:app`).

**[Minor] Thiếu input validation ở API → nguy cơ `inf`/NaN.** `OrderFeatures` (`api.py:76-100`) không ràng buộc
`price>0`/`item_count>0`. Nếu client gửi `price=0` hoặc `item_count=0`, `engineer_features` chia ra `inf`
(`features.py:35,39`); `SimpleImputer(median)` chỉ xử lý NaN **không xử lý inf** → có thể ra prediction NaN. Không có
`try/except` quanh predict.
- *Fix:* thêm `Field(gt=0)` cho các field mẫu số; bọc predict trong error handling trả 422/500 gọn.

**[Minor] Không có Docker dù dự án tự dán nhãn "MLOps".** `olist_pipeline_report.md` + README nhấn "đóng gói model
(FastAPI)" nhưng không có `Dockerfile`/container, cộng với requirements không pin → "đóng gói" chưa trọn. Với mức chuyên
nghiệp mà chính dự án đặt ra, containerize là bước kỳ vọng tiếp theo.

**[Minor] Không có unit test cho `src/`.** Chính `evaluation_report.md:306` liệt kê "thêm unit test" là việc chưa làm.
Với module hóa đã tốt sẵn, thiếu test là thứ chính ngăn dự án đạt mức production-grade. Fix: pytest cho
`features.engineer_features` (kiểm tra không chia 0, đúng cột), `evaluate.threshold_*`, `predict` round-trip.

**[Minor] `@app.on_event("startup")` (`api.py:62`) đã deprecated** (nên dùng lifespan handler). Không lỗi nhưng lệ thuộc
API cũ của FastAPI.

**[Minor] Doc drift tồn đọng:** `olist_pipeline_report.md:196,105` ghi `features.py` "28 đặc trưng" (nay 22);
`audit_report.txt:78-80` nói reviews đọc dạng RAW "chưa có Cleaned view" (nay `Cleaned_Order_Reviews` đã tồn tại — 06);
nb 05 markdown + nb 04/06 comment trỏ `src/cluster.py`/`src/train.py` (thực tế là `src/segment.py`/`src/train_model.py`).
Từng cái nhỏ nhưng gộp lại tạo cảm giác tài liệu không theo kịp code.

✅ **Giai đoạn 6 (Evaluation & Deployment) — done.**

---

## Bảng tổng hợp severity

| Giai đoạn | Critical | Major | Minor | Ưu tiên fix (cao → thấp) |
|---|---|---|---|---|
| 1. Ingestion | 0 | 2 | 1 | DDL tạo bảng; pin version requirements |
| 2. Cleaning (SQL) | 1 | 2 | 2 | **`ALTER VIEW`→`CREATE OR ALTER`**; đồng bộ phạm vi `clean.py` vs docs |
| 3. Feature Engineering | 0 | 1 | 2 | Nêu rõ giới hạn "delivered-only + reviewed-only" trong report |
| 4. EDA | 0 | 0 | 4 | Đồng bộ narrative feature (`has_voucher`); giảm phụ thuộc GeoJSON online |
| 5. Modeling | 0 | 1 | 4 | **Chạy lại số trên 22 cột**; cập nhật markdown nb 04; cân nhắc temporal split |
| 6. Eval & Deployment | 0 | 1 | 5 | **Sửa `serve`→`server` toàn bộ docs/docstring**; thêm test + validation |
| **Tổng** | **1** | **7** | **18** | |

**Thứ tự fix đề xuất (rẻ, tác động lớn trước):**
1. `serve`→`server` trong mọi doc/docstring *(5 phút, chặn lỗi chạy đầu tiên của recruiter)*.
2. `ALTER VIEW`→`CREATE OR ALTER VIEW` ở 7 file *(5 phút, khôi phục pipeline tái lập)*.
3. Đồng bộ phạm vi `src/clean.py` với tài liệu (hoặc mở rộng, hoặc sửa doc).
4. Pin version `requirements.txt` + thêm DDL tạo bảng.
5. Chạy lại notebook 04 trên 22 cột, cập nhật số headline ở report + README.
6. Dọn doc drift (28→22 cột, `cluster.py`/`train.py`, audit note cũ).

---

## Data Leakage Audit (mục riêng)

**Kết luận tổng: KHÔNG phát hiện data leakage nhãn trong Model A.** Đây là điểm mạnh nhất và đã được bảo vệ ở nhiều tầng.
Bằng chứng theo từng nguồn rủi ro:

| Nguồn rủi ro leak thường gặp | Trạng thái | Bằng chứng |
|---|---|---|
| Feature sinh cùng lúc/sau nhãn (review text) | **Không leak** — đã loại | `features.py:7-9`, `08_model_features.sql:2-3`, spec §"Data Leakage" |
| Feature từ timestamp sau khi giao | **Không leak** — review xảy ra *sau* giao; mọi feature giao hàng biết tại/trước lúc giao | `08_model_features.sql:49-54` (delivery/approval/handover đều ≤ mốc giao) |
| Fit scaler/encoder trước khi split | **Không leak** — preprocessing nằm trong Pipeline/fold CV | `train_model.py:47,58-66`; `features.py:56-67` |
| Tune threshold trên test | **Không leak** — tune trên OOF của **train** | `evaluate.py:23-34` (`cross_val_predict`), `04` cell `9ec74211` |
| Chọn model bằng test | **Không leak** — chọn theo CV, test chạm 1 lần | `train_model.py:100-112,174-177`; `04` |
| Chia 0 tạo giá trị bất thường | **Không xảy ra** — `price>0`, `item_count>=1` bảo đảm | `05:12`, `08_model_features.sql:16`, `features.py:35,39` |

**Chi tiết từng feature (known-at-prediction-time?):** `delivery_days`, `delivery_delay_days`, `approval_hours`,
`handover_days`, `estimated_delivery_days` → mốc thời gian đơn/giao, biết tại thời điểm giao xong (review đến sau); `price`,
`freight_value`, `freight_ratio`, `price_per_item`, `payment_installments`, `payment_type`, `total_payment_value` →
biết tại lúc đặt/thanh toán; `item_count`, `seller_count`, `avg_*` (photos/description/weight/volume), `product_category`
→ thuộc tính đơn/sản phẩm biết từ lúc đặt; `customer_state`, `seller_state`, `same_state`, `order_month` → tĩnh/biết trước.
Nhãn `review_score` từ `Cleaned_Order_Reviews`, **không** feature nào phái sinh từ `review_creation_date`/
`review_answer_timestamp`/text. ✅

**Các caveat KHÔNG phải leakage nhưng phải công bố (interviewer sẽ hỏi):**

1. **Thời điểm dự đoán là SAU khi giao**, không phải từ lúc đặt hàng — vì feature mạnh nhất (`delivery_days`) chỉ có sau
   giao. "Cảnh báo sớm" = cửa sổ hẹp giữa giao xong và review. (Xem Giai đoạn 3.)
2. **Selection bias phạm vi:** train + phạm vi áp dụng chỉ gồm đơn **delivered** và **có review**. Đơn hủy/không giao
   (nhóm rủi ro bất mãn cao nhất) nằm ngoài mô hình.
3. **789 `review_id` trùng** (`audit_report.txt:75-80`): 1 review áp cho nhiều order → vài dòng train/test chia sẻ cùng
   nhãn review. Dedup hiện theo `order_id` (giữ đúng 1 review/đơn) nên nhãn per-order vẫn hợp lệ; đây là near-duplicate
   nhẹ, **không** phải leak. Nên ghi nhận.

---

*Hết báo cáo. Toàn bộ nhận xét dựa trên code đã đọc trong repo tại thời điểm review; các mục `[chưa verify]` là chỗ
repo không cung cấp đủ bằng chứng để khẳng định.*
