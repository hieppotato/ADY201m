"""Đánh giá model trên test set + threshold tuning cho bài toán nhị phân."""
import numpy as np
import pandas as pd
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


def oof_proba(pipeline, X, y):
    """Out-of-fold P(không hài lòng) trên TRAIN (5-fold). cross_val_predict clone
    pipeline nội bộ -> KHÔNG fit pipeline truyền vào (an toàn để dùng tiếp)."""
    cv = StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)
    return cross_val_predict(pipeline, X, y, cv=cv, method='predict_proba', n_jobs=1)[:, 1]


def threshold_max_f1(y_true, proba):
    """Ngưỡng tối đa F1 (tính trực tiếp từ proba — tách khỏi cross_val_predict để
    tái dùng cùng 1 mảng OOF cho nhiều cách chọn ngưỡng)."""
    prec, rec, thr = precision_recall_curve(y_true, proba)
    f1_curve = 2 * prec * rec / (prec + rec + 1e-12)
    return float(thr[np.argmax(f1_curve[:-1])])


def threshold_min_cost(y_true, proba, cost_fn, cost_fp):
    """Ngưỡng TỐI THIỂU kỳ vọng chi phí. cost_fn = chi phí bỏ sót 1 khách không hài
    lòng (FN); cost_fp = chi phí 1 cảnh báo nhầm (FP). FN thường đắt hơn -> ngưỡng
    thấp hơn (bắt nhiều rủi ro hơn). Quét lưới ngưỡng, chọn tổng chi phí nhỏ nhất."""
    y_true = np.asarray(y_true)
    grid = np.linspace(0.05, 0.95, 181)
    costs = [cost_fn * int(((proba < t) & (y_true == 1)).sum())
             + cost_fp * int(((proba >= t) & (y_true == 0)).sum()) for t in grid]
    return float(grid[int(np.argmin(costs))])


def operating_point(y_true, proba, threshold, cost_fn=None, cost_fp=None):
    """Tóm tắt 1 ngưỡng: recall/precision của lớp "không hài lòng", số FN/FP, và tổng
    chi phí nếu truyền cost_fn/cost_fp."""
    y_true = np.asarray(y_true)
    pred = (proba >= threshold).astype(int)
    tp = int(((pred == 1) & (y_true == 1)).sum())
    fp = int(((pred == 1) & (y_true == 0)).sum())
    fn = int(((pred == 0) & (y_true == 1)).sum())
    out = {'threshold': float(threshold), 'recall': tp / (tp + fn) if tp + fn else 0.0,
           'precision': tp / (tp + fp) if tp + fp else 0.0, 'fn': fn, 'fp': fp}
    if cost_fn is not None and cost_fp is not None:
        out['cost'] = cost_fn * fn + cost_fp * fp
    return out


def slice_report(y_true, proba, groups, threshold, min_support=200):
    """Recall/precision/PR-AUC của lớp "không hài lòng" TÁCH THEO NHÓM.

    Hai công dụng: (1) **fairness** — model có bỏ sót khách ở nhóm này nhiều hơn
    nhóm khác không (vd `customer_state`: bang xa → giao lâu → có thể bị cảnh báo
    rủi ro nhiều hơn mức đáng có); (2) **error analysis** — nhóm nào model sai
    nhiều nhất (slice theo `product_category`, bucket `delivery_days`...).

    Nhóm có < `min_support` mẫu bị BỎ: recall trên vài chục mẫu là nhiễu, đọc vào
    dễ kết luận sai. Nhóm chỉ có 1 lớp cũng bỏ (PR-AUC không định nghĩa được).

    Trả DataFrame [group, n, positive_rate, recall, precision, pr_auc] sort recall
    TĂNG dần → nhóm bị phục vụ tệ nhất nằm đầu bảng.
    """
    df = pd.DataFrame({'group': np.asarray(groups), 'y': np.asarray(y_true),
                       'p': np.asarray(proba)})
    rows = []
    for g, sub in df.groupby('group'):
        if len(sub) < min_support or sub['y'].nunique() < 2:
            continue
        op = operating_point(sub['y'].values, sub['p'].values, threshold)
        rows.append({'group': g, 'n': len(sub), 'positive_rate': sub['y'].mean(),
                     'recall': op['recall'], 'precision': op['precision'],
                     'pr_auc': average_precision_score(sub['y'], sub['p'])})
    return pd.DataFrame(rows).sort_values('recall').reset_index(drop=True)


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
