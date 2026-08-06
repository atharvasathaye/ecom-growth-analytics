"""Funnel and conversion analysis utilities."""

import pandas as pd
import numpy as np
from scipy import stats
from typing import Optional


FUNNEL_STEPS = [
    ("step_session",        "Session Started"),
    ("step_product_view",   "Product View"),
    ("step_add_to_cart",    "Add to Cart"),
    ("step_begin_checkout", "Begin Checkout"),
    ("step_purchase",       "Purchase"),
]


def compute_funnel(sessions: pd.DataFrame, group_by: Optional[str] = None) -> pd.DataFrame:
    """Compute step-level funnel metrics, optionally grouped by a segment."""
    cols = [col for col, _ in FUNNEL_STEPS]
    labels = {col: label for col, label in FUNNEL_STEPS}

    if group_by:
        groups = sessions[group_by].dropna().unique()
        results = []
        for grp in groups:
            df = _funnel_for_subset(sessions[sessions[group_by] == grp], cols, labels)
            df[group_by] = grp
            results.append(df)
        return pd.concat(results, ignore_index=True)

    return _funnel_for_subset(sessions, cols, labels)


def _funnel_for_subset(df: pd.DataFrame, cols: list, labels: dict) -> pd.DataFrame:
    rows = []
    prev_count = None
    for col in cols:
        count = int(df[col].sum())
        conv_from_prev = count / prev_count if prev_count else 1.0
        drop_from_prev = 1 - conv_from_prev if prev_count else 0.0
        rows.append({
            "step": col,
            "label": labels[col],
            "sessions": count,
            "conv_from_prev": round(conv_from_prev, 4),
            "drop_from_prev": round(drop_from_prev, 4),
        })
        prev_count = count
    return pd.DataFrame(rows)


def revenue_impact(funnel_df: pd.DataFrame, avg_order_value: float) -> pd.DataFrame:
    """Estimate revenue lost at each funnel drop-off step."""
    df = funnel_df.copy()
    df["sessions_dropped"] = df["sessions"].shift(1) * df["drop_from_prev"]
    df["revenue_lost_est"] = df["sessions_dropped"] * avg_order_value
    df["value_of_1pp_improvement"] = df["sessions"].shift(1) * 0.01 * avg_order_value
    return df


def daily_conversion(
    sessions: pd.DataFrame,
    numerator_col: str = "step_purchase",
    denominator_col: str = "step_session",
) -> pd.DataFrame:
    """Compute daily conversion rate for any funnel transition."""
    daily = sessions.groupby("session_date").agg(
        numerator=(numerator_col, "sum"),
        denominator=(denominator_col, "sum"),
    ).reset_index()
    daily["conversion_rate"] = daily["numerator"] / daily["denominator"]
    return daily


def rolling_zscore_anomalies(
    daily_conv: pd.DataFrame,
    window: int = 14,
    threshold: float = 2.0,
) -> pd.DataFrame:
    """Flag anomalous days in a daily conversion rate series using rolling z-scores."""
    df = daily_conv.copy().sort_values("session_date")
    df["rolling_mean"] = df["conversion_rate"].rolling(window, min_periods=7).mean()
    df["rolling_std"] = df["conversion_rate"].rolling(window, min_periods=7).std()
    df["zscore"] = (df["conversion_rate"] - df["rolling_mean"]) / df["rolling_std"]
    df["is_anomaly"] = df["zscore"].abs() > threshold
    return df


def segment_conversion_table(
    sessions: pd.DataFrame,
    segment_col: str,
    step: str = "step_purchase",
) -> pd.DataFrame:
    """Compute conversion rate by segment with chi-square test vs. the overall rate."""
    overall_rate = sessions[step].mean()
    grp = sessions.groupby(segment_col).agg(
        total=("step_session", "sum"),
        converted=(step, "sum"),
    ).reset_index()
    grp["conversion_rate"] = grp["converted"] / grp["total"]
    grp["vs_overall_pp"] = (grp["conversion_rate"] - overall_rate) * 100

    p_vals = []
    for _, row in grp.iterrows():
        in_seg = [row["converted"], row["total"] - row["converted"]]
        out_seg = [
            sessions[step].sum() - row["converted"],
            len(sessions) - sessions[step].sum() - (row["total"] - row["converted"]),
        ]
        _, p = stats.chi2_contingency([in_seg, out_seg])[:2]
        p_vals.append(round(p, 4))

    grp["chi2_pvalue"] = p_vals
    grp["significant"] = grp["chi2_pvalue"] < 0.05
    return grp.sort_values("conversion_rate", ascending=False).reset_index(drop=True)
