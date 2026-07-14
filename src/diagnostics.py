"""Chẩn đoán overfitting / underfitting cho Model A (học có giám sát).

Hai cách đo, dùng chung train/test split của notebook 04 (random_state=42):

1. **Train-vs-test gap** (`gap_report`): so điểm trên TRAIN với điểm trên TEST.
   - Gap lớn (train >> test)  -> OVERFIT: model học thuộc nhiễu của train, không
     tổng quát hoá.
   - Gap nhỏ nhưng cả hai cùng thấp -> UNDERFIT: model quá đơn giản / feature
     thiếu tín hiệu (high bias).
   - Gap nhỏ + mức chấp nhận được -> GOOD: tổng quát hoá tốt.

2. **Learning curve** (`learning_curve_data`): vẽ điểm train vs CV theo kích thước
   tập huấn luyện. Hai đường còn cách xa nhau ở cuối -> overfit (cần thêm dữ liệu/
   regularize); cả hai bão hoà ở mức thấp -> underfit (cần thêm feature/độ phức tạp).

Model B (KMeans) là học KHÔNG giám sát -> không có train/test gap; "độ phức tạp"
được kiểm soát bằng việc chọn K (elbow), xem notebook 05 — nên module này chỉ
áp dụng cho Model A.
"""
import numpy as np
from sklearn.base import clone
from sklearn.model_selection import StratifiedKFold, learning_curve

RANDOM_STATE = 42


def gap_report(train_score, test_score, good_floor, name="", rel_gap_overfit=0.15):
    """Phân loại OVERFIT/UNDERFIT/GOOD từ train vs test score (đã tính sẵn).

    - rel_gap = (train - test) / train — chênh lệch tương đối.
    - OVERFIT nếu rel_gap > rel_gap_overfit (train cao hơn test rõ rệt).
    - UNDERFIT nếu gap không lớn NHƯNG test < good_floor (cả hai cùng thấp).
    - GOOD nếu còn lại.

    `good_floor` = mức test tối thiểu coi là "đủ tốt" cho metric đang xét (tuỳ bài
    toán: vd ROC-AUC nhị phân ~0.70). Verdict là gợi ý — đọc kèm số thật + learning
    curve, đừng phụ thuộc máy móc.
    """
    gap = train_score - test_score
    rel_gap = gap / train_score if train_score else 0.0
    if rel_gap > rel_gap_overfit:
        verdict = "OVERFIT"
    elif test_score < good_floor:
        verdict = "UNDERFIT"
    else:
        verdict = "GOOD"
    return {"name": name, "train": train_score, "test": test_score,
            "gap": gap, "rel_gap": rel_gap, "verdict": verdict}


def learning_curve_data(estimator, X, y, scoring, n_sizes=6, subsample=None, cv_splits=4):
    """Train vs CV score theo kích thước tập huấn luyện (cho `estimator` CHƯA fit).

    Truyền clone của pipeline đã chọn -> giữ nguyên hyperparams nhưng bỏ trạng thái
    fit; learning_curve refit cv_splits * n_sizes lần (đây là phần "train lại").
    `subsample` lấy mẫu để chạy nhẹ. Trả dict mean/std cho train và CV.

    Lưu ý: chỉ dùng cho estimator mà nhãn y truyền thẳng được (RandomForest/LogReg
    5-class, hoặc model nhị phân nhãn 0/1). KHÔNG dùng cho XGBoost 5-class vì nó cần
    nhãn 0-indexed + sample_weight (xử lý riêng ở src/train.py).
    """
    if subsample and subsample < len(X):
        idx = X.sample(subsample, random_state=RANDOM_STATE).index
        X, y = X.loc[idx], y.loc[idx]
    cv = StratifiedKFold(n_splits=cv_splits, shuffle=True, random_state=RANDOM_STATE)
    sizes, train_scores, val_scores = learning_curve(
        clone(estimator), X, y, cv=cv, scoring=scoring,
        train_sizes=np.linspace(0.1, 1.0, n_sizes), n_jobs=-1,
    )
    return {
        "sizes": sizes,
        "train_mean": train_scores.mean(1), "train_std": train_scores.std(1),
        "val_mean": val_scores.mean(1), "val_std": val_scores.std(1),
    }
