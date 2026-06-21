"""
dashboard/utils/db.py
Kết nối SQL Server Express — Windows Authentication (không cần user/pass)
Database: ADY201m_Project_AI2012 trên MYPC\SQLEXPRESS
"""

import os

import streamlit as st
import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()

# ── Connection string SQL Server (Windows Auth) ────────────────────────────────
_DB_SERVER = os.getenv("DB_SERVER", "localhost")
_DB_NAME = os.getenv("DB_NAME", "ADY201m_Project_AI2012")
_DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")

_CONN_STR = (
    f"mssql+pyodbc://@{_DB_SERVER}/{_DB_NAME}"
    f"?driver={_DB_DRIVER.replace(' ', '+')}&trusted_connection=yes&Encrypt=no"
)


@st.cache_resource          # tạo engine 1 lần duy nhất
def get_engine():
    return create_engine(_CONN_STR, fast_executemany=True)


# ── Raw Tables ─────────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)    # cache 1 giờ
def load_table(table_name: str) -> pd.DataFrame:
    """Load 1 raw table từ dbo schema."""
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM dbo.{table_name}", engine)


# ── Cleaned Views ──────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def load_view(view_name: str) -> pd.DataFrame:
    """
    Load 1 Cleaned View hoặc Analysis View.
    Các view có sẵn:
      Cleaned Views  : Cleaned_Orders, Cleaned_Customers,
                       Cleaned_Orders_Payments, Cleaned_Orders_Items
      Analysis Views : Revenue_Analysis, Delivery_Tracking, RFM_Aggregation
    """
    engine = get_engine()
    return pd.read_sql(f"SELECT * FROM dbo.{view_name}", engine)


# ── Arbitrary query ────────────────────────────────────────────────────────────
@st.cache_data(ttl=3600)
def run_query(sql: str) -> pd.DataFrame:
    """Chạy SQL tùy ý — dùng TOP N thay vì LIMIT N (SQL Server)."""
    engine = get_engine()
    return pd.read_sql(sql, engine)


# ── Helper: bulk preload cho notebook ─────────────────────────────────────────
def load_all_tables() -> dict:
    """
    Dùng trong notebook (không dùng trong Streamlit — không có cache decorator).
    Trả về dict tên_bảng → DataFrame.
    """
    engine = get_engine()
    tables = {
        "orders":    "olist_orders_dataset",
        "customers": "olist_customers_dataset",
        "items":     "olist_order_items_dataset",
        "payments":  "olist_order_payments_dataset",
        "reviews":   "olist_order_reviews_dataset",
        "products":  "olist_products_dataset",
        "sellers":   "olist_sellers_dataset",
        "geo":       "olist_geolocation_dataset",
        "category":  "product_category_name_translation",
    }
    views = {
        "orders_clean": "Cleaned_Orders",
        "customers_clean": "Cleaned_Customers",
        "pay_clean":    "Cleaned_Orders_Payments",
        "items_clean":  "Cleaned_Orders_Items",
        "revenue":      "Revenue_Analysis",
        "delivery":     "Delivery_Tracking",
        "rfm":          "RFM_Aggregation",
    }
    result = {}
    for key, tbl in {**tables, **views}.items():
        print(f"  Loading {tbl}...", end=" ")
        result[key] = pd.read_sql(f"SELECT * FROM dbo.{tbl}", engine)
        print(f"{len(result[key]):,} rows")
    return result