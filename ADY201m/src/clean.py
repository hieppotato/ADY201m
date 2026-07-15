"""Lớp làm sạch dữ liệu — chạy các script SQL trong `sql/` theo đúng thứ tự.

Việc làm sạch (tạo PK/FK, lọc dòng hỏng, khử trùng lặp review, các Cleaned_* view,
analysis views + Model_Features) được thực hiện bằng **SQL** (set-based, gần dữ liệu
— phù hợp với ~600K dòng), từ `01_setup_and_keys.sql` → `08_model_features.sql`.

Module này là điểm vào Python để **tái lập** toàn bộ lớp SQL bằng 1 lệnh
(`python -m src.clean`) — mọi script đều idempotent (view dùng `CREATE OR ALTER`,
PK/FK bọc `IF NOT EXISTS`) nên chạy lại nhiều lần không lỗi.

TIỀN ĐỀ (chạy 1 lần trước, KHÔNG nằm trong module này vì thao tác 1 lần / mutate raw):
  1. `notebooks/00_import_dataset.ipynb` — nạp CSV vào bảng raw.
  2. `sql/type_parsing/*.sql` — ép kiểu cột ngày/số (DATETIME2/DECIMAL). Các view
     `02`/`07`/`08` làm DATEDIFF/SUM giả định cột đã đúng kiểu -> phải chạy type_parsing
     TRƯỚC `src.clean`.
"""
import re
from pathlib import Path

from src.db import get_engine

# Thứ tự bắt buộc: keys/constraint -> Cleaned_* view -> analysis view -> Model_Features.
# (rfm_aggregation trước rfm_segments vì segments đọc từ aggregation.)
CLEANING_SCRIPTS = [
    "01_setup_and_keys.sql",
    "02_data_cleaning_orders.sql",
    "03_data_cleaning_customers.sql",
    "04_data_cleaning_payments.sql",
    "05_data_cleaning_items.sql",
    "06_data_cleaning_reviews.sql",
    "07_views/revenue_analysis.sql",
    "07_views/delivery_tracking.sql",
    "07_views/payment_methods.sql",
    "07_views/rfm_aggregation.sql",
    "07_views/rfm_segments.sql",
    "08_model_features.sql",
]


def _split_batches(sql: str):
    """Tách script theo dấu `GO` (batch separator của SQL Server — pyodbc không hiểu
    GO nên phải tự tách). Bỏ batch rỗng."""
    parts = re.split(r"(?im)^\s*GO\s*$", sql)
    return [p.strip() for p in parts if p.strip()]


def run_cleaning(sql_dir="sql", scripts=CLEANING_SCRIPTS, dry_run=False):
    """Chạy lần lượt các script làm sạch. `dry_run=True` chỉ in số batch mỗi file
    (kiểm tra không đụng DB). Trả về list (file, số_batch_đã_chạy)."""
    sql_dir = Path(sql_dir)
    engine = None if dry_run else get_engine()
    summary = []
    for name in scripts:
        batches = _split_batches((sql_dir / name).read_text(encoding="utf-8"))
        if dry_run:
            print(f"[dry-run] {name}: {len(batches)} batch")
        else:
            with engine.begin() as conn:
                for b in batches:
                    conn.exec_driver_sql(b)
            print(f"[ok] {name}: {len(batches)} batch")
        summary.append((name, len(batches)))
    return summary


if __name__ == "__main__":
    import sys
    run_cleaning(dry_run="--dry-run" in sys.argv)
