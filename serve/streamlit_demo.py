"""Streamlit demo nhỏ — gọi FastAPI để dự đoán trực tiếp (MLOps end-to-end).

Chạy (cần API chạy trước ở cổng 8000):
    uvicorn serve.api:app          # terminal 1
    streamlit run serve/streamlit_demo.py   # terminal 2
"""
import os

import requests
import streamlit as st

API = os.getenv("API_URL", "http://127.0.0.1:8000")

st.set_page_config(page_title="Olist — Predict Demo", page_icon="🛒", layout="centered")
st.title("🛒 Olist — Demo dự đoán trực tiếp")
st.caption("Streamlit → FastAPI → model Phase 5. API: " + API)

try:
    health = requests.get(f"{API}/health", timeout=3).json()
    st.success(f"API OK · models: {', '.join(health['models_loaded'])}")
except Exception:
    st.error(f"Không kết nối được API ở {API}. Chạy: `uvicorn serve.api:app` trước.")
    st.stop()

tab1, tab2 = st.tabs(["⚠️ Dự đoán review tiêu cực", "👥 Phân cụm khách hàng"])

with tab1:
    st.markdown("Dự đoán xác suất đơn bị **review 1-3★** — dùng được *trước* khi khách review, "
                "để CSKH can thiệp sớm.")
    c1, c2 = st.columns(2)
    with c1:
        delivery_delay_days = st.number_input("Giao trễ (ngày, âm = sớm)", value=-12.0, step=1.0)
        delivery_days = st.number_input("Số ngày giao", value=10.0, step=1.0)
        handover_days = st.number_input("Số ngày bàn giao", value=2.0, step=1.0)
        estimated_delivery_days = st.number_input("Số ngày giao dự kiến", value=24.0, step=1.0)
        price = st.number_input("Giá (R$)", value=86.0, step=10.0)
        freight_value = st.number_input("Phí ship (R$)", value=17.2, step=1.0)
    with c2:
        item_count = st.number_input("Số sản phẩm", value=1, step=1)
        seller_count = st.number_input("Số seller", value=1, step=1)
        payment_installments = st.number_input("Số kỳ trả góp", value=2, step=1)
        product_category = st.text_input("Nhóm hàng", value="bed_bath_table")
        seller_state = st.text_input("Bang seller", value="SP")

    if st.button("Dự đoán", type="primary"):
        payload = dict(delivery_delay_days=delivery_delay_days, delivery_days=delivery_days,
                       handover_days=handover_days, estimated_delivery_days=estimated_delivery_days,
                       price=price, freight_value=freight_value, item_count=int(item_count),
                       seller_count=int(seller_count), payment_installments=int(payment_installments),
                       product_category=product_category, seller_state=seller_state)
        r = requests.post(f"{API}/predict/dissatisfaction", json=payload, timeout=10).json()
        m1, m2 = st.columns(2)
        m1.metric("P(không hài lòng)", f"{r['dissatisfaction_proba']:.1%}")
        m2.metric("Mức rủi ro", r["risk_level"].upper())
        if r["will_be_negative"]:
            st.warning("⚠️ Đơn có nguy cơ review tiêu cực → nên CSKH chủ động liên hệ / ưu tiên giao.")
        else:
            st.info("✅ Rủi ro thấp — không cần can thiệp.")

with tab2:
    st.markdown("Gán khách vào **4 segment** (KMeans trên RFM log-transform) để cá nhân hoá chăm sóc.")
    recency_days = st.number_input("Recency — ngày từ lần mua gần nhất", value=120.0, step=10.0)
    frequency = st.number_input("Frequency — số đơn", value=1.0, step=1.0)
    monetary_total = st.number_input("Monetary — tổng chi tiêu (R$)", value=150.0, step=50.0)
    if st.button("Phân cụm", type="primary"):
        r = requests.post(f"{API}/predict/segment",
                          json=dict(recency_days=recency_days, frequency=frequency,
                                    monetary_total=monetary_total), timeout=10).json()
        st.metric("Segment", r["segment"])
        st.caption(f"cluster #{r['cluster']}")
