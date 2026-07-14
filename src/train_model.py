"""Tuning (Optuna) + huấn luyện model cho cả 2 bài toán (5-class & nhị phân).

Tách khỏi notebook để debug/test/tái dùng dễ. Mọi seed cố định = 42; chênh lệch
floating-point nhỏ giữa các lần chạy là do `n_jobs=-1` (thứ tự reduction đa luồng).
"""
import optuna
from sklearn.pipeline import Pipeline
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold, cross_val_score
from sklearn.metrics import f1_score
from xgboost import XGBClassifier

from src.features import (EXPECTED_FEATURE_COUNT, make_preprocessor,
                          prepare_model_input, xgb_sample_weights)

optuna.logging.set_verbosity(optuna.logging.WARNING)

RANDOM_STATE = 42
N_TRIALS = 30


def _selected_training_frame(X):
    X = prepare_model_input(X)
    if X.shape[1] != EXPECTED_FEATURE_COUNT:
        raise ValueError(f"Model A must use exactly {EXPECTED_FEATURE_COUNT} features.")
    return X


def _study():
    return optuna.create_study(
        direction='maximize',
        sampler=optuna.samplers.TPESampler(seed=RANDOM_STATE),
    )


def _cv():
    return StratifiedKFold(n_splits=5, shuffle=True, random_state=RANDOM_STATE)


# ----------------------------- 5-class -----------------------------

def tune_multiclass(X_train, y_train, n_trials=N_TRIALS):
    """Tune RF/XGB/LogReg cho 5-class (scoring = F1-macro).

    Trả về dict {name: (best_cv_score, best_pipeline_chưa_fit, is_xgb)}.
    """
    X_train = _selected_training_frame(X_train)
    cv = _cv()

    def rf_obj(trial):
        params = dict(n_estimators=trial.suggest_int('n_estimators', 50, 300),
                      max_depth=trial.suggest_int('max_depth', 3, 20),
                      min_samples_leaf=trial.suggest_int('min_samples_leaf', 1, 20),
                      class_weight='balanced', random_state=RANDOM_STATE, n_jobs=-1)
        pipe = Pipeline([('pre', make_preprocessor()), ('clf', RandomForestClassifier(**params))])
        return cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1_macro', n_jobs=1).mean()

    def xgb_obj(trial):
        params = dict(n_estimators=trial.suggest_int('n_estimators', 50, 300),
                      max_depth=trial.suggest_int('max_depth', 3, 10),
                      learning_rate=trial.suggest_float('learning_rate', 0.01, 0.3, log=True),
                      subsample=trial.suggest_float('subsample', 0.5, 1.0),
                      colsample_bytree=trial.suggest_float('colsample_bytree', 0.5, 1.0),
                      random_state=RANDOM_STATE, n_jobs=-1, eval_metric='mlogloss')
        scores = []
        for tr, val in cv.split(X_train, y_train):
            X_tr, X_val = X_train.iloc[tr], X_train.iloc[val]
            y_tr, y_val = y_train.iloc[tr], y_train.iloc[val]
            pre = make_preprocessor()
            Xt_tr, Xt_val = pre.fit_transform(X_tr), pre.transform(X_val)
            # XGBoost cần label 0-indexed (review_score 1-5) -> trừ 1 lúc fit, cộng 1 lúc predict
            clf = XGBClassifier(**params)
            clf.fit(Xt_tr, y_tr - 1, sample_weight=xgb_sample_weights(y_tr))
            scores.append(f1_score(y_val, clf.predict(Xt_val) + 1, average='macro'))
        return sum(scores) / len(scores)

    def logreg_obj(trial):
        # lbfgs/l2 thay vì saga: saga multinomial hội tụ rất chậm trên feature set
        # reduced feature set vẫn có OneHot; lbfgs nhanh + ổn định. Parallel 5 fold.
        params = dict(C=trial.suggest_float('C', 1e-3, 1e2, log=True),
                      solver='lbfgs', class_weight='balanced', random_state=RANDOM_STATE, max_iter=1000)
        pipe = Pipeline([('pre', make_preprocessor()), ('clf', LogisticRegression(**params))])
        return cross_val_score(pipe, X_train, y_train, cv=cv, scoring='f1_macro', n_jobs=-1).mean()

    results = {}
    for name, obj, is_xgb in [('RandomForest', rf_obj, False),
                              ('XGBoost', xgb_obj, True),
                              ('LogisticRegression', logreg_obj, False)]:
        st = _study()
        st.optimize(obj, n_trials=n_trials, show_progress_bar=False)
        results[name] = (st.best_value, build_multiclass_pipeline(name, st.best_params), is_xgb)
        print(f"{name:18s} best CV F1-macro: {st.best_value:.4f}")
    return results


