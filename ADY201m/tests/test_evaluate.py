"""Test threshold tuning + operating point (src/evaluate.py)."""
import numpy as np

from src.evaluate import threshold_max_f1, threshold_min_cost, operating_point


def test_operating_point_counts_and_cost():
    y = np.array([1, 1, 0, 0])
    proba = np.array([0.9, 0.4, 0.8, 0.1])
    op = operating_point(y, proba, threshold=0.5, cost_fn=5, cost_fp=1)
    # pred = [1,0,1,0] -> TP=idx0, FN=idx1, FP=idx2, TN=idx3
    assert op['fn'] == 1
    assert op['fp'] == 1
    assert op['recall'] == 0.5
    assert op['precision'] == 0.5
    assert op['cost'] == 5 * 1 + 1 * 1


def test_operating_point_no_cost_when_not_requested():
    op = operating_point(np.array([1, 0]), np.array([0.9, 0.1]), threshold=0.5)
    assert 'cost' not in op


def test_threshold_max_f1_in_range():
    rng = np.random.default_rng(0)
    y = rng.integers(0, 2, 200)
    proba = np.clip(y * 0.5 + rng.uniform(0, 0.5, 200), 0, 1)
    t = threshold_max_f1(y, proba)
    assert 0.0 <= t <= 1.0


def test_threshold_min_cost_lower_when_fn_expensive():
    rng = np.random.default_rng(1)
    y = rng.integers(0, 2, 300)
    proba = np.clip(y * 0.4 + rng.uniform(0, 0.6, 300), 0, 1)
    t_cheap = threshold_min_cost(y, proba, cost_fn=1, cost_fp=1)
    t_expensive = threshold_min_cost(y, proba, cost_fn=10, cost_fp=1)
    # FN đắt hơn -> ngưỡng tối ưu thấp hơn (đoán positive nhiều hơn, giảm FN)
    assert t_expensive <= t_cheap
