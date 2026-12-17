"""RFM segmentation: Recency, Frequency, Monetary."""

import pandas as pd
import numpy as np
from datetime import date
from typing import Optional


# Evaluated in this order, first match wins. The narrower rules come before the
# broader ones they sit inside: every Cant_Lose customer also meets At-Risk, and
# every Lost customer also meets Hibernating, so listed later they could never match.
SEGMENT_MAP = {
    'Champions':     lambda r, f, m: (r >= 4) & (f >= 4),
    'Loyal':         lambda r, f, m: (r >= 3) & (f >= 3),
    'Cant_Lose':     lambda r, f, m: (r <= 2) & (f >= 4) & (m >= 4),
    'At-Risk':       lambda r, f, m: (r <= 2) & (f >= 3),
    'Lost':          lambda r, f, m: (r == 1) & (f == 1),
    'Hibernating':   lambda r, f, m: (r <= 2) & (f <= 2),
    'Promising':     lambda r, f, m: (r >= 4) & (f <= 2),
}


def compute_rfm(orders: pd.DataFrame,
                reference_date: Optional[date] = None,
                n_quantiles: int = 5) -> pd.DataFrame:
    """Compute RFM scores for each user and assign them to a business segment."""
    orders = orders.copy()
    orders['order_date'] = pd.to_datetime(orders['order_date'])

    if reference_date is None:
        reference_date = orders['order_date'].max().date() + pd.Timedelta(days=1)
    reference_date = pd.Timestamp(reference_date)

    rfm = orders.groupby('user_pseudo_id').agg(
        recency_days=('order_date', lambda x: (reference_date - x.max()).days),
        frequency=('order_date', 'count'),
        monetary=('order_value', 'sum')
    ).reset_index()

    # Score: higher recency score = more recent (lower days)
    rfm['r_score'] = pd.qcut(rfm['recency_days'], q=n_quantiles,
                              labels=list(range(n_quantiles, 0, -1)), duplicates='drop').astype(int)
    rfm['f_score'] = pd.qcut(rfm['frequency'].rank(method='first'), q=n_quantiles,
                              labels=list(range(1, n_quantiles + 1)), duplicates='drop').astype(int)
    rfm['m_score'] = pd.qcut(rfm['monetary'].rank(method='first'), q=n_quantiles,
                              labels=list(range(1, n_quantiles + 1)), duplicates='drop').astype(int)

    rfm['rfm_score'] = rfm['r_score'].astype(str) + rfm['f_score'].astype(str) + rfm['m_score'].astype(str)

    rfm['segment'] = assign_segment(rfm)
    return rfm


def assign_segment(rfm: pd.DataFrame) -> pd.Series:
    """
    Assign named business segments based on R and F scores.
    Evaluated in priority order — first match wins.
    """
    segment = pd.Series(['Other'] * len(rfm), index=rfm.index)
    for name, condition in SEGMENT_MAP.items():
        mask = condition(rfm['r_score'], rfm['f_score'], rfm['m_score'])
        segment[mask & (segment == 'Other')] = name
    return segment


def segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    """Summarize RFM segments: customer count, revenue share, average LTV."""
    total_revenue = rfm['monetary'].sum()
    summary = rfm.groupby('segment').agg(
        customers=('user_pseudo_id', 'count'),
        total_revenue=('monetary', 'sum'),
        avg_monetary=('monetary', 'mean'),
        avg_recency_days=('recency_days', 'mean'),
        avg_frequency=('frequency', 'mean')
    ).reset_index()
    summary['revenue_share_pct'] = (summary['total_revenue'] / total_revenue * 100).round(1)
    summary['pct_customers'] = (summary['customers'] / rfm.shape[0] * 100).round(1)
    return summary.sort_values('total_revenue', ascending=False).reset_index(drop=True)


def estimate_ltv(rfm: pd.DataFrame,
                 avg_lifespan_months: dict = None) -> pd.DataFrame:
    """
    Estimate simple customer lifetime value by segment.
    Formula: LTV = AOV x purchase_frequency_annual x expected_active_months / 12
    """
    if avg_lifespan_months is None:
        avg_lifespan_months = {
            'Champions': 18, 'Loyal': 12, 'At-Risk': 7,
            'Cant_Lose': 14, 'Hibernating': 3, 'Promising': 8,
            'Lost': 1, 'Other': 4
        }

    summary = rfm.groupby('segment').agg(
        avg_order_value=('monetary', lambda x: x.mean() / rfm.loc[x.index, 'frequency'].mean()),
        avg_frequency=('frequency', 'mean'),
        customers=('user_pseudo_id', 'count')
    ).reset_index()
    summary['lifespan_months'] = summary['segment'].map(avg_lifespan_months)
    summary['annual_frequency'] = summary['avg_frequency']  # using observed frequency as annual proxy
    summary['ltv_estimate'] = (
        summary['avg_order_value']
        * summary['annual_frequency']
        * summary['lifespan_months'] / 12
    ).round(2)
    return summary


def revenue_at_risk(rfm: pd.DataFrame,
                    at_risk_segments: list = None) -> dict:
    """Estimate revenue at risk in flagged segments."""
    if at_risk_segments is None:
        at_risk_segments = ['At-Risk', 'Hibernating']
    at_risk = rfm[rfm['segment'].isin(at_risk_segments)]
    return {
        'segments': at_risk_segments,
        'customer_count': len(at_risk),
        'total_historical_revenue': at_risk['monetary'].sum(),
        'avg_revenue_per_customer': at_risk['monetary'].mean(),
        'pct_of_total_customers': len(at_risk) / len(rfm) * 100,
    }
