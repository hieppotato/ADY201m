"""
dashboard/pages/4_model_prediction.py
Trang giao diện dùng để thử nghiệm các Model (Prediction, Explainability & Recommendation)
"""
import streamlit as st
import pandas as pd
import os
import sys
import plotly.graph_objects as go
import plotly.express as px

# Thêm root path để có thể import từ src
root_dir = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
if root_dir not in sys.path:
    sys.path.insert(0, root_dir)

from src.predict import load_model, predict_dissatisfaction, predict_review_score
try:
    from src.interpret import shap_contribs
    HAS_SHAP = True
except ImportError:
    HAS_SHAP = False

try:
    from utils.style import apply_custom_css
    apply_custom_css()
except ImportError:
    pass

st.title("Model Dự Đoán")
st.markdown("Dự đoán sự hài lòng, phân tích nguyên nhân gốc rễ (SHAP), chấm điểm khách hàng hàng loạt và phân khúc RFM.")

@st.cache_resource
def get_models():
    models = {}
    models_dir = os.path.join(root_dir, 'models')
    
    dissatisfaction_path = os.path.join(models_dir, 'dissatisfaction_model.pkl')
    if os.path.exists(dissatisfaction_path):
        models['dissatisfaction'] = load_model(dissatisfaction_path)
        
    review_path = os.path.join(models_dir, 'review_score_model.pkl')
    if os.path.exists(review_path):
        models['review'] = load_model(review_path)
        
    kmeans_path = os.path.join(models_dir, 'kmeans_log_model.pkl')
    if not os.path.exists(kmeans_path):
        kmeans_path = os.path.join(models_dir, 'kmeans_model.pkl')
    if os.path.exists(kmeans_path):
        import joblib
        models['segment'] = joblib.load(kmeans_path)
        
    return models

models = get_models()
if not models:
    st.error("Chưa tìm thấy model trong thư mục `models/`.")
    st.stop()

def plot_gauge(prob, title):
    fig = go.Figure(go.Indicator(
        mode = "gauge+number",
        value = prob * 100,
        number = {'suffix': "%", 'font': {'size': 40}},
        title = {'text': title, 'font': {'size': 20}},
        gauge = {
            'axis': {'range': [0, 100]},
            'bar': {'color': "darkred" if prob > 0.5 else "darkgreen"},
            'steps': [
                {'range': [0, 50], 'color': "lightgreen"},
                {'range': [50, 100], 'color': "lightcoral"}
            ]
        }
    ))
    fig.update_layout(height=300, margin=dict(l=20, r=20, t=50, b=20))
    return fig

def plot_shap(contribs_df):
    s = contribs_df.iloc[0].sort_values()
    colors = ['#EF553B' if val > 0 else '#00CC96' for val in s]
    fig = go.Figure(go.Bar(
        x=s.values,
        y=s.index,
        orientation='h',
        marker_color=colors
    ))
    fig.update_layout(
        title="Tác động của các yếu tố (SHAP Values)",
        xaxis_title="Dương (Đỏ) = Tăng rủi ro Không hài lòng",
        yaxis_title="",
        height=450,
        margin=dict(l=10, r=10, t=40, b=10)
    )
    return fig

