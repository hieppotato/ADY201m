"""
dashboard/app.py
Entry point Streamlit — sidebar filter + session_state cho toàn app.
Chạy: cd dashboard && streamlit run app.py
"""

import streamlit as st
import pandas as pd
from utils.db import load_table
from utils.style import apply_custom_css

apply_custom_css()

st.set_page_config(
    page_title="Olist Analytics",
    page_icon=" ",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Load dữ liệu cần cho filter ───────────────────────────────────────────────
orders    = load_table("olist_orders_dataset")
customers = load_table("olist_customers_dataset")
orders["order_purchase_timestamp"] = pd.to_datetime(
    orders["order_purchase_timestamp"], errors="coerce"
)

valid_dates = orders["order_purchase_timestamp"].dropna()
if valid_dates.empty:
    st.error("Không đọc được order_purchase_timestamp hợp lệ nào từ olist_orders_dataset.")
    st.stop()

# ── Sidebar Filters ────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("##  Filters")
    st.markdown("---")

    # Date range
    min_date = valid_dates.min().date()
    max_date = valid_dates.max().date()
    date_range = st.date_input(
        " Date Range",
        value=(min_date, max_date),
        min_value=min_date,
        max_value=max_date,
    )

    # State filter
    states = sorted(customers["customer_state"].unique())
    sel_states = st.multiselect(
        " State",
        options=states,
        default=states,
        placeholder="All states",
    )

    st.markdown("---")
    st.caption("Olist Analytics · ADY201m · AI2012")

# ── Apply filters → session_state ─────────────────────────────────────────────
if len(date_range) == 2:
    start = pd.Timestamp(date_range[0])
    end   = pd.Timestamp(date_range[1]) + pd.Timedelta(days=1)
    mask  = orders["order_purchase_timestamp"].between(start, end)
    filtered_orders = orders[mask]
else:
    filtered_orders = orders

cust_filtered   = customers[customers["customer_state"].isin(sel_states)]
filtered_orders = filtered_orders[
    filtered_orders["customer_id"].isin(cust_filtered["customer_id"])
]

st.session_state["filtered_orders"]   = filtered_orders
st.session_state["filtered_customers"] = cust_filtered

# ── Redirect sang trang overview ──────────────────────────────────────────────
st.switch_page("pages/1_overview.py")