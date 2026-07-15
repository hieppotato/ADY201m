"""FastAPI — đóng gói model Phase 5 thành REST API (MLOps).

Chạy (từ thư mục gốc dự án):
    uvicorn server.api:app --reload
Docs tương tác: http://127.0.0.1:8000/docs

Nạp model từ `models/` (sinh ra bằng notebook 04 + 08). Logic dự đoán/feature
engineering tái dùng từ `src/` — API chỉ là lớp vận chuyển, không viết lại logic.
"""
from contextlib import asynccontextmanager
from pathlib import Path

import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from src.features import engineer_features
from src.predict import (load_model, predict_dissatisfaction, predict_review_score,
                         assign_cluster)

ROOT = Path(__file__).resolve().parents[1]
MODELS = ROOT / "models"

# Giá trị mặc định (median/mode trên train) — để demo chỉ cần gửi vài field quan
# trọng, phần còn lại tự điền hợp lý. Mọi field đều known-at-prediction-time.
DEFAULTS = {
    'delivery_days': 10.0, 'delivery_delay_days': -12.0, 'approval_hours': 1.0,
    'handover_days': 2.0, 'estimated_delivery_days': 24.0, 'price': 86.0,
    'freight_value': 17.2, 'item_count': 1, 'seller_count': 1,
    'payment_installments': 2, 'total_payment_value': 105.2, 'payment_count': 1,
    'avg_photos_qty': 2.0, 'avg_description_length': 608.0,
    'avg_product_weight_g': 700.0, 'avg_product_volume_cm3': 6400.0,
    'payment_type': 'credit_card', 'customer_state': 'SP', 'seller_state': 'SP',
    'product_category': 'bed_bath_table', 'order_month': 8, 'has_voucher': 0,
}

_models: dict = {}
_segment_names: dict = {}


def _segment_label_names(pipeline) -> dict:
    """Đặt tên segment cho từng cluster của KMeans-log từ tâm cụm (giải log+scale
    về R/F/M gốc) — tự suy ra, không hard-code nhãn."""
    km, scaler = pipeline.named_steps['kmeans'], pipeline.named_steps['scale']
    centers = np.expm1(scaler.inverse_transform(km.cluster_centers_))  # (recency, freq, monetary)
    names = {}
    for i, (r, f, m) in enumerate(centers):
        if f >= 1.5:
            names[i] = "Trung thành / repeat"
        elif r < 120:
            names[i] = "Khách mới / đang hoạt động"
        elif m >= 200:
            names[i] = "Giá trị cao đang nguội"
        else:
            names[i] = "Giá trị thấp đang nguội"
    return names


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Nạp model lúc khởi động (lifespan handler — thay @app.on_event('startup') đã deprecated).
    for key, fname in [("dissat", "dissatisfaction_model.pkl"),
                       ("review", "review_score_model.pkl"),
                       ("segment", "kmeans_log_model.pkl")]:
        path = MODELS / fname
        if path.exists():
            _models[key] = load_model(str(path))
    if "segment" in _models:
        _segment_names.update(_segment_label_names(_models["segment"]["pipeline"]))
    yield


app = FastAPI(title="Olist ML API", version="1.0",
              description="Dự đoán review tiêu cực + phân cụm khách hàng (Phase 5).",
              lifespan=lifespan)


# ----------------------------- schemas -----------------------------