# Initialize session state variables for Tab 1 inputs
defaults = {
    's_delivery_days': 5.0, 's_delivery_delay': 0.0, 's_handover': 1.0, 
    's_est_delivery': 10.0, 's_est_buffer': 5.0, 's_late': 0,
    's_item': 1.0, 's_seller': 1.0, 's_install': 1.0, 's_freight': 15.0, 's_price_item': 50.0,
    's_vol': 5000.0, 's_weight': 1000.0, 's_desc': 250.0, 's_cat': 'cama_mesa_banho', 's_state': 'SP'
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

def load_random_order():
    """Lấy ngẫu nhiên 1 đơn hàng từ DB và engineer features để điền vào form."""
    try:
        from utils.db import run_query
        from src.features import engineer_features
        q = "SELECT TOP 1 * FROM Model_Features ORDER BY NEWID()"
        df_raw = run_query(q)
        if df_raw is not None and not df_raw.empty:
            df_eng = engineer_features(df_raw)
            row = df_eng.iloc[0]
            st.session_state.s_delivery_days = float(row.get('delivery_days', 5.0))
            st.session_state.s_delivery_delay = float(row.get('delivery_delay_days', 0.0))
            st.session_state.s_handover = float(row.get('handover_days', 1.0))
            st.session_state.s_est_delivery = float(row.get('estimated_delivery_days', 10.0))
            st.session_state.s_est_buffer = float(row.get('estimate_buffer_days', 5.0))
            st.session_state.s_late = int(row.get('delivered_late', 0))
            st.session_state.s_item = float(row.get('item_count', 1.0))
            st.session_state.s_seller = float(row.get('seller_count', 1.0))
            st.session_state.s_install = float(row.get('payment_installments', 1.0))
            st.session_state.s_freight = float(row.get('freight_value', 15.0))
            st.session_state.s_price_item = float(row.get('price_per_item', 50.0))
            st.session_state.s_vol = float(row.get('avg_product_volume_cm3', 5000.0))
            st.session_state.s_weight = float(row.get('avg_product_weight_g', 1000.0))
            st.session_state.s_desc = float(row.get('avg_description_length', 250.0))
            st.session_state.s_cat = str(row.get('product_category', 'cama_mesa_banho'))
            st.session_state.s_state = str(row.get('seller_state', 'SP'))
    except Exception as e:
        st.error(f"Lỗi tải đơn hàng ngẫu nhiên: {e}")

tab1, tab2, tab3 = st.tabs(["Dự đoán Đơn lẻ (Explainability)", "Dự đoán Hàng loạt (Batch)", "Phân khúc Khách hàng"])

with tab1:
    st.markdown("### Dự đoán Rủi ro Khách hàng Không hài lòng")
    col1, col2 = st.columns([1, 1.5])
    
    with col1:
        st.subheader("Cấu hình đầu vào")
        st.button("Tải ngẫu nhiên 1 Đơn hàng từ CSDL", on_click=load_random_order, use_container_width=True, help="Tự động điền dữ liệu của 1 đơn hàng thật vào form bên dưới.")
        
        with st.expander("Thông tin Vận chuyển", expanded=True):
            st.number_input("Số ngày giao", key='s_delivery_days', help="Tổng thời gian từ lúc đặt hàng đến khi nhận hàng.")
            st.number_input("Ngày giao trễ", key='s_delivery_delay', help="Số ngày giao trễ so với dự kiến.")
            st.number_input("Ngày bàn giao", key='s_handover', help="Số ngày người bán chuẩn bị hàng trước khi đưa cho bưu cục.")
            st.number_input("Giao ước tính", key='s_est_delivery', help="Số ngày giao dự kiến lúc khách đặt hàng.")
            st.number_input("Ngày dự phòng", key='s_est_buffer', help="Độ chênh lệch giữa thực tế và ước tính.")
            st.selectbox("Giao trễ?", options=[0, 1], key='s_late', help="1: Có giao trễ, 0: Giao đúng hạn.")
            
        with st.expander("Thông tin Đơn hàng & Thanh toán"):
            st.number_input("Số lượng SP", key='s_item', help="Tổng số sản phẩm trong giỏ hàng.")
            st.number_input("Số người bán", key='s_seller', help="Số lượng người bán tham gia vào đơn hàng này.")
            st.number_input("Số tháng trả góp", key='s_install', help="Khách hàng chọn trả góp bao nhiêu tháng.")
            st.number_input("Phí ship", key='s_freight', help="Tổng phí vận chuyển của đơn hàng.")
            st.number_input("Giá mỗi SP", key='s_price_item', help="Giá tiền trung bình của mỗi sản phẩm.")
            
        with st.expander("Thông tin Sản phẩm"):
            st.number_input("Thể tích SP (cm3)", key='s_vol', help="Thể tích đóng gói trung bình.")
            st.number_input("Trọng lượng SP (g)", key='s_weight', help="Trọng lượng trung bình của sản phẩm.")
            st.number_input("Độ dài mô tả", key='s_desc', help="Độ dài của bài viết mô tả sản phẩm (số ký tự).")
            st.text_input("Danh mục SP", key='s_cat')
            st.text_input("Bang người bán", key='s_state')

    with col2:
        st.subheader("Phân tích & Kết quả")
        input_df = pd.DataFrame([{
            'delivery_days': st.session_state.s_delivery_days, 'delivery_delay_days': st.session_state.s_delivery_delay,
            'handover_days': st.session_state.s_handover, 'estimated_delivery_days': st.session_state.s_est_delivery,
            'estimate_buffer_days': st.session_state.s_est_buffer, 'item_count': st.session_state.s_item,
            'seller_count': st.session_state.s_seller, 'payment_installments': st.session_state.s_install,
            'freight_value': st.session_state.s_freight, 'price_per_item': st.session_state.s_price_item,
            'avg_product_volume_cm3': st.session_state.s_vol, 'avg_product_weight_g': st.session_state.s_weight,
            'avg_description_length': st.session_state.s_desc, 'delivered_late': st.session_state.s_late,
            'seller_state': st.session_state.s_state, 'product_category': st.session_state.s_cat
        }])
        
        if 'dissatisfaction' in models:
            model = models['dissatisfaction']
            labels, proba = predict_dissatisfaction(model, input_df)
            prob = proba[0]
            
            # Gauge Chart
            st.plotly_chart(plot_gauge(prob, "Xác suất KHÔNG HÀI LÒNG"), use_container_width=True)
            
            if labels[0] == 1:
                st.error("CẢNH BÁO: Rủi ro không hài lòng cao! Cần can thiệp CSKH.")
            else:
                st.success("Tốt: Đơn hàng dự kiến mang lại sự hài lòng.")
                
            if HAS_SHAP and model.get('is_xgb'):
                with st.spinner("Đang trích xuất nguyên nhân (SHAP)..."):
                    try:
                        contribs_df, base_val = shap_contribs(model, input_df)
                        st.plotly_chart(plot_shap(contribs_df), use_container_width=True)
                        st.caption("Các thanh màu đỏ cho thấy các chỉ số làm TĂNG nguy cơ khách hàng phẫn nộ. Các thanh màu xanh lục kéo chỉ số rủi ro xuống thấp.")
                    except Exception as e:
                        st.warning(f"Lỗi khi trích xuất SHAP: {str(e)}")
        else:
            st.warning("Không có model Dissatisfaction.")

with tab2:
    st.markdown("### Dự đoán Hàng loạt (Batch Prediction)")
    st.markdown("Tải lên file CSV chứa danh sách đơn hàng. Hệ thống sẽ quét và đánh giá rủi ro cho từng đơn.")
    
    # Template Download
    st.markdown("#### 1. Tải file mẫu (Template)")
    template_cols = [
        'delivery_days', 'delivery_delay_days', 'handover_days', 'estimated_delivery_days',
        'estimate_buffer_days', 'item_count', 'seller_count', 'payment_installments',
        'freight_value', 'price_per_item', 'avg_product_volume_cm3', 'avg_product_weight_g',
        'avg_description_length', 'delivered_late', 'seller_state', 'product_category'
    ]
    template_df = pd.DataFrame(columns=template_cols)
    st.download_button(
        label="Tải Template CSV Mẫu",
        data=template_df.to_csv(index=False).encode('utf-8'),
        file_name='batch_prediction_template.csv',
        mime='text/csv'
    )
    
    st.markdown("#### 2. Tải lên dữ liệu của bạn")
    csv_file = st.file_uploader("Chọn file CSV (Vui lòng tuân thủ đúng cấu trúc cột của file Template)", type=["csv"])
    if csv_file is not None:
        try:
            batch_df = pd.read_csv(csv_file)
            st.write(f"Đã đọc {len(batch_df)} dòng dữ liệu.")
            
            if st.button("Bắt đầu Quét Rủi ro", type="primary"):
                with st.spinner("Đang chạy dự đoán hàng loạt..."):
                    if 'dissatisfaction' in models:
                        model = models['dissatisfaction']
                        labels, proba = predict_dissatisfaction(model, batch_df)
                        
                        result_df = batch_df.copy()
                        result_df['Risk_Probability'] = proba
                        result_df['Risk_Label'] = labels
                        
                        # Sort by highest risk
                        result_df = result_df.sort_values('Risk_Probability', ascending=False)
                        st.success("Hoàn tất quét! Dưới đây là các đơn hàng rủi ro cao nhất.")
                        
                        st.dataframe(result_df.head(50).style.background_gradient(subset=['Risk_Probability'], cmap='Reds'))
                        
                        # Download button
                        csv_data = result_df.to_csv(index=False).encode('utf-8')
                        st.download_button("Tải file kết quả (CSV)", csv_data, "batch_prediction_result.csv", "text/csv")
                    else:
                        st.error("Không có model Dissatisfaction.")
        except Exception as e:
            st.error(f"Lỗi khi xử lý file: {str(e)}")

with tab3:
    st.markdown("### Phân khúc Khách hàng (Customer Segmentation) Dashboard")
    st.markdown("Hệ thống tự động xếp hạng khách hàng bằng KMeans Clustering trên nền tảng dữ liệu RFM (Recency - Frequency - Monetary).")
    
    if 'segment' in models:
        kmeans_model = models['segment']
        
        # --- Phần 1: Dashboard Tổng quan (Visualizations) ---
        st.subheader("1. Tổng quan các nhóm khách hàng")
        try:
            from utils.db import load_view
            with st.spinner("Đang tải dữ liệu khách hàng từ Database..."):
                df_rfm_full = load_view("RFM_Aggregation")
                
                if df_rfm_full is not None and not df_rfm_full.empty:
                    # Lấy mẫu 2000 khách hàng để biểu đồ 3D chạy mượt mà
                    df_sample = df_rfm_full.sample(n=min(2000, len(df_rfm_full)), random_state=42).copy()
                    
                    if isinstance(kmeans_model, dict) and 'pipeline' in kmeans_model:
                        df_sample['Cluster'] = kmeans_model['pipeline'].predict(df_sample[['recency_days', 'frequency', 'monetary_total']])
                    else:
                        df_sample['Cluster'] = kmeans_model.predict(df_sample[['recency_days', 'frequency', 'monetary_total']])
                    
                    df_sample['Cluster'] = df_sample['Cluster'].astype(str) # Ép kiểu chữ để Plotly chọn màu rời rạc
                    
                    summary = df_sample.groupby('Cluster')[['recency_days', 'frequency', 'monetary_total']].mean().round(2).reset_index()
                    
                    # Hiện KPI Metrics
                    st.markdown("##### Chỉ số Hệ thống")
                    kpi_col1, kpi_col2, kpi_col3 = st.columns(3)
                    with kpi_col1:
                        st.metric("Tổng số nhóm (Clusters)", len(summary))
                    with kpi_col2:
                        avg_f = df_sample['frequency'].mean()
                        st.metric("Tần suất mua TB", f"{avg_f:.2f} đơn/khách")
                    with kpi_col3:
                        avg_m = df_sample['monetary_total'].mean()
                        st.metric("Chi tiêu TB", f"${avg_m:.2f} /khách")
                    
                    # Biểu đồ 3D Scatter
                    fig_3d = px.scatter_3d(
                        df_sample, x='recency_days', y='frequency', z='monetary_total',
                        color='Cluster', opacity=0.7,
                        title="Phân bổ Khách hàng theo RFM (3D Scatter - Sample 2000 users)",
                        labels={'recency_days': 'Recency (Ngày)', 'frequency': 'Frequency (Đơn)', 'monetary_total': 'Monetary ($)'}
                    )
                    fig_3d.update_layout(margin=dict(l=0, r=0, b=0, t=40), height=500)
                    st.plotly_chart(fig_3d, use_container_width=True)
                    
                    # Bảng thống kê trung bình RFM
                    st.markdown("**Thống kê trung bình RFM của mỗi Nhóm (Cluster):**")
                    st.dataframe(summary.style.highlight_max(axis=0, color='lightgreen'))
                else:
                    st.warning("Dữ liệu RFM trống.")
        except Exception as e:
            st.warning(f"Không thể kết nối CSDL hoặc tải dữ liệu để vẽ biểu đồ: {str(e)}")
            
        st.markdown("---")
        
        # --- Phần 2: Phân loại Đơn lẻ ---
        st.subheader("2. Định danh khách hàng cụ thể")
        st.info("Điền thông số của 1 khách hàng cụ thể để xem họ rơi vào nhóm nào trên bản đồ.")
        
        col_r, col_f, col_m = st.columns(3)
        with col_r:
            r = st.number_input("Số ngày từ lần mua cuối (Recency)", min_value=0, value=30, key='r1')
        with col_f:
            f = st.number_input("Tổng số đơn hàng (Frequency)", min_value=1, value=5, key='r2')
        with col_m:
            m = st.number_input("Tổng tiền chi tiêu (Monetary)", min_value=0.0, value=500.0, key='r3')
        
        if st.button("Phân Cụm Khách Hàng", type="primary"):
            df_rfm = pd.DataFrame([{'recency_days': r, 'frequency': f, 'monetary_total': m}])
            
            if isinstance(kmeans_model, dict) and 'pipeline' in kmeans_model:
                cluster = kmeans_model['pipeline'].predict(df_rfm)[0]
            else:
                cluster = kmeans_model.predict(df_rfm)[0]
            
            st.success(f"Phân tích hoàn tất! Khách hàng này thuộc **Nhóm (Cluster) {cluster}**")
            
            # Đánh giá dựa trên RFM để gen ra insight
            if r <= 30:
                r_eval = "Vừa mới mua hàng gần đây (Recency thấp)"
                status = "VIP" if f >= 2 else "MỚI"
            elif r <= 90:
                r_eval = "Đã một thời gian chưa mua (Recency trung bình)"
                status = "TIỀM NĂNG"
            else:
                r_eval = "Rất lâu chưa mua hàng (Recency cao)"
                status = "NGUY CƠ RỜI BỎ"
            
            st.markdown(f"""
            #### Đặc điểm của Nhóm (Cluster) {cluster}:
            Dựa trên thông số thuật toán K-Means phân loại, nhóm này mang đặc tính:
            - **Recency ({r} ngày)**: {r_eval}.
            - **Frequency ({f} đơn)**: {"Chỉ mua 1 lần (Khách vãng lai/Mới)" if f == 1 else "Mua hàng nhiều lần (Khách quen)"}.
            - **Monetary (${m:,.2f})**: {"Chi tiêu cao" if m > 200 else "Chi tiêu trung bình/thấp"}.
            """)
            
            if status == "NGUY CƠ RỜI BỎ":
                st.info("**Giải pháp Doanh nghiệp (Actionable Insight):**\nKhách hàng thuộc nhóm **CÓ NGUY CƠ RỜI BỎ (Churn Risk)**. Cần gửi ngay Email Marketing kèm Voucher giảm giá sâu để lôi kéo (Win-back) họ quay lại. Nếu Monetary cao, hãy để nhân viên CSKH gọi điện trực tiếp thăm hỏi.")
            elif status == "VIP":
                st.info("**Giải pháp Doanh nghiệp (Actionable Insight):**\nKhách hàng thuộc nhóm **THÂN THIẾT (Champion/VIP)**. Cần đưa vào chương trình Loyalty, tích điểm, tặng quà tri ân đặc biệt hoặc mời tham gia trải nghiệm sớm (Early Access) sản phẩm mới để giữ chân.")
            elif status == "MỚI":
                st.info("**Giải pháp Doanh nghiệp (Actionable Insight):**\nKhách hàng thuộc nhóm **MỚI (Recent Customer)**. Cần gửi kịch bản email Cảm ơn, xin Đánh giá (Review) trải nghiệm mua hàng và tặng mã Freeship để kích thích họ mua đơn thứ 2.")
            else:
                st.info("**Giải pháp Doanh nghiệp (Actionable Insight):**\nKhách hàng thuộc nhóm **TIỀM NĂNG (Potential Loyalist)**. Nên áp dụng chiến thuật Cross-sell/Up-sell (gợi ý mua kèm combo) để dần dần chuyển đổi họ thành Khách hàng VIP.")
    else:
        st.warning("Model Segment (KMeans) chưa sẵn sàng.")
