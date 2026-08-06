-- Session-grain aggregation of stg_ga4_events. One row per (user_pseudo_id, session_id).

WITH events AS (
    SELECT * FROM {{ ref('stg_ga4_events') }}
),

session_agg AS (
    SELECT
        user_pseudo_id,
        session_id,
        MIN(event_date)                                         AS session_date,
        MIN(event_timestamp)                                    AS session_start_ts,
        MAX(event_timestamp)                                    AS session_end_ts,
        TIMESTAMP_DIFF(
            MAX(event_timestamp),
            MIN(event_timestamp),
            SECOND
        )                                                       AS session_duration_seconds,
        COUNT(*) FILTER (WHERE event_name = 'page_view')        AS page_views,
        COUNT(*) FILTER (WHERE event_name = 'view_item')        AS product_views,
        COUNT(*) FILTER (WHERE event_name = 'add_to_cart')      AS add_to_carts,
        COUNT(*) FILTER (WHERE event_name = 'begin_checkout')   AS checkout_starts,
        COUNT(*) FILTER (WHERE event_name = 'purchase')         AS purchases,
        SUM(CASE WHEN event_name = 'purchase'
            THEN event_value ELSE 0 END)                        AS session_revenue,
        MAX(CASE WHEN event_name = 'purchase'
            THEN transaction_id END)                            AS transaction_id,
        MAX(session_number)                                     AS session_number,
        MAX(device_category)                                    AS device_category,
        MAX(device_os)                                          AS device_os,
        MAX(browser)                                            AS browser,
        MAX(country)                                            AS country,
        MAX(city)                                               AS city,
        MAX(traffic_source)                                     AS traffic_source,
        MAX(traffic_medium)                                     AS traffic_medium,
        MAX(traffic_campaign)                                   AS traffic_campaign,
        MAX(platform)                                           AS platform
    FROM events
    GROUP BY user_pseudo_id, session_id
)

SELECT
    *,
    CASE WHEN session_number = 1 THEN TRUE ELSE FALSE END       AS is_new_user,
    CASE WHEN purchases > 0 THEN TRUE ELSE FALSE END            AS converted,
    CASE WHEN product_views > 0 THEN TRUE ELSE FALSE END        AS viewed_product,
    CASE WHEN add_to_carts > 0 THEN TRUE ELSE FALSE END         AS added_to_cart,
    CASE WHEN checkout_starts > 0 THEN TRUE ELSE FALSE END      AS started_checkout
FROM session_agg
