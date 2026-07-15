"""Test phân loại overfit/underfit/good (src/diagnostics.py)."""
from src.diagnostics import gap_report


def test_gap_report_overfit():
    r = gap_report(train_score=0.90, test_score=0.50, good_floor=0.70, name="x")
    assert r['verdict'] == 'OVERFIT'  # rel_gap 0.44 > 0.15


def test_gap_report_underfit():
    r = gap_report(train_score=0.30, test_score=0.30, good_floor=0.35, name="x")
    assert r['verdict'] == 'UNDERFIT'  # gap ~0 nhưng test < floor


def test_gap_report_good():
    r = gap_report(train_score=0.76, test_score=0.75, good_floor=0.70, name="x")
    assert r['verdict'] == 'GOOD'


def test_gap_report_fields():
    r = gap_report(0.8, 0.7, good_floor=0.6)
    assert set(r) >= {'name', 'train', 'test', 'gap', 'rel_gap', 'verdict'}
    assert abs(r['gap'] - 0.1) < 1e-9
