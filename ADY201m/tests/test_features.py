"""Test feature engineering + preprocessor (src/features.py)."""
import numpy as np

from src.features import (NUMERIC_COLS, CATEGORICAL_COLS, engineer_features,
                          build_xy, make_preprocessor, xgb_sample_weights)


def test_engineer_features_adds_expected_columns(raw_features_df):
    out = engineer_features(raw_features_df)
    for col in ['freight_ratio', 'same_state', 'delivered_late',
                'estimate_buffer_days', 'price_per_item', 'payment_to_price_ratio']:
        assert col in out.columns


def test_engineer_features_does_not_mutate_input(raw_features_df):
    before = set(raw_features_df.columns)
    engineer_features(raw_features_df)
    assert set(raw_features_df.columns) == before  # trả df mới, không sửa df gốc


def test_ratio_features_correct(raw_features_df):
    out = engineer_features(raw_features_df)
    np.testing.assert_allclose(out['freight_ratio'], out['freight_value'] / out['price'])
    np.testing.assert_allclose(out['price_per_item'], out['price'] / out['item_count'])
    np.testing.assert_allclose(out['payment_to_price_ratio'],
                               out['total_payment_value'] / out['price'])


def test_boolean_features_logic(raw_features_df):
    out = engineer_features(raw_features_df)
    assert (out['same_state'] == (out['customer_state'] == out['seller_state']).astype(int)).all()
    assert (out['delivered_late'] == (out['delivery_delay_days'] > 0).astype(int)).all()


def test_no_inf_when_price_and_item_positive(raw_features_df):
    """price>0, item_count>=1 (ràng buộc thượng nguồn) → mọi feature tỷ lệ đều hữu hạn."""
    out = engineer_features(raw_features_df)
    for col in ['freight_ratio', 'price_per_item', 'payment_to_price_ratio']:
        assert np.isfinite(out[col]).all()


def test_build_xy_shapes_and_targets(raw_features_df):
    df = engineer_features(raw_features_df)
    X, y_multi, y_bin = build_xy(df)
    assert list(X.columns) == NUMERIC_COLS + CATEGORICAL_COLS
    assert X.shape[1] == 22
    assert (y_multi == df['review_score']).all()
    assert (y_bin == (df['review_score'] <= 3).astype(int)).all()


def test_make_preprocessor_produces_finite_dense(raw_features_df):
    df = engineer_features(raw_features_df)
    X, _, _ = build_xy(df)
    Xt = make_preprocessor().fit_transform(X)
    arr = Xt.toarray() if hasattr(Xt, 'toarray') else np.asarray(Xt)
    assert arr.shape[0] == len(X)
    assert np.isfinite(arr).all()


def test_xgb_sample_weights_inverse_frequency():
    import pandas as pd
    y = pd.Series([1, 1, 1, 2])  # class 1 hiếm hơn class 2? Không: class 1 gấp 3 -> nhẹ hơn
    w = xgb_sample_weights(y)
    assert w[3] > w[0]  # class thiểu số (2) được trọng số cao hơn
