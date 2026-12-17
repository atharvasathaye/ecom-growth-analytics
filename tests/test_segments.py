import sys
from pathlib import Path

import numpy as np
import pandas as pd

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from src.cohort import build_cohort_retention, repeat_purchase_stats  # noqa: E402
from src.funnel import compute_funnel  # noqa: E402
from src.rfm import assign_segment, compute_rfm  # noqa: E402


def test_cant_lose_and_lost_can_be_assigned():
    rfm = pd.DataFrame({
        "r_score": [1, 2, 1, 2, 5],
        "f_score": [5, 3, 1, 1, 5],
        "m_score": [5, 1, 1, 1, 5],
    })
    assert assign_segment(rfm).tolist() == ["Cant_Lose", "At-Risk", "Lost", "Hibernating", "Champions"]


def test_every_score_combination_gets_one_segment():
    grid = pd.DataFrame(
        [(r, f, m) for r in range(1, 6) for f in range(1, 6) for m in range(1, 6)],
        columns=["r_score", "f_score", "m_score"],
    )
    seg = assign_segment(grid)
    assert seg.notna().all()
    assert {"Cant_Lose", "Lost"} <= set(seg)


def test_compute_rfm_on_orders():
    rng = np.random.default_rng(0)
    users = [f"u{i}" for i in range(50)]
    orders = pd.DataFrame({
        "user_pseudo_id": rng.choice(users, 300),
        "order_date": pd.Timestamp("2021-01-01") + pd.to_timedelta(rng.integers(0, 90, 300), unit="D"),
        "order_value": rng.uniform(10, 200, 300).round(2),
    })
    rfm = compute_rfm(orders)
    assert rfm["user_pseudo_id"].is_unique
    assert rfm["monetary"].sum() == orders["order_value"].sum().round(2) or abs(
        rfm["monetary"].sum() - orders["order_value"].sum()) < 1e-6


def test_cohort_retention_month_zero_is_one():
    orders = pd.DataFrame({
        "user_pseudo_id": ["a", "a", "b", "c", "c"],
        "order_date": ["2021-01-05", "2021-02-01", "2021-01-20", "2021-02-10", "2021-04-01"],
    })
    ret = build_cohort_retention(orders)
    assert (ret[0] == 1.0).all()
    assert ret.loc[pd.Period("2021-01", "M"), 1] == 0.5


def test_repeat_purchase_rate():
    orders = pd.DataFrame({
        "user_pseudo_id": ["a", "a", "b"],
        "order_date": pd.to_datetime(["2021-01-01", "2021-01-11", "2021-01-05"]),
    })
    assert repeat_purchase_stats(orders)["repeat_rate"] == 0.5


def test_funnel_conversion():
    s = pd.DataFrame({
        "step_session": [1] * 10,
        "step_product_view": [1] * 8 + [0] * 2,
        "step_add_to_cart": [1] * 4 + [0] * 6,
        "step_begin_checkout": [1] * 2 + [0] * 8,
        "step_purchase": [1] + [0] * 9,
    })
    f = compute_funnel(s)
    assert f["sessions"].tolist() == [10, 8, 4, 2, 1]
    assert f.loc[1, "conv_from_prev"] == 0.8
