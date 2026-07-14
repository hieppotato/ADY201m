"""Lớp làm sạch dữ liệu — chạy các script SQL trong `sql/` theo đúng thứ tự.

Việc làm sạch (ép kiểu, lọc dòng hỏng, khử trùng lặp review, tạo PK/FK + các
Cleaned_* view) được thực hiện bằng **SQL** (set-based, gần dữ liệu — phù hợp với
~600K dòng) ở `sql/01_setup_and_keys.sql` → `sql/06_data_cleaning_reviews.sql`.

Module này là điểm vào Python để **tái lập** toàn bộ lớp làm sạch bằng 1 lệnh
(`python -m src.clean`), thay vì mở từng file SQL chạy tay — đúng tinh thần
reproducible pipeline cho portfolio/hội đồng.
"""
import re
from pathlib import Path

from src.db import get_engine

# Thứ tự bắt buộc: keys/constraint trước, rồi làm sạch từng bảng.
CLEANING_SCRIPTS = [
    "01_setup_and_keys.sql",
    "02_data_cleaning_orders.sql",
    "03_data_cleaning_customers.sql",
    "04_data_cleaning_payments.sql",
    "05_data_cleaning_items.sql",
    "06_data_cleaning_reviews.sql",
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
