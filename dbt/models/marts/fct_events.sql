-- Atomic event-grain fact. Surrogate key on (user, session, event_name, timestamp).

SELECT
    {{ dbt_utils.generate_surrogate_key(['user_pseudo_id', 'session_id', 'event_name', 'event_timestamp']) }} AS event_sk,

    e.user_pseudo_id,
    e.session_id,
    e.event_name,
    e.event_timestamp,
    e.event_date,

    e.device_category,
    e.country,
    e.traffic_source,
    e.traffic_medium,

    e.event_value,
    e.currency,
    e.transaction_id,
    e.page_location,
    e.page_title,
    e.engagement_time_msec,

    CASE WHEN e.event_name = 'purchase' THEN TRUE ELSE FALSE END     AS is_purchase,
    CASE WHEN e.event_name = 'add_to_cart' THEN TRUE ELSE FALSE END  AS is_add_to_cart,
    CASE WHEN e.event_name = 'page_view' THEN TRUE ELSE FALSE END    AS is_page_view

FROM {{ ref('stg_ga4_events') }} e
