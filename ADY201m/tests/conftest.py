"""Cấu hình pytest dùng chung: đảm bảo import được `src/` và cung cấp DataFrame
tổng hợp (không cần SQL Server) để test feature engineering."""
import pathlib
import sys

import numpy as np
import pandas as pd
import pytest

# Cho phép `import src.*` khi chạy pytest từ bất kỳ cwd nào.
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))


@pytest.fixture
def raw_features_df():
    """Đủ cột thô để engineer_features() + build_xy() chạy end-to-end mà không cần DB.
    price>0 và item_count>=1 (đúng ràng buộc thượng nguồn) → không có chia 0."""
    n = 12
    rng = np.random.default_rng(0)
    return pd.DataFrame({
        'delivery_days': rng.integers(1, 30, n),
        'delivery_delay_days': rng.integers(-10, 10, n),
        'approval_hours': rng.integers(0, 48, n).astype(float),
        'handover_days': rng.integers(0, 5, n).astype(float),
        'estimated_delivery_days': rng.integers(10, 40, n),
        'price': rng.uniform(20, 500, n),
        'freight_value': rng.uniform(5, 40, n),
        'item_count': rng.integers(1, 5, n),
        'seller_count': rng.integers(1, 3, n),
        'payment_installments': rng.integers(1, 10, n),
        'total_payment_value': rng.uniform(30, 550, n),
        'payment_count': rng.integers(1, 3, n),
        'avg_photos_qty': rng.uniform(1, 6, n),
        'avg_description_length': rng.uniform(100, 2000, n),
        'avg_product_weight_g': rng.uniform(100, 5000, n),
        'avg_product_volume_cm3': rng.uniform(500, 50000, n),
        'payment_type': rng.choice(['credit_card', 'boleto', 'voucher'], n),
        'has_voucher': rng.integers(0, 2, n),
        'customer_state': rng.choice(['SP', 'RJ', 'MG'], n),
        'seller_state': rng.choice(['SP', 'RJ', 'MG'], n),
        'product_category': rng.choice(['bed_bath_table', 'health_beauty'], n),
        'order_month': rng.integers(1, 13, n),
        'review_score': rng.integers(1, 6, n),
    })
