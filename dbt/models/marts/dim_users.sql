-- User dimension. One row per user_pseudo_id with lifetime metrics and cohort assignment.

SELECT
    {{ dbt_utils.generate_surrogate_key(['user_pseudo_id']) }} AS user_sk,
    user_pseudo_id,
    first_session_date,
    last_session_date,
    first_order_date,
    last_order_date,
    first_purchase_cohort,
    total_sessions,
    total_orders,
    total_revenue,
    avg_order_value,
    avg_page_views,
    avg_session_duration_s,
    days_active,
    recency_days,
    purchase_tier,
    primary_device,
    acquisition_source,
    acquisition_medium,
    country
FROM {{ ref('int_user_sessions') }}
