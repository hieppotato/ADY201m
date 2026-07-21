"""
dashboard/pages/3_payments.py
Phân tích thanh toán — Nhóm B (Revenue & Payments).
4 charts bắt buộc + 2 charts bổ sung.
"""

import streamlit as st
import pandas as pd
from utils.db import load_table, load_view
from utils.style import apply_custom_css

apply_custom_css()
from utils.charts import (
    chart_payment_pie,
    chart_payment_value_by_type,
    chart_installments,
    chart_payment_box,
    chart_gmv_area,
)

st.title(" Payment Analysis")
st.caption("Phương thức thanh toán · Trả góp · GMV Trend · Nhóm B")

# ── Data ──────────────────────────────────────────────────────────────────────
orders   = st.session_state["filtered_orders"] if "filtered_orders" in st.session_state else load_table("olist_orders_dataset")
payments = load_view("Cleaned_Orders_Payments")   # đã lọc value > 0 & type NOT NULL
pay_f    = payments[payments["order_id"].isin(orders["order_id"])]

# ── Quick stats ────────────────────────────────────────────────────────────────
total_gmv       = pay_f["payment_value"].sum()
avg_installment = pay_f["payment_installments"].mean()
pct_cc          = (pay_f["payment_type"] == "credit_card").mean() * 100
pct_boleto      = (pay_f["payment_type"] == "boleto").mean() * 100

c1, c2, c3, c4 = st.columns(4)
c1.metric(" GMV (filtered)", f"R$ {total_gmv:,.0f}")
c2.metric(" Credit Card %", f"{pct_cc:.1f}%")
c3.metric(" Boleto %",       f"{pct_boleto:.1f}%")
c4.metric(" Avg Installments", f"{avg_installment:.1f}x")

st.divider()

# ── Chart 1 & 2 ───────────────────────────────────────────────────────────────
col1, col2 = st.columns(2)
with col1:
    st.plotly_chart(chart_payment_pie(pay_f), use_container_width=True)
    st.markdown("""
    > **Insight:** Credit card chiếm ~74% giao dịch — phương thức chủ đạo của Olist.
    > Boleto (~19%) là đặc trưng của Brazil — thanh toán tiền mặt tại cửa hàng/ngân hàng.
    """)
with col2:
    st.plotly_chart(chart_payment_value_by_type(pay_f), use_container_width=True)
    st.markdown("""
    > **Insight:** Dù chiếm 74% giao dịch, credit card tạo ra >80% tổng GMV
    > do giá trị đơn credit_card cao hơn boleto đáng kể.
    """)

st.divider()

# ── Chart 3: Installments ─────────────────────────────────────────────────────
st.plotly_chart(chart_installments(pay_f), use_container_width=True)
st.markdown("""
> **Insight:** 1 kỳ (trả toàn bộ) là lựa chọn phổ biến nhất (~35%).
> Trả góp 2–6 kỳ cũng rất phổ biến — người Brazil ưa thích phân nhỏ thanh toán.
> Trả góp >10 kỳ chiếm tỷ lệ nhỏ, thường áp dụng cho đơn hàng giá trị cao.
""")

st.divider()

# ── Chart 4: Box plot ─────────────────────────────────────────────────────────
st.plotly_chart(chart_payment_box(pay_f), use_container_width=True)
st.markdown("""
> **Insight:** Median giá trị credit_card cao hơn boleto ~30%.
> Voucher có phân phối lệch thấp — thường dùng để thanh toán một phần.
> Debit_card có giá trị phân phối tương tự credit_card nhưng ít giao dịch hơn.
""")

st.divider()

# ── Chart 5: Stacked Area GMV Trend ──────────────────────────────────────────
st.subheader(" GMV Trend by Payment Type")
st.plotly_chart(chart_gmv_area(pay_f, orders), use_container_width=True)
st.markdown("""
> **Insight:** GMV tăng mạnh từ Q1/2017 đến Q4/2017. Credit card tăng trưởng nhanh nhất.
> Voucher xuất hiện nhiều hơn cuối 2017 — có thể liên quan đến chương trình khuyến mãi.
""")

st.divider()

# ── Chart 6: Price distribution of products ───────────────────────────────────
st.subheader(" Order Value Histogram")
items_clean = load_view("Cleaned_Orders_Items")
items_f = items_clean[items_clean["order_id"].isin(orders["order_id"])]

order_val = (items_f.groupby("order_id")
             .agg(total_price=("price", "sum"), total_freight=("freight_value", "sum"))
             .reset_index())
order_val["order_total"] = order_val["total_price"] + order_val["total_freight"]
aov_calc = order_val["order_total"].mean()

import plotly.express as px
fig = px.histogram(
    order_val.query("order_total < 1000"),
    x="order_total", nbins=60,
    title=f"Order Value Distribution (AOV = R$ {aov_calc:.2f})",
    labels={"order_total": "Order Value (R$)"},
    color_discrete_sequence=["#f0a500"],
)
fig.add_vline(x=aov_calc, line_dash="dash", line_color="#4d9de0",
              annotation_text=f"AOV = R${aov_calc:.0f}")
fig.update_layout(
    paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8eaf0"),
    showlegend=False,
)
st.plotly_chart(fig, use_container_width=True)
st.markdown(f"""
> **Insight:** Phần lớn đơn hàng có giá trị **R$ 50–300**.
> AOV = **R$ {aov_calc:.2f}** — phản ánh thị trường mid-tier.
> Phân phối lệch phải mạnh: một số đơn giá trị rất cao kéo mean lên cao hơn median.
""")