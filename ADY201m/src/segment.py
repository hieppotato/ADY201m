"""Model B — Phân cụm khách hàng bằng KMeans trên RFM gốc.

Không giám sát: tìm nhóm khách hàng tự nhiên theo Recency/Frequency/Monetary,
bổ sung cho phân khúc rule-based (NTILE) của Phase 3. Logic tách khỏi notebook
để debug/tái dùng; notebook 05 chỉ orchestrate + visualize.
"""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler, FunctionTransformer
from sklearn.metrics import silhouette_score, davies_bouldin_score

RFM_COLS = ['recency_days', 'frequency', 'monetary_total']
RANDOM_STATE = 42


def make_cluster_pipeline(k: int, log: bool = False) -> Pipeline:
    """(log1p →) StandardScaler → KMeans(k). Scaler nằm trong pipeline để predict
    đơn mới chỉ cần gọi pipeline.predict (không phải scale thủ công).

    `log=True` thêm bước `log1p` trước scale: R/F/M (nhất là monetary) lệch phải
    nặng → vài đơn cực lớn kéo KMeans tạo 1 cụm outlier; log1p nén đuôi để cụm phản
    ánh tầng giá trị của TOÀN BỘ khách thay vì cô lập outlier. log1p (không phải log)
    để chịu được giá trị 0 (vd monetary_total = 0)."""
    steps = []
    if log:
        steps.append(('log', FunctionTransformer(np.log1p)))
    steps += [('scale', StandardScaler()),
              ('kmeans', KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10))]
    return Pipeline(steps)


def elbow_inertias(X, k_range=range(2, 11), log: bool = False):
    """Inertia (within-cluster SSE) cho từng K — vẽ để chọn K bằng Elbow method.
    Trả về (list K, list inertia)."""
    ks, inertias = list(k_range), []
    for k in ks:
        inertias.append(make_cluster_pipeline(k, log).fit(X).named_steps['kmeans'].inertia_)
    return ks, inertias


def cluster_scores(X, k_range=range(2, 11), log: bool = False, sample_size=5000):
    """Với mỗi K: silhouette (cao = cụm tách rõ) + Davies-Bouldin (thấp = tốt) trên
    không gian đã (log+)scale — bổ sung cho Elbow để xác nhận K khách quan hơn.

    Silhouette O(n²) nên lấy mẫu `sample_size`. Trả DataFrame [k, silhouette,
    davies_bouldin, inertia]. Lưu ý: chỉ so silhouette giữa các K TRONG CÙNG một
    không gian (log hay raw); không so chéo log vs raw vì khác thước đo khoảng cách."""
    rows = []
    for k in k_range:
        pipe = make_cluster_pipeline(k, log).fit(X)
        labels = pipe.named_steps['kmeans'].labels_
        Xt = pipe[:-1].transform(X)  # (log+)scale, bỏ bước kmeans cuối
        rows.append({
            'k': k,
            'silhouette': silhouette_score(Xt, labels, sample_size=sample_size,
                                           random_state=RANDOM_STATE),
            'davies_bouldin': davies_bouldin_score(Xt, labels),
            'inertia': pipe.named_steps['kmeans'].inertia_,
        })
    return pd.DataFrame(rows)


def fit_kmeans(X, k: int, log: bool = False) -> Pipeline:
    """Fit pipeline với K đã chọn (sau khi xem elbow). `log=True` cho bản cải thiện."""
    return make_cluster_pipeline(k, log).fit(X)


def cluster_profile(df_rfm, labels):
    """Trung bình R/F/M + số khách mỗi cluster — để diễn giải nhóm (đặt tên segment)."""
    prof = df_rfm[RFM_COLS].copy()
    prof['cluster'] = labels
    summary = prof.groupby('cluster').agg(
        n_customers=('cluster', 'size'),
        recency_days=('recency_days', 'mean'),
        frequency=('frequency', 'mean'),
        monetary_total=('monetary_total', 'mean'),
    ).round(1)
    return summary
