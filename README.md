# Olist E-Commerce Analytics & ML (ADY201m)

Dự án Data Science end-to-end trên bộ dữ liệu **Olist Brazilian E-Commerce**: từ thu
thập & làm sạch dữ liệu (SQL Server) → EDA & trực quan hoá → feature engineering →
modeling (dự đoán review tiêu cực + phân cụm khách hàng) → **đóng gói model thành API
(FastAPI) + demo dự đoán trực tiếp (Streamlit)**.

---

## 1. Business problem

Olist là sàn TMĐT kết nối người bán nhỏ với khách hàng. **Review xấu (1-3★) làm giảm
uy tín seller và sàn**, mà phần lớn nguyên nhân đến từ trải nghiệm giao hàng — thứ có
thể biết *trước khi* khách kịp chấm sao. Hai câu hỏi kinh doanh:

1. **Dự báo sự KHÔNG hài lòng TRƯỚC khi nó xảy ra** — ngay sau khi giao hàng (hoặc dựa
   trên thời gian giao dự kiến), đơn nào có nguy cơ bị review tiêu cực? → để CSKH can
   thiệp sớm.
2. **Phân khúc khách hàng** theo hành vi (RFM) để cá nhân hoá giữ chân/chăm sóc.

## 2. Data

9 bảng gốc từ Kaggle (~**100K đơn hàng**, ~600K dòng tổng cộng):

| Bảng | Dòng | Vai trò |
|---|---|---|
| orders | 99,441 | đơn hàng + mốc thời gian giao |
| order_items | 112,650 | sản phẩm trong đơn (giá, freight) |
| order_payments | ~104K | thanh toán (loại, trả góp) |
| order_reviews | 99,224 | **review_score (nhãn)** |
| customers | 99,441 | khách + bang |
| products, sellers, geolocation, category_translation | — | bổ trợ |

Sau làm sạch + join: **`Model_Features`** = 95,746 đơn (1 dòng/đơn) cho Model A;
**`RFM_Aggregation`** = 93,350 khách cho Model B.

> **Chống data leakage:** KHÔNG dùng `review_comment_message`/`title` làm feature — text
> được viết CÙNG LÚC chấm sao, không tồn tại tại thời điểm cần dự đoán.

## 3. Approach (pipeline)

```
CSV → SQL Server (clean + view) → src/ (extract/features/train/segment) → notebooks (orchestrate)
                                                                        → models/*.pkl
                                                                        → FastAPI + Streamlit
```

- **Thu thập & làm sạch (SQL):** `sql/00_ingest_check` audit → `sql/01–06` ép kiểu, lọc
  dòng hỏng, khử trùng lặp review, tạo PK/FK + `Cleaned_*` view. Tái lập 1 lệnh:
  `python -m src.clean`.
- **EDA & Visualization:** `notebooks/01–03` + dashboard Streamlit (`dashboard/`).
- **Feature Engineering:** `sql/08_model_features.sql` tạo feature pool leak-free; `src/features.py`
  lọc còn **16 feature ý nghĩa nhất** (delivery/logistics, order complexity,
  seller/product context) + preprocessor.
- **Model A — Review Score** (`src/train_model.py`, notebook 04): 3 thuật toán
  (RandomForest / XGBoost / LogisticRegression) × Optuna tuning, 2 biến thể: 5-class
  review_score và **nhị phân "không hài lòng" (deliverable chính)**.
- **Model B — Customer Segmentation** (`src/segment.py`, notebook 05/08): **KMeans** trên
  RFM, Elbow + silhouette chọn K=4, có bản cải thiện log-transform.
- **MLOps:** `serve/api.py` (FastAPI) + `serve/streamlit_demo.py` (demo predict).

**Code structure chuyên nghiệp:** mọi logic ML nằm ở `src/` (mỗi file 1 trách nhiệm);
notebook **chỉ gọi hàm + hiển thị**, không viết logic trực tiếp.

## 4. Key results

**Model A — nhị phân "không hài lòng" (deliverable chính):**

> Model A đã được lọc còn 16 feature ý nghĩa nhất trong `src/features.py`.
> Cần chạy lại notebook 04 để cập nhật metric cuối và sinh lại artifact `.pkl`.

| Metric | Trạng thái sau feature selection | Ngưỡng đặt ra |
|---|---|---|
| ROC-AUC | Pending rerun | ≥ 0.70 |
| F1 (lớp không hài lòng) | Pending rerun | ≥ 0.45 |
| PR-AUC | Pending rerun | baseline ≈ 0.21 |

