"""
dashboard/utils/db.py
Wrapper Streamlit cache quanh src/db.py — logic kết nối/connection string
nằm tập trung ở src/db.py, file này chỉ thêm @st.cache_resource / @st.cache_data.
"""

import sys
from pathlib import Path

import streamlit as st

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))  # ADY201m/ project root

from src.db import get_engine as _get_engine
from src.db import load_all_tables  # noqa: F401  (dùng trong notebook, re-export)
from src.db import load_table as _load_table
from src.db import load_view as _load_view
from src.db import run_query as _run_query


@st.cache_resource          # tạo engine 1 lần duy nhất
def get_engine():
    return _get_engine()


# ── Raw Tables ─────────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)    # cache 1 giờ
def load_table(table_name: str):
    """Load 1 raw table từ dbo schema."""
    return _load_table(table_name)


# ── Cleaned Views ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def load_view(view_name: str):
    """
    Load 1 Cleaned View hoặc Analysis View.
    Các view có sẵn:
      Cleaned Views  : Cleaned_Orders, Cleaned_Customers,
                       Cleaned_Orders_Payments, Cleaned_Orders_Items,
                       Cleaned_Order_Reviews (dedup theo order_id, giữ review mới nhất)
      Analysis Views : Revenue_Analysis, Delivery_Tracking, RFM_Aggregation,
                       Payment_Methods_Analysis, RFM_Segments

    Lưu ý: RFM_Aggregation chỉ có recency_days/frequency/monetary_total, KHÔNG có
    cột Segment/R/F/M. Cần segment khách hàng (chart, lọc theo segment...) thì
    dùng RFM_Segments (build trên RFM_Aggregation, có thêm R/F/M + Segment).
    """
    return _load_view(view_name)


# ── Arbitrary query ────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def run_query(sql: str):
    """Chạy SQL tùy ý — dùng TOP N thay vì LIMIT N (SQL Server)."""
    return _run_query(sql)
