-- Purchase-event grain. One row per completed, non-zero-value transaction.

WITH sessions AS (
    SELECT * FROM {{ ref('stg_ga4_sessions') }}
    WHERE converted = TRUE
),

events AS (
    SELECT * FROM {{ ref('stg_ga4_events') }}
    WHERE event_name = 'purchase'
)

SELECT
    {{ dbt_utils.generate_surrogate_key(['s.user_pseudo_id', 's.transaction_id']) }} AS order_sk,
    s.user_pseudo_id,
    s.session_id,
    s.transaction_id,
    s.session_date                      AS order_date,
    DATE_TRUNC(s.session_date, MONTH)   AS order_month,
    s.session_revenue                   AS order_value,
    s.device_category,
    s.traffic_source,
    s.traffic_medium,
    s.country,
    s.session_number,
    s.is_new_user                       AS is_first_order,
    s.page_views                        AS pre_purchase_page_views,
    s.session_duration_seconds          AS session_duration_s
FROM sessions s
WHERE s.transaction_id IS NOT NULL
  AND s.session_revenue > 0  -- exclude $0 revenue anomalies
