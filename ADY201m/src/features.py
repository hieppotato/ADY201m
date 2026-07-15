"""Feature engineering + preprocessor cho Model A.

Feature gốc đã có sẵn ở view `Model_Features`; ở đây chỉ thêm các feature
tỷ lệ/boolean (đúng vai trò Python theo bảng phân chia trách nhiệm SQL vs Python
của report) và định nghĩa preprocessor dùng chung cho mọi model.

KHÔNG dùng `review_comment_message`/`review_comment_title` (data leakage — review
text được viết CÙNG LÚC chấm sao, không tồn tại tại thời điểm cần dự đoán).
"""
import pandas as pd
from sklearn.compose import ColumnTransformer
from sklearn.pipeline import Pipeline
from sklearn.impute import SimpleImputer
from sklearn.preprocessing import StandardScaler, OneHotEncoder

# Feature set model dùng = bản đã TỈA theo permutation importance (LEAN-A, 2026-07-14):
# bỏ 6 cột trùng lặp/không đóng góp — delivered_late (bản thô của delivery_delay_days,
# perm-imp ≈ 0), estimate_buffer_days / payment_to_price_ratio / total_payment_value (trùng
# |r|≈1 với delivery_delay_days / freight_ratio / price), payment_count (perm-imp âm),
# has_voucher (~0). CV PR-AUC không đổi (≈0.511). engineer_features() vẫn tính CẢ các cột
# đã bỏ (EDA tương quan ở notebook 01 dùng chúng để minh hoạ đa cộng tuyến; model bỏ qua
# cột thừa qua ColumnTransformer nên .pkl cũ + api.py không vỡ).
NUMERIC_COLS = ['delivery_days', 'delivery_delay_days', 'approval_hours', 'handover_days',
                'estimated_delivery_days', 'price', 'freight_value', 'freight_ratio',
                'price_per_item', 'item_count', 'seller_count', 'payment_installments',
                'avg_photos_qty', 'avg_description_length', 'avg_product_weight_g',
                'avg_product_volume_cm3']
CATEGORICAL_COLS = ['payment_type', 'customer_state', 'seller_state', 'product_category',
                    'order_month', 'same_state']
# Lưu ý: order_month OneHot -> mất tính chu kỳ (tháng 12 và tháng 1 kề nhau bị coi là
# xa nhau). Với model cây (RF/XGBoost) không ảnh hưởng; nếu chuyển sang LogReg nên cân
# nhắc mã hoá sin/cos (cyclical) thay OneHot.


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Thêm feature tỷ lệ/boolean. Trả về DataFrame mới (không sửa df gốc)."""
    df = df.copy()
    df['freight_ratio'] = df['freight_value'] / df['price']
    df['same_state'] = (df['customer_state'] == df['seller_state']).astype(int)
    df['delivered_late'] = (df['delivery_delay_days'] > 0).astype(int)
    df['estimate_buffer_days'] = df['estimated_delivery_days'] - df['delivery_days']
    df['price_per_item'] = df['price'] / df['item_count']
    df['payment_to_price_ratio'] = df['total_payment_value'] / df['price']
    return df


def build_xy(df: pd.DataFrame):
    """Trả về (X, y_multi, y_bin) sau khi đã engineer_features.

    - y_multi: review_score (1-5, bài toán 5-class)
    - y_bin: 1 nếu review_score <= 3 ("không hài lòng", ~21% dữ liệu)
    """
    X = df[NUMERIC_COLS + CATEGORICAL_COLS]
    y_multi = df['review_score']
    y_bin = (df['review_score'] <= 3).astype(int)
    return X, y_multi, y_bin


def make_preprocessor() -> ColumnTransformer:
    """ColumnTransformer chưa fit — mỗi pipeline gọi riêng, KHÔNG share instance
    đã fit. Nhánh numeric có SimpleImputer(median) vì feature mới (timestamp/
    product attr) có thể NULL < 1.4%."""
    numeric = Pipeline([
        ('imp', SimpleImputer(strategy='median')),
        ('scale', StandardScaler()),
    ])
    return ColumnTransformer([
        ('num', numeric, NUMERIC_COLS),
        ('cat', OneHotEncoder(handle_unknown='ignore'), CATEGORICAL_COLS),
    ])


def xgb_sample_weights(y):
    """XGBoost không có class_weight built-in — tự tính sample_weight nghịch đảo
    tần suất class, tương đương class_weight='balanced'."""
    counts = y.value_counts()
    weight_per_class = counts.sum() / (len(counts) * counts)
    return y.map(weight_per_class).values
