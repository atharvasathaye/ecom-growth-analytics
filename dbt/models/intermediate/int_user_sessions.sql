-- User-grain: session history, purchase history, cohort assignment. One row per user_pseudo_id.

WITH sessions AS (
    SELECT * FROM {{ ref('stg_ga4_sessions') }}
),

user_orders AS (
    SELECT
        user_pseudo_id,
        session_id,
        session_date,
        session_revenue,
        transaction_id,
        ROW_NUMBER() OVER(
            PARTITION BY user_pseudo_id
            ORDER BY session_date, session_id
        ) AS order_sequence
    FROM sessions
    WHERE converted = TRUE
),

user_summary AS (
    SELECT
        user_pseudo_id,

        COUNT(DISTINCT session_id)                                              AS total_sessions,
        MIN(session_date)                                                       AS first_session_date,
        MAX(session_date)                                                       AS last_session_date,
        DATE_DIFF(MAX(session_date), MIN(session_date), DAY)                    AS days_active,
        AVG(page_views)                                                         AS avg_page_views,
        AVG(session_duration_seconds)                                           AS avg_session_duration_s,

        COUNT(DISTINCT CASE WHEN converted THEN session_id END)                 AS total_orders,
        SUM(session_revenue)                                                    AS total_revenue,
        AVG(CASE WHEN converted THEN session_revenue END)                       AS avg_order_value,
        MIN(CASE WHEN converted THEN session_date END)                          AS first_order_date,
        MAX(CASE WHEN converted THEN session_date END)                          AS last_order_date,

        MAX(device_category)                                                    AS primary_device,
        MAX(traffic_source)                                                     AS acquisition_source,
        MAX(traffic_medium)                                                     AS acquisition_medium,
        MAX(country)                                                            AS country,

        DATE_TRUNC(
            MIN(CASE WHEN converted THEN session_date END),
            MONTH
        )                                                                       AS first_purchase_cohort

    FROM sessions
    GROUP BY user_pseudo_id
)

SELECT
    *,
    DATE_DIFF(CURRENT_DATE(), last_order_date, DAY)     AS recency_days,
    CASE
        WHEN total_orders = 0 THEN 'non_purchaser'
        WHEN total_orders = 1 THEN 'one_time'
        WHEN total_orders BETWEEN 2 AND 4 THEN 'repeat'
        ELSE 'loyal'
    END                                                 AS purchase_tier
FROM user_summary
