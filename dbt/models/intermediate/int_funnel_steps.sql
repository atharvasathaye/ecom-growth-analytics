-- Session-grain funnel flags. Each session gets a boolean per funnel step and a depth score (0-4).

WITH sessions AS (
    SELECT * FROM {{ ref('stg_ga4_sessions') }}
)

SELECT
    user_pseudo_id,
    session_id,
    session_date,
    device_category,
    traffic_source,
    traffic_medium,
    country,
    is_new_user,
    session_duration_seconds,
    page_views,

    TRUE                                                AS step_session,
    viewed_product                                      AS step_product_view,
    added_to_cart                                       AS step_add_to_cart,
    started_checkout                                    AS step_begin_checkout,
    converted                                           AS step_purchase,

    session_revenue,
    transaction_id,

    CASE
        WHEN converted             THEN 4
        WHEN started_checkout      THEN 3
        WHEN added_to_cart         THEN 2
        WHEN viewed_product        THEN 1
        ELSE 0
    END AS funnel_depth,

    -- Flag: purchase with no add-to-cart (instrumentation gap)
    CASE
        WHEN converted AND NOT added_to_cart THEN TRUE
        ELSE FALSE
    END AS purchase_without_cart

FROM sessions