class OrderFeatures(BaseModel):
    """Thông tin 1 đơn hàng tại thời điểm vừa giao (mọi field optional, có default)."""
    delivery_days: float = DEFAULTS['delivery_days']
    delivery_delay_days: float = Field(DEFAULTS['delivery_delay_days'],
        description="Số ngày giao trễ so với hẹn (âm = giao sớm)")
    approval_hours: float = DEFAULTS['approval_hours']
    handover_days: float = DEFAULTS['handover_days']
    estimated_delivery_days: float = DEFAULTS['estimated_delivery_days']
    price: float = Field(DEFAULTS['price'], gt=0,
        description="Tổng giá sản phẩm (>0 — mẫu số của freight_ratio/price_per_item)")
    freight_value: float = DEFAULTS['freight_value']
    item_count: int = Field(DEFAULTS['item_count'], gt=0,
        description="Số item (>0 — mẫu số của price_per_item)")
    seller_count: int = DEFAULTS['seller_count']
    payment_installments: int = DEFAULTS['payment_installments']
    total_payment_value: float = DEFAULTS['total_payment_value']
    payment_count: int = DEFAULTS['payment_count']
    avg_photos_qty: float = DEFAULTS['avg_photos_qty']
    avg_description_length: float = DEFAULTS['avg_description_length']
    avg_product_weight_g: float = DEFAULTS['avg_product_weight_g']
    avg_product_volume_cm3: float = DEFAULTS['avg_product_volume_cm3']
    payment_type: str = DEFAULTS['payment_type']
    customer_state: str = DEFAULTS['customer_state']
    seller_state: str = DEFAULTS['seller_state']
    product_category: str = DEFAULTS['product_category']
    order_month: int = DEFAULTS['order_month']
    has_voucher: int = DEFAULTS['has_voucher']


class RFMInput(BaseModel):
    recency_days: float = Field(..., description="Số ngày từ lần mua gần nhất")
    frequency: float = Field(..., description="Số đơn đã mua")
    monetary_total: float = Field(..., description="Tổng chi tiêu")


def _feature_row(order: OrderFeatures) -> pd.DataFrame:
    return engineer_features(pd.DataFrame([order.model_dump()]))


# ----------------------------- endpoints -----------------------------

@app.get("/health")
def health():
    return {"status": "ok", "models_loaded": sorted(_models.keys())}


@app.post("/predict/dissatisfaction")
def predict_dissat(order: OrderFeatures):
    """Xác suất đơn này sẽ bị review tiêu cực (1-3★), dùng được TRƯỚC khi khách review."""
    if "dissat" not in _models:
        raise HTTPException(503, "dissatisfaction_model.pkl chưa có — chạy notebook 04.")
    m = _models["dissat"]
    try:
        labels, proba = predict_dissatisfaction(m, _feature_row(order))
        p = float(proba[0])
    except Exception as e:
        raise HTTPException(500, f"Lỗi khi dự đoán: {type(e).__name__}: {e}")
    if not np.isfinite(p):
        raise HTTPException(422, "Feature sinh ra giá trị NaN/inf — kiểm tra lại input đơn hàng.")
    level = "cao" if p >= m["threshold"] else ("trung bình" if p >= m["threshold"] * 0.6 else "thấp")
    return {"dissatisfaction_proba": round(p, 4), "threshold": round(m["threshold"], 4),
            "will_be_negative": bool(labels[0]), "risk_level": level}


@app.post("/predict/review-score")
def predict_review(order: OrderFeatures):
    """Dự đoán review_score 1-5★ (model 5-class — phụ)."""
    if "review" not in _models:
        raise HTTPException(503, "review_score_model.pkl chưa có — chạy notebook 04.")
    try:
        pred = predict_review_score(_models["review"], _feature_row(order))
    except Exception as e:
        raise HTTPException(500, f"Lỗi khi dự đoán: {type(e).__name__}: {e}")
    return {"predicted_review_score": int(pred[0])}


@app.post("/predict/segment")
def predict_segment(rfm: RFMInput):
    """Gán khách hàng vào 1 trong 4 cụm (KMeans-log) + tên segment."""
    if "segment" not in _models:
        raise HTTPException(503, "kmeans_log_model.pkl chưa có — chạy notebook 08.")
    X = pd.DataFrame([[rfm.recency_days, rfm.frequency, rfm.monetary_total]],
                     columns=_models["segment"]["rfm_cols"])
    c = int(assign_cluster(_models["segment"], X)[0])
    return {"cluster": c, "segment": _segment_names.get(c, f"cluster {c}")}
