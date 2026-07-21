"""
dashboard/pages/2_customer_map.py
Bản đồ phân bố khách hàng — Nhóm E (Địa lý).
Choropleth map 27 bang · Folium Heatmap · Top city · Seller vs Customer
"""

import streamlit as st
import pandas as pd
import json
from utils.style import apply_custom_css

apply_custom_css()
import requests
import folium
from folium.plugins import HeatMap
from streamlit_folium import st_folium
import plotly.express as px
from utils.db import load_table, run_query
from utils.charts import chart_top_states, chart_seller_vs_customer_by_state

st.title(" Customer & Geographic Distribution")
st.caption("Phân bố địa lý · Nhóm E")

# ── Data ──────────────────────────────────────────────────────────────────────
customers  = st.session_state["filtered_customers"] if "filtered_customers" in st.session_state else load_table("olist_customers_dataset")
orders_raw = st.session_state["filtered_orders"] if "filtered_orders" in st.session_state else load_table("olist_orders_dataset")
sellers    = load_table("olist_sellers_dataset")

orders_c = orders_raw[["order_id", "customer_id"]].merge(
    customers[["customer_id", "customer_state", "customer_city"]], on="customer_id"
)

# ── Load GeoJSON (cache via session_state) ───────────────────────────────────
GEO_URL = (
    "https://raw.githubusercontent.com/codeforamerica/"
    "click_that_hood/master/public/data/brazil-states.geojson"
)

if "brazil_geo" not in st.session_state:
    try:
        import os
        local_path = "../data/brazil_geo.json"
        if os.path.exists(local_path):
            with open(local_path, "r", encoding="utf-8") as f:
                st.session_state["brazil_geo"] = json.load(f)
        else:
            st.session_state["brazil_geo"] = requests.get(GEO_URL, timeout=10).json()
    except Exception:
        try:
            st.session_state["brazil_geo"] = requests.get(GEO_URL, timeout=10).json()
        except Exception:
            st.session_state["brazil_geo"] = None

geo = st.session_state["brazil_geo"]

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    " Choropleth by State",
    " Density Heatmap",
    " Top 10 Cities",
    " Seller vs Customer",
])

# ── Tab 1: Choropleth ─────────────────────────────────────────────────────────
with tab1:
    state_orders = (orders_c
                    .groupby("customer_state")
                    .agg(order_count=("order_id", "nunique"),
                         customer_count=("customer_id", "nunique"))
                    .reset_index())

    if geo:
        fig = px.choropleth(
            state_orders,
            geojson=geo,
            locations="customer_state",
            featureidkey="properties.sigla",
            color="order_count",
            color_continuous_scale="Oranges",
            hover_data={"customer_state": True, "order_count": True, "customer_count": True},
            title="Customer Order Distribution by Brazilian State",
            labels={"order_count": "Number of Orders"},
        )
        fig.update_geos(fitbounds="locations", visible=False)
        fig.update_layout(
            margin=dict(l=0, r=0, t=40, b=0), height=540,
            paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8eaf0"),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.markdown("""
        > **Insight:** São Paulo (SP) chiếm ~42% tổng đơn hàng — gấp 5× bang đứng thứ 2 (RJ).
        > Vùng Đông Nam Brazil (SP, RJ, MG) tập trung >60% giao dịch toàn quốc.
        """)
    else:
        st.warning("Không tải được GeoJSON. Kiểm tra kết nối internet.")
        st.dataframe(state_orders.sort_values("order_count", ascending=False), use_container_width=True)

# ── Tab 2: Folium Heatmap ──────────────────────────────────────────────────────
with tab2:
    st.info("Heatmap dùng dữ liệu geolocation — lọc tọa độ ngoài lãnh thổ Brazil.")

    @st.cache_data(ttl=3600)
    def load_geo_data():
        return run_query("""
            SELECT TOP 30000 geolocation_lat, geolocation_lng
            FROM dbo.olist_geolocation_dataset
            WHERE geolocation_lat BETWEEN -35 AND 5
              AND geolocation_lng BETWEEN -75 AND -34
        """)

    geo_df = load_geo_data()
    m = folium.Map(location=[-14.2, -51.9], zoom_start=4, tiles="CartoDB dark_matter")
    HeatMap(geo_df[["geolocation_lat", "geolocation_lng"]].values.tolist(),
            radius=6, blur=10, min_opacity=0.3).add_to(m)
    st_folium(m, width="100%", height=500)   # dùng st_folium, KHÔNG dùng m.save()
    st.markdown("""
    > **Insight:** Mật độ tập trung dày đặc ở bờ biển phía Đông — São Paulo, Rio de Janeiro, Curitiba.
    > Vùng nội địa Amazon (PA, AM) gần như không có điểm.
    """)

# ── Tab 3: Top 10 Cities ──────────────────────────────────────────────────────
with tab3:
    top_city = (orders_c
                .groupby(["customer_city", "customer_state"])
                .size().reset_index(name="orders")
                .sort_values("orders", ascending=False)
                .head(10))
    top_city["label"] = (top_city["customer_city"].str.title()
                         + " (" + top_city["customer_state"] + ")")

    fig = px.bar(
        top_city, x="orders", y="label", orientation="h",
        title="Top 10 Cities by Order Volume",
        labels={"orders": "Orders", "label": ""},
        color="orders", color_continuous_scale="Teal", text_auto=True,
    )
    fig.update_layout(
        yaxis=dict(autorange="reversed"),
        paper_bgcolor="rgba(0,0,0,0)", font=dict(color="#e8eaf0"),
        showlegend=False, height=420,
    )
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("""
    > **Insight:** São Paulo city (SP) dẫn đầu với ~15,000 đơn. 7/10 thành phố lớn nhất
    > thuộc 3 bang: SP, RJ, MG — phản ánh nền kinh tế tập trung ở Đông Nam Brazil.
    """)

# ── Tab 4: Seller vs Customer ─────────────────────────────────────────────────
with tab4:
    fig = chart_seller_vs_customer_by_state(sellers, customers)
    st.plotly_chart(fig, use_container_width=True)
    st.markdown("""
    > **Insight:** SP chiếm ~60% seller nhưng chỉ ~42% customer → seller tập trung cao hơn customer.
    > Các bang như BA, PA, CE có nhiều customer hơn seller tương đối → cơ hội phát triển seller network.
    """)