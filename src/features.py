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

# Reduced feature set for Model A (16 features before OneHot).
# Kept because they are strongest by SHAP/correlation or carry clear business signal:
# - delivery/logistics: strongest driver of negative reviews
# - order complexity: item/seller/payment complexity
# - product/seller context: categorical/product attributes with observed SHAP signal
NUMERIC_COLS = [
    'delivery_days',
    'delivery_delay_days',
    'handover_days',
    'estimated_delivery_days',
    'estimate_buffer_days',
    'item_count',
    'seller_count',
    'payment_installments',
    'freight_value',
    'price_per_item',
    'avg_product_volume_cm3',
    'avg_product_weight_g',
    'avg_description_length',
]
CATEGORICAL_COLS = [
    'delivered_late',
    'seller_state',
    'product_category',
]

SELECTED_FEATURES = NUMERIC_COLS + CATEGORICAL_COLS
EXPECTED_FEATURE_COUNT = 16

assert len(SELECTED_FEATURES) == EXPECTED_FEATURE_COUNT


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Thêm feature tỷ lệ/boolean. Trả về DataFrame mới (không sửa df gốc)."""
    df = df.copy()
    if {'freight_value', 'price'}.issubset(df.columns):
        df['freight_ratio'] = df['freight_value'] / df['price']
    if {'customer_state', 'seller_state'}.issubset(df.columns):
        df['same_state'] = (df['customer_state'] == df['seller_state']).astype(int)
    if 'delivery_delay_days' in df.columns:
        df['delivered_late'] = (df['delivery_delay_days'] > 0).astype(int)
    if {'estimated_delivery_days', 'delivery_days'}.issubset(df.columns):
        df['estimate_buffer_days'] = df['estimated_delivery_days'] - df['delivery_days']
    if {'price', 'item_count'}.issubset(df.columns):
        df['price_per_item'] = df['price'] / df['item_count']
    if {'total_payment_value', 'price'}.issubset(df.columns):
        df['payment_to_price_ratio'] = df['total_payment_value'] / df['price']
    return df


def prepare_model_input(df: pd.DataFrame) -> pd.DataFrame:
    """Return only the 16 selected Model A features, in training order."""
    missing = [col for col in SELECTED_FEATURES if col not in df.columns]
    if missing:
        raise ValueError(
            "Missing required Model A features: " + ", ".join(missing)
        )
    return df.loc[:, SELECTED_FEATURES].copy()


def build_xy(df: pd.DataFrame):
    """Trả về (X, y_multi, y_bin) sau khi đã engineer_features.

    - y_multi: review_score (1-5, bài toán 5-class)
    - y_bin: 1 nếu review_score <= 3 ("không hài lòng", ~21% dữ liệu)
    """
    X = prepare_model_input(df)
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
