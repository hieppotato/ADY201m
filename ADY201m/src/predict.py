"""Inference: nạp model đã train (.pkl) và dự đoán cho đơn mới.

Model lưu dạng dict (xem train/notebook): 5-class = {pipeline, is_xgb, model_name};
nhị phân = {pipeline, is_xgb, threshold, model_name}. Dùng được từ dashboard/script
mà không cần chạy lại notebook.

Đầu vào X phải đã qua `features.engineer_features` + chọn đúng cột feature.
"""
import joblib


def save_model(model: dict, path: str):
    joblib.dump(model, path)


def load_model(path: str) -> dict:
    return joblib.load(path)


def predict_review_score(model: dict, X):
    """Dự đoán review_score 1-5. XGBoost train 0-indexed nên +1."""
    pred = model['pipeline'].predict(X)
    return pred + 1 if model['is_xgb'] else pred


def predict_dissatisfaction(model: dict, X):
    """Trả về (labels, proba): label 1 = "không hài lòng", áp threshold đã lưu."""
    proba = model['pipeline'].predict_proba(X)[:, 1]
    labels = (proba >= model['threshold']).astype(int)
    return labels, proba


def assign_cluster(model: dict, X):
    """Model B: gán nhãn cluster cho khách hàng (X gồm cột RFM gốc)."""
    return model['pipeline'].predict(X)
