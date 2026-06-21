"""
src/db.py
Kết nối SQL Server dùng chung — dashboard và notebooks đều import từ đây.
Database: ADY201m_Project_AI2012 — Windows Authentication (không cần user/pass)
"""

import os
from functools import lru_cache

import pandas as pd
from dotenv import load_dotenv
from sqlalchemy import create_engine

load_dotenv()

_DB_SERVER = os.getenv("DB_SERVER", "localhost")
_DB_NAME = os.getenv("DB_NAME", "ADY201m_Project_AI2012")
_DB_DRIVER = os.getenv("DB_DRIVER", "ODBC Driver 17 for SQL Server")

_CONN_STR = (
    f"mssql+pyodbc://@{_DB_SERVER}/{_DB_NAME}"
    f"?driver={_DB_DRIVER.replace(' ', '+')}&trusted_connection=yes"
    f"&Encrypt=no&TrustServerCertificate=yes"
)


@lru_cache(maxsize=1)
def get_engine():
    """Tạo engine 1 lần duy nhất cho cả process (notebook hoặc dashboard)."""
    return create_engine(_CONN_STR, fast_executemany=True)


def load_table(table_name: str) -> pd.DataFrame:
    """Load 1 raw table từ dbo schema."""
    return pd.read_sql(f"SELECT * FROM dbo.{table_name}", get_engine())


def load_view(view_name: str) -> pd.DataFrame:
    """
    Load 1 Cleaned View hoặc Analysis View.
    Các view có sẵn:
      Cleaned Views  : Cleaned_Orders, Cleaned_Customers,
                       Cleaned_Orders_Payments, Cleaned_Orders_Items,
                       Cleaned_Order_Reviews (dedup theo order_id, giữ review mới nhất)
      Analysis Views : Revenue_Analysis, Delivery_Tracking, RFM_Aggregation,
                       Payment_Methods_Analysis, RFM_Segments, Model_Features

    Lưu ý: RFM_Aggregation chỉ có recency_days/frequency/monetary_total, KHÔNG có
    cột Segment/R/F/M. Cần segment khách hàng (chart, lọc theo segment...) thì
    dùng RFM_Segments (build trên RFM_Aggregation, có thêm R/F/M + Segment).
    """
    return pd.read_sql(f"SELECT * FROM dbo.{view_name}", get_engine())


def run_query(sql: str) -> pd.DataFrame:
    """Chạy SQL tùy ý — dùng TOP N thay vì LIMIT N (SQL Server)."""
    return pd.read_sql(sql, get_engine())


def load_all_tables() -> dict:
    """
    Dùng trong notebook — load toàn bộ raw table + view vào 1 dict.
    Trả về dict tên_bảng → DataFrame.
    """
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
        "orders_clean":     "Cleaned_Orders",
        "customers_clean":  "Cleaned_Customers",
        "pay_clean":        "Cleaned_Orders_Payments",
        "items_clean":      "Cleaned_Orders_Items",
        "reviews_clean":    "Cleaned_Order_Reviews",
        "revenue":          "Revenue_Analysis",
        "delivery":         "Delivery_Tracking",
        "rfm":              "RFM_Aggregation",
        "payment_methods":  "Payment_Methods_Analysis",
        "rfm_segments":     "RFM_Segments",
        "model_features":   "Model_Features",
    }
    result = {}
    for key, tbl in {**tables, **views}.items():
        print(f"  Loading {tbl}...", end=" ")
        result[key] = pd.read_sql(f"SELECT * FROM dbo.{tbl}", get_engine())
        print(f"{len(result[key]):,} rows")
    return result
