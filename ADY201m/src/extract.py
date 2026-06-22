"""Tầng lấy dữ liệu: đọc feature view từ SQL Server ra DataFrame.

Tách khỏi `db.py` (tầng kết nối): `db.get_engine()` lo connection string/engine,
còn module này lo việc "lấy đúng bảng/view nào ra".
"""
import pandas as pd

from src.db import get_engine

FEATURES_TABLE = "dbo.Model_Features"
RFM_VIEW = "dbo.RFM_Aggregation"


def load_features(table: str = FEATURES_TABLE) -> pd.DataFrame:
    """Đọc toàn bộ view feature (1 dòng/đơn hàng, không fan-out)."""
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM {table}", engine)


def load_rfm(view: str = RFM_VIEW) -> pd.DataFrame:
    """Đọc R/F/M GỐC (recency_days, frequency, monetary_total) cho Model B —
    dùng giá trị thật, KHÔNG phải RFM score đã NTILE (đó là cho phân khúc rule-based)."""
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM {view}", engine)
