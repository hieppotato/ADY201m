"""Model B — Phân cụm khách hàng bằng KMeans trên RFM gốc.

Không giám sát: tìm nhóm khách hàng tự nhiên theo Recency/Frequency/Monetary,
bổ sung cho phân khúc rule-based (NTILE) của Phase 3. Logic tách khỏi notebook
để debug/tái dùng; notebook 05 chỉ orchestrate + visualize.
"""
import numpy as np
from sklearn.cluster import KMeans
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

RFM_COLS = ['recency_days', 'frequency', 'monetary_total']
RANDOM_STATE = 42


def make_cluster_pipeline(k: int) -> Pipeline:
    """StandardScaler + KMeans(k). Scaler nằm trong pipeline để predict đơn mới
    chỉ cần gọi pipeline.predict (không phải scale thủ công)."""
    return Pipeline([
        ('scale', StandardScaler()),
        ('kmeans', KMeans(n_clusters=k, random_state=RANDOM_STATE, n_init=10)),
    ])


def elbow_inertias(X, k_range=range(2, 11)):
    """Inertia (within-cluster SSE) cho từng K — vẽ để chọn K bằng Elbow method.
    Trả về (list K, list inertia)."""
    ks, inertias = list(k_range), []
    for k in ks:
        inertias.append(make_cluster_pipeline(k).fit(X).named_steps['kmeans'].inertia_)
    return ks, inertias


def fit_kmeans(X, k: int) -> Pipeline:
    """Fit pipeline với K đã chọn (sau khi xem elbow)."""
    return make_cluster_pipeline(k).fit(X)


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
