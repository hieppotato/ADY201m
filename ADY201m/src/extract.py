"""Tầng lấy dữ liệu: đọc feature view từ SQL Server ra DataFrame.

Tách khỏi `db.py` (tầng kết nối): `db.get_engine()` lo connection string/engine,
còn module này lo việc "lấy đúng bảng/view nào ra".
"""
import pandas as pd

from src.db import get_engine

FEATURES_TABLE = "dbo.Model_Features"
RFM_VIEW = "dbo.RFM_Aggregation"


def load_features(table: str = FEATURES_TABLE) -> pd.DataFrame:
    """Đọc toàn bộ view feature (1 dòng/đơn hàng, không fan-out).

    `ORDER BY order_id` để thứ tự dòng ỔN ĐỊNH giữa các lần chạy. Nếu không, SQL Server
    trả dòng theo thứ tự tuỳ query plan → `train_test_split(random_state=42)` ra split
    KHÁC nhau giữa notebook 04 (fit model) và 06/07 (dựng lại split) → "test" của 06/07
    lẫn dữ liệu train của model (leakage, số test bị thổi phồng). Có ORDER BY thì split
    tái lập được; lưu ý phải chạy lại 04→06→07 cùng lượt để .pkl khớp split ổn định này.
    """
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM {table} ORDER BY order_id", engine)


def load_rfm(view: str = RFM_VIEW) -> pd.DataFrame:
    """Đọc R/F/M GỐC (recency_days, frequency, monetary_total) cho Model B —
    dùng giá trị thật, KHÔNG phải RFM score đã NTILE (đó là cho phân khúc rule-based)."""
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM {view}", engine)
