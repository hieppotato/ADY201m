"""
dashboard/utils/charts.py
Hàm vẽ chart dùng chung giữa các pages — theme nhất quán.
"""

import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd

# ── Colour palette nhất quán ───────────────────────────────────────────────────
AMBER      = "#f0a500"
BLUE       = "#4d9de0"
GREEN      = "#3ecf8e"
RED        = "#f87171"
VIOLET     = "#a78bfa"
TEAL       = "#2dd4bf"
SCALE_ORG  = "Oranges"
SCALE_BLUE = "Blues"
SCALE_TEAL = "Teal"
SCALE_RDYL = "RdYlGn_r"

BG = "rgba(0,0,0,0)"
FONT = dict(family="Syne, sans-serif", color="#e8eaf0")


def _base_layout(**kwargs):
    return dict(
        paper_bgcolor=BG,
        plot_bgcolor="rgba(13,15,18,0.6)",
        font=FONT,
        margin=dict(l=10, r=10, t=50, b=10),
        **kwargs,
    )


# ── A: Business Overview ───────────────────────────────────────────────────────

def chart_monthly_orders(orders: pd.DataFrame):
    """A1 — Xu hướng đơn hàng theo tháng."""
    df = orders.copy()
    df["month"] = pd.to_datetime(df["order_purchase_timestamp"]).dt.to_period("M").astype(str)
    monthly = df.groupby("month").size().reset_index(name="orders")
    fig = px.line(
        monthly, x="month", y="orders", markers=True,
        title="Monthly Order Volume (Trend)",
        labels={"month": "Month", "orders": "Number of Orders"},
        color_discrete_sequence=[AMBER],
    )
    fig.update_xaxes(tickangle=45)
    fig.update_layout(**_base_layout())
    return fig


def chart_quarterly_revenue(revenue: pd.DataFrame):
    """A2 — Doanh thu theo quý (stacked bar: product vs freight)."""
    rev = revenue.copy()
    rev["period"] = rev["year"].astype(str) + "-Q" + rev["quarter"].astype(str)
    q = (rev.groupby("period")[["product_revenue", "freight_revenue"]]
           .sum().reset_index()
           .sort_values("period"))
    q_m = q.melt(id_vars="period",
                 value_vars=["product_revenue", "freight_revenue"],
                 var_name="type", value_name="value")
    fig = px.bar(
        q_m, x="period", y="value", color="type", barmode="stack",
        title="Quarterly Revenue: Product vs Freight (BRL)",
        labels={"value": "Revenue (R$)", "period": "Quarter", "type": ""},
        color_discrete_map={"product_revenue": AMBER, "freight_revenue": BLUE},
    )
    fig.update_xaxes(tickangle=45)
    fig.update_layout(**_base_layout())
    return fig


