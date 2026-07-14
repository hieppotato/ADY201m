"""Inference: nạp model đã train (.pkl) và dự đoán cho đơn mới.

Model lưu dạng dict (xem train/notebook): 5-class = {pipeline, is_xgb, model_name};
nhị phân = {pipeline, is_xgb, threshold, model_name}. Dùng được từ dashboard/script
mà không cần chạy lại notebook.

Đầu vào X phải đã qua `features.engineer_features` + chọn đúng cột feature.
"""
import joblib

from src.features import EXPECTED_FEATURE_COUNT, SELECTED_FEATURES, prepare_model_input


def _pipeline_feature_cols(model: dict) -> list:
    if 'feature_cols' in model:
        cols = list(model['feature_cols'])
        if cols != SELECTED_FEATURES:
            raise ValueError(
                "Loaded Model A artifact does not match the reduced 16-feature "
                "schema. Re-run notebook 04 to regenerate the model artifacts."
            )
        return cols

    pipeline = model.get('pipeline')
    pre = getattr(pipeline, 'named_steps', {}).get('pre') if pipeline is not None else None
    if pre is None:
        return list(SELECTED_FEATURES)

    cols = []
    for _, _, transformer_cols in getattr(pre, 'transformers', []):
        if isinstance(transformer_cols, (list, tuple)):
            cols.extend(transformer_cols)

    if cols != SELECTED_FEATURES or len(cols) != EXPECTED_FEATURE_COUNT:
        raise ValueError(
            "Loaded Model A artifact was not trained with the reduced 16-feature "
            "schema. Re-run notebook 04 to regenerate the model artifacts."
        )
    return cols


def _prepare_model_a_input(model: dict, X):
    feature_cols = _pipeline_feature_cols(model)
    if feature_cols == SELECTED_FEATURES:
        return prepare_model_input(X)

    missing = [col for col in feature_cols if col not in X.columns]
    if missing:
        raise ValueError("Missing required model features: " + ", ".join(missing))
    return X.loc[:, feature_cols].copy()


def save_model(model: dict, path: str):
    if 'pipeline' in model and 'rfm_cols' not in model:
        model = {
            **model,
            'feature_cols': list(SELECTED_FEATURES),
            'feature_count': EXPECTED_FEATURE_COUNT,
        }
    joblib.dump(model, path)


def load_model(path: str) -> dict:
    return joblib.load(path)


def predict_review_score(model: dict, X):
    """Dự đoán review_score 1-5. XGBoost train 0-indexed nên +1."""
    X = _prepare_model_a_input(model, X)
    pred = model['pipeline'].predict(X)
    return pred + 1 if model['is_xgb'] else pred


def predict_dissatisfaction(model: dict, X):
    """Trả về (labels, proba): label 1 = "không hài lòng", áp threshold đã lưu."""
    X = _prepare_model_a_input(model, X)
    proba = model['pipeline'].predict_proba(X)[:, 1]
    labels = (proba >= model['threshold']).astype(int)
    return labels, proba


def assign_cluster(model: dict, X):
    """Model B: gán nhãn cluster cho khách hàng (X gồm cột RFM gốc)."""
    return model['pipeline'].predict(X)
