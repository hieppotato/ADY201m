"""
dashboard/pages/1_overview.py
KPI Cards + Business Overview charts (Nhóm A).
"""

import streamlit as st
import pandas as pd
from utils.db import load_table, load_view
from utils.charts import (
    chart_monthly_orders,
    chart_quarterly_revenue,
    chart_order_status,
    chart_orders_by_weekday,
    chart_hour_heatmap,
)

st.title("Business Overview")
st.caption("Tổng quan kinh doanh · Nhóm A — Xu hướng đơn hàng & Doanh thu")

# ── Data ──────────────────────────────────────────────────────────────────────
orders   = st.session_state["filtered_orders"] if "filtered_orders" in st.session_state else load_table("olist_orders_dataset")
pay      = load_view("Cleaned_Orders_Payments")
revenue  = load_view("Revenue_Analysis")

filtered_ids = orders["order_id"]
pay_f        = pay[pay["order_id"].isin(filtered_ids)]

# ── KPI Cards ─────────────────────────────────────────────────────────────────
gmv           = pay_f["payment_value"].sum()
total_orders  = len(orders)
aov           = gmv / total_orders if total_orders else 0
delivered     = (orders["order_status"] == "delivered").sum()
delivery_rate = delivered / total_orders * 100 if total_orders else 0
avg_pay       = pay_f.groupby("order_id")["payment_value"].sum().mean() if not pay_f.empty else 0

col1, col2, col3, col4, col5 = st.columns(5)
col1.metric(" GMV",           f"R$ {gmv:,.0f}")
col2.metric(" Total Orders",  f"{total_orders:,}")
col3.metric(" AOV",           f"R$ {aov:.2f}")
col4.metric(" Delivery Rate", f"{delivery_rate:.1f}%")
col5.metric(" Avg Pay Value", f"R$ {avg_pay:.2f}")

st.divider()

# ── Charts Row 1 ──────────────────────────────────────────────────────────────
col_a, col_b = st.columns([2, 1])
with col_a:
    st.plotly_chart(chart_monthly_orders(orders), use_container_width=True)
    st.markdown("""
    > **Insight:** Thị trường Olist tăng trưởng liên tục từ Q3/2016 đến Q4/2017,
    > đạt đỉnh vào tháng 11/2017 (Black Friday). Tháng 9/2018 có dữ liệu bị cắt bớt.
    """)
with col_b:
    st.plotly_chart(chart_order_status(orders), use_container_width=True)
    st.markdown("""
    > **Insight:** ~97% đơn hàng ở trạng thái `delivered` — tỷ lệ hoàn thành cao.
    """)

# ── Charts Row 2 ──────────────────────────────────────────────────────────────
st.plotly_chart(chart_quarterly_revenue(revenue), use_container_width=True)
st.markdown("""
> **Insight:** Product revenue tăng trưởng ổn định theo từng quý.
> Freight revenue chiếm ~14–18% tổng doanh thu — tỷ lệ cao so với chuẩn ngành.
""")

# ── Charts Row 3 ──────────────────────────────────────────────────────────────
col_c, col_d = st.columns(2)
with col_c:
    st.plotly_chart(chart_orders_by_weekday(orders), use_container_width=True)
    st.markdown("> **Insight:** Thứ Hai và Thứ Ba là ngày đặt hàng nhiều nhất.")
with col_d:
    st.plotly_chart(chart_hour_heatmap(orders), use_container_width=True)
    st.markdown("> **Insight:** Giờ cao điểm: 10:00–14:00 và 20:00–22:00.")