def build_multiclass_pipeline(name, params):
    if name == 'RandomForest':
        clf = RandomForestClassifier(**params, class_weight='balanced',
                                     random_state=RANDOM_STATE, n_jobs=-1)
    elif name == 'XGBoost':
        clf = XGBClassifier(**params, random_state=RANDOM_STATE, n_jobs=-1, eval_metric='mlogloss')
    else:
        clf = LogisticRegression(**params, solver='lbfgs', class_weight='balanced',
                                 random_state=RANDOM_STATE, max_iter=1000)
    return Pipeline([('pre', make_preprocessor()), ('clf', clf)])


def select_and_fit_multiclass(results, X_train, y_train):
    """Chọn model CV cao nhất, fit trên toàn bộ train. Trả về (name, pipeline, is_xgb).

    XGBoost cần sample_weight ở CẢ lúc fit cuối (không chỉ lúc CV) — thiếu thì model
    sụp về đoán toàn lớp đa số (5★), F1-macro tụt ~0.30 -> ~0.24.
    """
    X_train = _selected_training_frame(X_train)
    name = max(results, key=lambda k: results[k][0])
    _, pipeline, is_xgb = results[name]
    if is_xgb:
        pipeline.fit(X_train, y_train - 1, clf__sample_weight=xgb_sample_weights(y_train))
    else:
        pipeline.fit(X_train, y_train)
    return name, pipeline, is_xgb


# ----------------------------- nhị phân -----------------------------

def tune_binary(Xb_train, yb_train, n_trials=N_TRIALS):
    """Tune RF/XGB/LogReg cho nhị phân "không hài lòng" (scoring = PR-AUC).

    Trả về (studies dict, spw) — spw = scale_pos_weight cho XGBoost.
    """
    Xb_train = _selected_training_frame(Xb_train)
    spw = (yb_train == 0).sum() / (yb_train == 1).sum()
    cv = _cv()

    def _cv_ap(pipe, parallel_folds=False):
        return cross_val_score(pipe, Xb_train, yb_train, cv=cv, scoring='average_precision',
                               n_jobs=-1 if parallel_folds else 1).mean()

    def rf_obj(trial):
        p = dict(n_estimators=trial.suggest_int('n_estimators', 50, 300),
                 max_depth=trial.suggest_int('max_depth', 3, 20),
                 min_samples_leaf=trial.suggest_int('min_samples_leaf', 1, 20),
                 class_weight='balanced', random_state=RANDOM_STATE, n_jobs=-1)
        return _cv_ap(Pipeline([('pre', make_preprocessor()), ('clf', RandomForestClassifier(**p))]))

    def xgb_obj(trial):
        p = dict(n_estimators=trial.suggest_int('n_estimators', 50, 300),
                 max_depth=trial.suggest_int('max_depth', 3, 10),
                 learning_rate=trial.suggest_float('learning_rate', 0.01, 0.3, log=True),
                 subsample=trial.suggest_float('subsample', 0.5, 1.0),
                 colsample_bytree=trial.suggest_float('colsample_bytree', 0.5, 1.0),
                 scale_pos_weight=spw, random_state=RANDOM_STATE, n_jobs=-1, eval_metric='logloss')
        return _cv_ap(Pipeline([('pre', make_preprocessor()), ('clf', XGBClassifier(**p))]))

    def logreg_obj(trial):
        p = dict(C=trial.suggest_float('C', 1e-3, 1e2, log=True),
                 solver='lbfgs', class_weight='balanced', random_state=RANDOM_STATE, max_iter=1000)
        return _cv_ap(Pipeline([('pre', make_preprocessor()), ('clf', LogisticRegression(**p))]),
                      parallel_folds=True)

    studies = {}
    for name, obj in [('RandomForest', rf_obj), ('XGBoost', xgb_obj),
                      ('LogisticRegression', logreg_obj)]:
        st = _study()
        st.optimize(obj, n_trials=n_trials, show_progress_bar=False)
        studies[name] = st
        print(f"{name:18s} best CV PR-AUC: {st.best_value:.4f}")
    return studies, spw


def build_binary_pipeline(name, params, spw):
    if name == 'RandomForest':
        clf = RandomForestClassifier(**params, class_weight='balanced',
                                     random_state=RANDOM_STATE, n_jobs=-1)
    elif name == 'XGBoost':
        clf = XGBClassifier(**params, scale_pos_weight=spw, random_state=RANDOM_STATE,
                            n_jobs=-1, eval_metric='logloss')
    else:
        clf = LogisticRegression(**params, solver='lbfgs', class_weight='balanced',
                                 random_state=RANDOM_STATE, max_iter=1000)
    return Pipeline([('pre', make_preprocessor()), ('clf', clf)])


def select_binary(studies, spw):
    """Chọn model CV PR-AUC cao nhất. Trả về (name, pipeline chưa fit)."""
    name = max(studies, key=lambda k: studies[k].best_value)
    return name, build_binary_pipeline(name, studies[name].best_params, spw)
