"""Cohort analysis and retention curve computation."""

import pandas as pd
import numpy as np
from typing import Optional


def build_cohort_retention(orders: pd.DataFrame,
                            max_months: int = 6) -> pd.DataFrame:
    """Build a monthly cohort retention matrix. Month 0 is always 1.0."""
    df = orders[['user_pseudo_id', 'order_date']].copy()
    df['order_month'] = pd.to_datetime(df['order_date']).dt.to_period('M')

    # First purchase month per user
    first_order = df.groupby('user_pseudo_id')['order_month'].min().reset_index()
    first_order.columns = ['user_pseudo_id', 'cohort_month']

    df = df.merge(first_order, on='user_pseudo_id')
    df['months_since_first'] = (
        df['order_month'].dt.start_time.dt.to_period('M').astype(int)
        - df['cohort_month'].dt.start_time.dt.to_period('M').astype(int)
    )
    # Fix: use period subtraction
    df['months_since_first'] = (
        (df['order_month'].apply(lambda x: x.ordinal))
        - (df['cohort_month'].apply(lambda x: x.ordinal))
    )

    df = df[df['months_since_first'].between(0, max_months)]

    cohort_data = df.groupby(['cohort_month', 'months_since_first'])['user_pseudo_id'].nunique().reset_index()
    cohort_data.columns = ['cohort_month', 'months_since_first', 'users']

    pivot = cohort_data.pivot(index='cohort_month', columns='months_since_first', values='users')

    # Normalize by cohort size (month 0)
    cohort_sizes = pivot[0]
    retention = pivot.divide(cohort_sizes, axis=0)

    return retention


def repeat_purchase_stats(orders: pd.DataFrame) -> dict:
    """Compute repeat purchase rate and median days between orders."""
    user_orders = orders.sort_values('order_date').groupby('user_pseudo_id').agg(
        order_count=('order_date', 'count'),
        first_order=('order_date', 'min'),
        last_order=('order_date', 'max')
    ).reset_index()

    repeat_rate = (user_orders['order_count'] > 1).mean()

    repeaters = user_orders[user_orders['order_count'] > 1].copy()
    repeaters['days_between'] = (
        pd.to_datetime(repeaters['last_order'])
        - pd.to_datetime(repeaters['first_order'])
    ).dt.days / (repeaters['order_count'] - 1)

    return {
        'repeat_rate': round(repeat_rate, 4),
        'median_days_between_orders': round(repeaters['days_between'].median(), 1),
        'avg_orders_per_repeater': round(repeaters['order_count'].mean(), 2),
        'n_total_users': len(user_orders),
        'n_repeat_users': len(repeaters),
    }


def retention_by_channel(orders: pd.DataFrame,
                         channel_col: str = 'traffic_source') -> pd.DataFrame:
    """Compare M+1 retention rate across acquisition channels."""
    df = orders.copy()
    df['order_month'] = pd.to_datetime(df['order_date']).dt.to_period('M')

    first_order = df.groupby('user_pseudo_id').agg(
        cohort_month=('order_month', 'min'),
        channel=(channel_col, 'first')
    ).reset_index()

    df2 = df.merge(first_order, on='user_pseudo_id')
    df2['months_since'] = (
        df2['order_month'].apply(lambda x: x.ordinal)
        - df2['cohort_month'].apply(lambda x: x.ordinal)
    )

    cohort_size = first_order.groupby('channel')['user_pseudo_id'].count()
    m1_users = df2[df2['months_since'] == 1].groupby('channel')['user_pseudo_id'].nunique()

    result = pd.DataFrame({'cohort_size': cohort_size, 'm1_retained': m1_users}).reset_index()
    result.columns = ['channel', 'cohort_size', 'm1_retained']
    result['m1_retention_rate'] = result['m1_retained'] / result['cohort_size']
    return result.sort_values('m1_retention_rate', ascending=False).reset_index(drop=True)
