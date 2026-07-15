"""Test save/load round-trip + inference offset (src/predict.py)."""
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression

from src.predict import (save_model, load_model, predict_review_score,
                         predict_dissatisfaction)


def _tiny_binary_model():
    X = pd.DataFrame({'a': [0, 1, 0, 1, 0, 1], 'b': [0.1, 0.9, 0.2, 0.8, 0.0, 1.0]})
    y = np.array([0, 1, 0, 1, 0, 1])
    clf = LogisticRegression().fit(X, y)
    return {'pipeline': clf, 'is_xgb': False, 'threshold': 0.5, 'model_name': 'LogReg'}, X


def test_save_load_roundtrip(tmp_path):
    model, X = _tiny_binary_model()
    path = tmp_path / "m.pkl"
    save_model(model, str(path))
    loaded = load_model(str(path))
    lab1, p1 = predict_dissatisfaction(model, X)
    lab2, p2 = predict_dissatisfaction(loaded, X)
    np.testing.assert_array_equal(lab1, lab2)
    np.testing.assert_allclose(p1, p2)


def test_predict_dissatisfaction_applies_threshold():
    model, X = _tiny_binary_model()
    labels, proba = predict_dissatisfaction(model, X)
    assert set(np.unique(labels)) <= {0, 1}
    assert ((proba >= model['threshold']).astype(int) == labels).all()


def test_predict_review_score_xgb_offset():
    class Fake:
        def predict(self, X):
            return np.array([0, 4, 2])  # XGBoost 0-indexed
    assert list(predict_review_score({'pipeline': Fake(), 'is_xgb': True}, None)) == [1, 5, 3]
    assert list(predict_review_score({'pipeline': Fake(), 'is_xgb': False}, None)) == [0, 4, 2]