def chart_order_status(orders: pd.DataFrame):
    """A3 — Phân bố trạng thái đơn hàng (donut)."""
    counts = orders["order_status"].value_counts().reset_index()
    counts.columns = ["status", "count"]
    fig = px.pie(
        counts, names="status", values="count", hole=0.45,
        title="Order Status Distribution",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(**_base_layout())
    return fig


def chart_orders_by_weekday(orders: pd.DataFrame):
    """A4 — Đơn hàng theo ngày trong tuần."""
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    df = orders.copy()
    df["dayofweek"] = pd.to_datetime(df["order_purchase_timestamp"]).dt.day_name()
    counts = df["dayofweek"].value_counts().reindex(day_order).reset_index()
    counts.columns = ["day", "orders"]
    fig = px.bar(
        counts, x="day", y="orders",
        title="Orders by Day of Week",
        labels={"day": "Day", "orders": "Number of Orders"},
        color="orders", color_continuous_scale=SCALE_ORG,
    )
    fig.update_layout(**_base_layout(showlegend=False))
    return fig


def chart_hour_heatmap(orders: pd.DataFrame):
    """A5 — Heatmap giờ × ngày trong tuần."""
    day_order = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    df = orders.copy()
    ts = pd.to_datetime(df["order_purchase_timestamp"])
    df["hour"] = ts.dt.hour
    df["dayofweek"] = ts.dt.day_name()
    pivot = (df.groupby(["dayofweek", "hour"])
               .size().reset_index(name="count")
               .pivot(index="dayofweek", columns="hour", values="count")
               .reindex(day_order))
    fig = px.imshow(
        pivot, aspect="auto", color_continuous_scale="YlOrRd",
        title="Order Heatmap: Hour of Day × Day of Week",
        labels=dict(x="Hour", y="Day", color="Orders"),
    )
    fig.update_layout(**_base_layout())
    return fig


# ── B: Revenue & Payments ──────────────────────────────────────────────────────

def chart_payment_pie(payments: pd.DataFrame):
    """B1 — Tỷ lệ phương thức thanh toán."""
    counts = payments["payment_type"].value_counts().reset_index()
    counts.columns = ["payment_type", "count"]
    fig = px.pie(
        counts, names="payment_type", values="count", hole=0.4,
        title="Payment Method Distribution",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(**_base_layout())
    return fig


def chart_payment_value_by_type(payments: pd.DataFrame):
    """B2 — Tổng giá trị theo phương thức (horizontal bar)."""
    agg = (payments.groupby("payment_type")["payment_value"]
                   .sum().sort_values(ascending=True).reset_index())
    fig = px.bar(
        agg, x="payment_value", y="payment_type", orientation="h",
        title="Total GMV by Payment Type (BRL)",
        labels={"payment_value": "Total Value (R$)", "payment_type": ""},
        color="payment_value", color_continuous_scale=SCALE_ORG, text_auto=".2s",
    )
    fig.update_layout(**_base_layout(showlegend=False))
    return fig


def chart_installments(payments: pd.DataFrame):
    """B3 — Phân bố số kỳ trả góp (credit card only)."""
    cc = payments[payments["payment_type"] == "credit_card"]
    inst = cc["payment_installments"].value_counts().sort_index().reset_index()
    inst.columns = ["installments", "count"]
    fig = px.bar(
        inst.head(12), x="installments", y="count",
        title="Credit Card Installments Distribution",
        labels={"installments": "Number of Installments", "count": "Orders"},
        color="count", color_continuous_scale=SCALE_BLUE,
    )
    fig.update_layout(**_base_layout(showlegend=False))
    return fig


def chart_payment_box(payments: pd.DataFrame):
    """B — Box plot giá trị đơn theo payment_type."""
    fig = px.box(
        payments.query("payment_value > 0 and payment_value < 2000"),
        x="payment_type", y="payment_value", color="payment_type",
        title="Order Value Distribution by Payment Type",
        labels={"payment_value": "Value (R$)", "payment_type": ""},
        points="outliers",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(**_base_layout(showlegend=False))
    return fig


def chart_gmv_area(payments: pd.DataFrame, orders: pd.DataFrame):
    """B — GMV theo tháng, stacked area theo payment_type."""
    orders_ts = orders[["order_id", "order_purchase_timestamp"]].copy()
    orders_ts["month"] = pd.to_datetime(orders_ts["order_purchase_timestamp"]).dt.to_period("M").astype(str)
    pay = payments.merge(orders_ts[["order_id", "month"]], on="order_id")
    monthly_type = pay.groupby(["month", "payment_type"])["payment_value"].sum().reset_index()
    fig = px.area(
        monthly_type, x="month", y="payment_value", color="payment_type",
        title="Monthly GMV by Payment Type (Stacked Area)",
        labels={"payment_value": "GMV (R$)", "month": "Month", "payment_type": ""},
    )
    fig.update_xaxes(tickangle=45)
    fig.update_layout(**_base_layout())
    return fig


# ── C: Delivery ────────────────────────────────────────────────────────────────

def chart_delivery_by_state(delivery: pd.DataFrame):
    """C1 — Avg delivery days theo bang (horizontal bar)."""
    df = delivery.sort_values("avg_delivery_days", ascending=True)
    fig = px.bar(
        df, x="avg_delivery_days", y="state", orientation="h",
        title="Average Delivery Days by State",
        labels={"avg_delivery_days": "Avg Days", "state": "State"},
        color="avg_delivery_days", color_continuous_scale=SCALE_RDYL,
        text=df["avg_delivery_days"].round(1),
    )
    fig.update_layout(**_base_layout(height=700, showlegend=False))
    return fig


def chart_delivery_histogram(orders_clean: pd.DataFrame):
    """C2 — Phân bố số ngày giao hàng."""
    df = orders_clean[orders_clean["delivery_duration_days"].between(0, 60)]
    fig = px.histogram(
        df, x="delivery_duration_days", nbins=60,
        title="Distribution of Delivery Duration (days)",
        labels={"delivery_duration_days": "Days"},
        color_discrete_sequence=[AMBER],
    )
    mean_days = df["delivery_duration_days"].mean()
    fig.add_vline(x=mean_days, line_dash="dash", line_color=BLUE,
                  annotation_text=f"Mean={mean_days:.1f}d")
    fig.update_layout(**_base_layout())
    return fig


def chart_ontime_donut(orders_clean: pd.DataFrame):
    """C3 — Giao đúng hạn vs trễ hạn (donut)."""
    df = orders_clean.copy()
    df["on_time"] = df["delivery_delay_days"].apply(
        lambda x: "On Time / Early" if x <= 0 else "Late"
    ) if "delivery_delay_days" in df.columns else "Unknown"
    counts = df["on_time"].value_counts().reset_index()
    counts.columns = ["status", "count"]
    fig = px.pie(
        counts, names="status", values="count", hole=0.45,
        title="On-Time vs Late Deliveries",
        color_discrete_map={"On Time / Early": GREEN, "Late": RED},
    )
    fig.update_layout(**_base_layout())
    return fig


def chart_delivery_vs_review(orders_clean: pd.DataFrame, reviews: pd.DataFrame):
    """D2 — Delivery days vs Review score (box plot)."""
    merged = orders_clean.merge(reviews[["order_id", "review_score"]], on="order_id", how="inner")
    merged = merged[merged["delivery_duration_days"].between(0, 60)]
    fig = px.box(
        merged, x="review_score", y="delivery_duration_days",
        color="review_score",
        title="Delivery Duration by Review Score",
        labels={"delivery_duration_days": "Delivery Days", "review_score": "Review Score (★)"},
        color_discrete_sequence=px.colors.sequential.Oranges,
    )
    fig.update_layout(**_base_layout(showlegend=False))
    return fig


# ── D: Reviews ─────────────────────────────────────────────────────────────────

def chart_review_distribution(reviews: pd.DataFrame):
    """D1 — Phân bố điểm review."""
    counts = reviews["review_score"].value_counts().sort_index().reset_index()
    counts.columns = ["score", "count"]
    counts["label"] = counts["score"].apply(lambda x: "★" * x)
    fig = px.bar(
        counts, x="score", y="count",
        title="Review Score Distribution (1–5 ★)",
        labels={"score": "Stars", "count": "Number of Reviews"},
        color="count", color_continuous_scale=SCALE_ORG, text_auto=True,
    )
    fig.update_layout(**_base_layout(showlegend=False))
    return fig


def chart_review_by_category(reviews: pd.DataFrame, items: pd.DataFrame,
                              products: pd.DataFrame, category: pd.DataFrame):
    """D3 — Review score theo danh mục."""
    df = (items.merge(products[["product_id", "product_category_name"]], on="product_id")
               .merge(category, on="product_category_name", how="left")
               .merge(reviews[["order_id", "review_score"]], on="order_id"))
    df["product_category_name_english"] = df["product_category_name_english"].fillna("unknown")
    avg = (df.groupby("product_category_name_english")["review_score"]
             .mean().sort_values().reset_index())
    fig = px.bar(
        avg.tail(20), x="review_score", y="product_category_name_english",
        orientation="h",
        title="Avg Review Score by Category (Top 20)",
        labels={"review_score": "Avg ★", "product_category_name_english": ""},
        color="review_score", color_continuous_scale="RdYlGn", range_color=[1, 5],
        text=avg.tail(20)["review_score"].round(2),
    )
    fig.update_layout(**_base_layout(height=550, showlegend=False))
    return fig


# ── E: Geography ───────────────────────────────────────────────────────────────

def chart_top_states(customers: pd.DataFrame, orders: pd.DataFrame):
    """E1 — Top bang theo số đơn hàng."""
    merged = orders.merge(customers[["customer_id", "customer_state"]], on="customer_id")
    state_count = merged["customer_state"].value_counts().reset_index()
    state_count.columns = ["state", "orders"]
    fig = px.bar(
        state_count.head(15), x="orders", y="state", orientation="h",
        title="Top 15 States by Order Volume",
        labels={"orders": "Number of Orders", "state": ""},
        color="orders", color_continuous_scale=SCALE_ORG, text_auto=True,
    )
    fig.update_layout(**_base_layout(height=500, showlegend=False,
                                     yaxis=dict(autorange="reversed")))
    return fig


def chart_seller_vs_customer_by_state(sellers: pd.DataFrame, customers: pd.DataFrame):
    """E5 — Seller vs Customer concentration theo bang (grouped bar)."""
    sel = sellers["seller_state"].value_counts(normalize=True).mul(100).reset_index()
    sel.columns = ["state", "seller_pct"]
    cus = customers["customer_state"].value_counts(normalize=True).mul(100).reset_index()
    cus.columns = ["state", "customer_pct"]
    merged = sel.merge(cus, on="state").sort_values("customer_pct", ascending=False).head(15)
    m = merged.melt(id_vars="state", value_vars=["seller_pct", "customer_pct"],
                    var_name="type", value_name="pct")
    fig = px.bar(
        m, x="state", y="pct", color="type", barmode="group",
        title="Seller vs Customer Concentration by State (%)",
        labels={"pct": "% of Total", "state": "State", "type": ""},
        color_discrete_map={"seller_pct": AMBER, "customer_pct": BLUE},
    )
    fig.update_layout(**_base_layout())
    return fig


# ── F: Products ────────────────────────────────────────────────────────────────

def chart_top_category_revenue(items: pd.DataFrame, products: pd.DataFrame,
                                category: pd.DataFrame):
    """F2 — Top 15 danh mục doanh thu cao."""
    df = (items.merge(products[["product_id", "product_category_name"]], on="product_id")
               .merge(category, on="product_category_name", how="left"))
    df["product_category_name_english"] = df["product_category_name_english"].fillna("unknown")
    top = (df.groupby("product_category_name_english")
             .agg(revenue=("price", "sum"), orders=("order_id", "nunique"))
             .sort_values("revenue", ascending=True).tail(15).reset_index())
    fig = px.bar(
        top, x="revenue", y="product_category_name_english", orientation="h",
        title="Top 15 Categories by Revenue (BRL)",
        labels={"revenue": "Revenue (R$)", "product_category_name_english": ""},
        color="revenue", color_continuous_scale=SCALE_ORG, text_auto=".2s",
    )
    fig.update_layout(**_base_layout(height=500, showlegend=False))
    return fig


def chart_weight_vs_freight(items: pd.DataFrame, products: pd.DataFrame):
    """F4 — Correlation Weight vs Freight (scatter)."""
    df = items.merge(
        products[["product_id", "product_weight_g"]], on="product_id", how="left"
    ).query("product_weight_g < 20000 and freight_value < 100")
    fig = px.scatter(
        df.sample(min(5000, len(df)), random_state=42),
        x="product_weight_g", y="freight_value", opacity=0.3,
        title="Product Weight vs Freight Value",
        labels={"product_weight_g": "Weight (g)", "freight_value": "Freight (R$)"},
        trendline="ols",
        color_discrete_sequence=[AMBER],
    )
    fig.update_layout(**_base_layout())
    return fig


# ── G: RFM ─────────────────────────────────────────────────────────────────────
# R/F/M score và Segment được tính sẵn trong SQL View `RFM_Segments` (NTILE + CASE WHEN)
# — các hàm dưới đây chỉ vẽ chart, không tự tính lại.

def chart_rfm_scatter(rfm: pd.DataFrame):
    """G4 — Scatter Recency × Monetary theo Segment."""
    assert "Segment" in rfm.columns, (
        "expected RFM_Segments view (R/F/M/Segment columns), got something else "
        "— check load_view() call (RFM_Aggregation has no Segment column)"
    )
    fig = px.scatter(
        rfm, x="recency_days", y="monetary_total",
        color="Segment", size="frequency", opacity=0.6, log_y=True,
        title="RFM Customer Segmentation (Recency × Monetary)",
        labels={"recency_days": "Recency (days)",
                "monetary_total": "Total Spend (R$, log)"},
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(**_base_layout())
    return fig


def chart_rfm_donut(rfm: pd.DataFrame):
    """G6 — Donut tỷ lệ phân khúc khách hàng."""
    assert "Segment" in rfm.columns, (
        "expected RFM_Segments view (R/F/M/Segment columns), got something else "
        "— check load_view() call (RFM_Aggregation has no Segment column)"
    )
    counts = rfm["Segment"].value_counts().reset_index()
    counts.columns = ["Segment", "count"]
    fig = px.pie(
        counts, names="Segment", values="count", hole=0.45,
        title="Customer Segment Distribution (RFM)",
        color_discrete_sequence=px.colors.qualitative.Set2,
    )
    fig.update_layout(**_base_layout())
    return fig


def chart_rfm_radar(rfm: pd.DataFrame):
    """G5 — Radar chart trung bình R/F/M theo segment."""
    assert "Segment" in rfm.columns, (
        "expected RFM_Segments view (R/F/M/Segment columns), got something else "
        "— check load_view() call (RFM_Aggregation has no Segment column)"
    )
    avg = rfm.groupby("Segment")[["R", "F", "M"]].mean().reset_index()
    categories = ["R (Recency)", "F (Frequency)", "M (Monetary)"]

    fig = go.Figure()
    colors = px.colors.qualitative.Set2
    for i, row in avg.iterrows():
        values = [row["R"], row["F"], row["M"]]
        values_closed = values + [values[0]]
        fig.add_trace(go.Scatterpolar(
            r=values_closed,
            theta=categories + [categories[0]],
            fill="toself", name=row["Segment"],
            line_color=colors[i % len(colors)],
        ))
    fig.update_layout(
        title="RFM Radar: Segment Profile Comparison",
        polar=dict(radialaxis=dict(visible=True, range=[0, 5])),
        **_base_layout(),
    )
    return fig


# ── Correlation matrix ─────────────────────────────────────────────────────────

def chart_correlation_matrix(model_features: pd.DataFrame):
    """Model-aligned correlation matrix for selected numeric/binary features.

    Pearson correlation is used only for EDA; the ML model consumes the
    row-level features themselves, not these correlation coefficients.
    """
    df = model_features.copy()
    if "delivered_late" not in df.columns:
        df["delivered_late"] = (df["delivery_delay_days"] > 0).astype(int)
    if "estimate_buffer_days" not in df.columns:
        df["estimate_buffer_days"] = df["estimated_delivery_days"] - df["delivery_days"]
    if "price_per_item" not in df.columns:
        df["price_per_item"] = df["price"] / df["item_count"]
    df["negative_review"] = (df["review_score"] <= 3).astype(int)

    cols = [
        "delivery_days", "delivery_delay_days", "handover_days",
        "estimated_delivery_days", "estimate_buffer_days",
        "item_count", "seller_count", "payment_installments",
        "freight_value", "price_per_item", "avg_product_volume_cm3",
        "avg_product_weight_g", "avg_description_length",
        "delivered_late", "review_score", "negative_review",
    ]
    corr = df[cols].corr()
    fig = px.imshow(
        corr, text_auto=".2f", aspect="auto",
        color_continuous_scale="RdBu_r", zmin=-1, zmax=1,
        title="Model Feature Correlation Matrix (numeric/binary)",
    )
    fig.update_layout(**_base_layout(height=760))
    return fig
