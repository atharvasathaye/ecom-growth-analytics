"""BigQuery client with a query helper and pre-built loaders for the mart tables."""

import os
import logging
import pandas as pd
from google.cloud import bigquery

logger = logging.getLogger(__name__)

# Fall back to the hardcoded project so notebooks work without a .env file,
# but the env var takes precedence so the same code runs in CI.
PROJECT_ID = os.getenv("GCP_PROJECT_ID", "ecom-analytics-504715")

GA4_DATASET = "bigquery-public-data.ga4_obfuscated_sample_ecommerce"

# Prevents accidental full-table scans from burning through the free tier.
MAX_BYTES_BILLED = 10 * 1024 ** 3  # 10 GB


def get_client(project_id: str = PROJECT_ID) -> bigquery.Client:
    """Return an authenticated BigQuery client.

    Authentication is handled by GOOGLE_APPLICATION_CREDENTIALS. If that env
    var is not set, the client falls back to application default credentials.
    """
    return bigquery.Client(project=project_id)


def run_query(sql: str, project_id: str = PROJECT_ID) -> pd.DataFrame:
    """Run a SQL query against BigQuery and return the result as a DataFrame.

    Applies a 10 GB bytes-billed cap so runaway queries fail fast rather than
    silently consuming quota.
    """
    client = get_client(project_id)
    job_config = bigquery.QueryJobConfig(
        maximum_bytes_billed=MAX_BYTES_BILLED,
        use_query_cache=True,
    )
    logger.info("Running BQ query: %.200s", sql)
    df = client.query(sql, job_config=job_config).to_dataframe()
    logger.info("Returned %d rows", len(df))
    return df


def get_fct_sessions(project_id: str = PROJECT_ID) -> pd.DataFrame:
    return run_query(f"SELECT * FROM `{project_id}.marts.fct_sessions`", project_id)


def get_fct_orders(project_id: str = PROJECT_ID) -> pd.DataFrame:
    return run_query(f"SELECT * FROM `{project_id}.marts.fct_orders`", project_id)


def get_dim_users(project_id: str = PROJECT_ID) -> pd.DataFrame:
    return run_query(f"SELECT * FROM `{project_id}.marts.dim_users`", project_id)


def get_raw_events_sample(n_days: int = 30, project_id: str = PROJECT_ID) -> pd.DataFrame:
    """Pull a lightweight sample of raw GA4 events for the last n_days of data.

    Useful for data quality checks without loading the full event table.
    """
    sql = f"""
    SELECT
        user_pseudo_id,
        event_name,
        PARSE_DATE('%Y%m%d', _TABLE_SUFFIX) AS event_date,
        TIMESTAMP_MICROS(event_timestamp) AS event_timestamp,
        device.category AS device_category,
        geo.country AS country,
        traffic_source.source AS traffic_source,
        traffic_source.medium AS traffic_medium,
        (SELECT value.int_value FROM UNNEST(event_params)
            WHERE key = 'ga_session_id') AS session_id,
        (SELECT COALESCE(value.double_value, CAST(value.int_value AS FLOAT64))
            FROM UNNEST(event_params) WHERE key = 'value') AS event_value,
        (SELECT value.string_value FROM UNNEST(event_params)
            WHERE key = 'transaction_id') AS transaction_id
    FROM `bigquery-public-data.ga4_obfuscated_sample_ecommerce.events_*`
    WHERE _TABLE_SUFFIX BETWEEN
        FORMAT_DATE('%Y%m%d', DATE_SUB(DATE '2021-12-31', INTERVAL {n_days} DAY))
        AND '20211231'
    """
    return run_query(sql, project_id)
