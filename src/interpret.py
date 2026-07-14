"""Diễn giải Model A (nhị phân "không hài lòng") bằng TreeSHAP.

Dùng TreeSHAP GỐC của XGBoost qua `Booster.predict(pred_contribs=True)` -> KHÔNG
cần thư viện `shap` ngoài (xgboost đã có sẵn trong requirements). Giá trị SHAP là
đóng góp của từng feature vào log-odds dự đoán; dương = đẩy về phía "không hài lòng".

Chỉ áp dụng cho model XGBoost (`model['is_xgb']` True) — RF/LogReg không có
pred_contribs gốc.
"""
import pandas as pd
import xgboost as xgb


def shap_contribs(model: dict, X):
    """Trả về (contribs_df, base_value).

    - contribs_df: DataFrame [n_mẫu x n_feature], giá trị SHAP, cột = tên feature
      sau preprocessor (số → `num__`, hạng mục OneHot → `cat__`).
    - base_value: giá trị nền (log-odds trung bình của model).
    """
    if not model.get('is_xgb'):
        raise ValueError("shap_contribs chỉ hỗ trợ model XGBoost (pred_contribs).")
    pre = model['pipeline'].named_steps['pre']
    clf = model['pipeline'].named_steps['clf']
    names = list(pre.get_feature_names_out())
    Xt = pre.transform(X)
    raw = clf.get_booster().predict(xgb.DMatrix(Xt, feature_names=names), pred_contribs=True)
    return pd.DataFrame(raw[:, :-1], columns=names, index=X.index), float(raw[0, -1])


def shap_summary(contribs_df, top=15):
    """Xếp hạng feature theo mean|SHAP| (độ quan trọng), kèm mean SHAP (chiều tác
    động: dương = đẩy về "không hài lòng", âm = đẩy về "hài lòng")."""
    return pd.DataFrame({
        'mean_abs_shap': contribs_df.abs().mean(),
        'mean_shap': contribs_df.mean(),
    }).sort_values('mean_abs_shap', ascending=False).head(top)