- *5-class* review_score: cần chạy lại với 16 feature; nếu vẫn không đạt F1-macro 0.35 thì giữ
  model nhị phân `negative_review = review_score <= 3` làm deliverable chính.
- *Diễn giải (SHAP):* rủi ro bị chi phối bởi **nhóm feature giao hàng** (`delivery_delay_days`,
  `delivery_days`, `delivered_late`, `estimate_buffer_days`) → đòn bẩy can thiệp được.
- *Artifact:* `save_model()` lưu kèm `feature_cols` và `feature_count = 16`; artifact cũ train
  bằng schema khác cần được sinh lại.

**Model B — phân cụm KMeans (K=4):**

- Silhouette ≈ **0.49** (K=4, không gian raw — tốt nhất trong K≥3), Davies-Bouldin 0.68;
  xác nhận K=4 từ Elbow.
- Bản log-transform cho 4 segment cân bằng & hành động được: *Khách mới · Giá trị thấp
  đang nguội · Giá trị cao đang nguội · Trung thành/repeat*.

## 5. Business impact

- **Can thiệp sớm:** mô hình nhị phân dùng feature *known-at-prediction-time* (đặc biệt
  `delivery_delay_days` dự kiến). Có thể chấm điểm rủi ro **trước khi giao xong** → team
  CSKH chủ động liên hệ / ưu tiên giao những đơn nguy cơ cao, giảm review tiêu cực thay
  vì xử lý sau khi đã mất điểm.
- Ở ngưỡng tối ưu chi phí, model **bắt được ~71% đơn sẽ bị review xấu** để xử lý trước.
- **Phân khúc khách hàng** → cá nhân hoá: win-back nhóm "giá trị cao đang nguội" (mất tốn
  nhất), loyalty cho nhóm trung thành, onboarding nhóm mới.

## 6. MLOps — chạy demo dự đoán trực tiếp

```bash
# 1. Sinh model (chạy notebook 04 + 08 → models/*.pkl)
# 2. Bật API
uvicorn serve.api:app --reload          # http://127.0.0.1:8000/docs
# 3. Bật demo Streamlit (terminal khác)
streamlit run serve/streamlit_demo.py
```

API endpoints: `GET /health` · `POST /predict/dissatisfaction` (đơn → P(review xấu) +
mức rủi ro) · `POST /predict/review-score` · `POST /predict/segment` (RFM → segment).

---

## Cấu trúc thư mục

```
sql/                01–06 cleaning · 07_views/ · 08_model_features.sql
src/                clean · db · extract · features · train_model · evaluate ·
                    segment · predict · diagnostics · interpret   (logic dùng chung)
notebooks/          00 setup (import/connect) · 01–03 EDA · 04 Model A · 05/08 Model B ·
                    06 overfit/underfit · 07 SHAP+threshold
serve/              api.py (FastAPI) · streamlit_demo.py (demo predict)
dashboard/          Streamlit EDA app (app.py, pages/, utils/)
models/             *.pkl (build artifact — không commit, chạy notebook để sinh)
reports/            audit_report.txt · evaluation_report.md
docs/               báo cáo thiết kế pipeline + spec/plan Phase 5
```

## Setup

```bash
pip install -r requirements.txt
```

1. Tạo DB SQL Server, chạy `notebooks/00_import_dataset.ipynb` nạp 9 CSV (xem "Vì sao dùng
   pandas" bên dưới).
2. `sql/00_ingest_check.sql` audit dữ liệu (tham khảo `reports/audit_report.txt`).
3. Làm sạch + view: `python -m src.clean` (hoặc chạy tay `sql/01–06` rồi `sql/07_views/`),
   sau đó `sql/08_model_features.sql`.
4. Copy `.env.example` → `.env`, chỉnh `DB_SERVER`/`DB_NAME`/`DB_DRIVER` nếu khác máy
   (Windows Authentication, không cần user/pass).
5. Dashboard EDA: `streamlit run dashboard/app.py`. Modeling: chạy `notebooks/04`, `05`,
   `08` (và `06`, `07` để chẩn đoán/diễn giải). Demo predict: mục **MLOps** ở trên.

## Vì sao dùng pandas để ingest CSV, không dùng `BULK INSERT`

`pandas.to_sql()` (qua SQLAlchemy) chỉ cần Python + ODBC driver, chạy được trên mọi máy
clone repo về — trong khi `BULK INSERT` yêu cầu tài khoản service của SQL Server có quyền
đọc trực tiếp file CSV trên đĩa (dễ vỡ khi đổi máy/quyền). Đánh đổi chút hiệu năng nạp
(không đáng kể với ~600K dòng) lấy khả năng tái lập.
