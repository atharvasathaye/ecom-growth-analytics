-- Session fact table with full funnel status, dimensions, and revenue.

SELECT
    {{ dbt_utils.generate_surrogate_key(['user_pseudo_id', 'session_id']) }} AS session_sk,

    f.user_pseudo_id,
    f.session_id,
    f.session_date,
    f.transaction_id,

    f.device_category,
    f.traffic_source,
    f.traffic_medium,
    f.country,
    f.is_new_user,

    f.step_session,
    f.step_product_view,
    f.step_add_to_cart,
    f.step_begin_checkout,
    f.step_purchase,
    f.funnel_depth,
    f.purchase_without_cart,

    f.page_views,
    f.session_duration_seconds,
    f.session_revenue

FROM {{ ref('int_funnel_steps') }} f
