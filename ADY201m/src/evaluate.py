"""Đánh giá model trên test set + threshold tuning cho bài toán nhị phân."""
import numpy as np
from sklearn.metrics import (accuracy_score, f1_score, roc_auc_score, classification_report,
                             precision_recall_curve, confusion_matrix, average_precision_score)
from sklearn.model_selection import StratifiedKFold, cross_val_predict

RANDOM_STATE = 42


def evaluate_multiclass(pipeline, is_xgb, X_test, y_test):
    """Trả về (metrics dict, y_pred). XGBoost predict 0-indexed nên +1."""
    y_pred = pipeline.predict(X_test) + 1 if is_xgb else pipeline.predict(X_test)
    y_proba = pipeline.predict_proba(X_test)
    metrics = {
        'accuracy': accuracy_score(y_test, y_pred),
        'f1_macro': f1_score(y_test, y_pred, average='macro'),
        'auc_ovr': roc_auc_score(y_test, y_proba, multi_class='ovr', average='macro'),
        'per_class_f1': dict(zip(sorted(y_test.unique()), f1_score(y_test, y_pred, average=None))),
    }
    return metrics, y_pred


def tune_threshold(pipeline, Xb_train, yb_train):
    """Chọn threshold tối đa F1 trên out-of-fold proba của TRAIN (không đụng test).

    cross_val_predict clone pipeline nội bộ -> KHÔNG fit pipeline truyền vào, an toàn
    để fit cuối sau đó.
    """
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    oof_proba = cross_val_predict(pipeline, Xb_train, yb_train, cv=cv,
                                  method='predict_proba', n_jobs=1)[:, 1]
    prec, rec, thr = precision_recall_curve(yb_train, oof_proba)
    f1_curve = 2 * prec * rec / (prec + rec + 1e-12)
    return float(thr[np.argmax(f1_curve[:-1])])  # thr ngắn hơn prec/rec 1 phần tử


def evaluate_binary(pipeline, Xb_test, yb_test, threshold):
    """pipeline phải đã fit trên toàn bộ train. Trả về (metrics dict, yb_pred)."""
    test_proba = pipeline.predict_proba(Xb_test)[:, 1]
    yb_pred = (test_proba >= threshold).astype(int)
    metrics = {
        'roc_auc': roc_auc_score(yb_test, test_proba),
        'pr_auc': average_precision_score(yb_test, test_proba),
        'f1_negative': f1_score(yb_test, yb_pred),
        'threshold': threshold,
        'confusion_matrix': confusion_matrix(yb_test, yb_pred),
    }
    return metrics, yb_pred
