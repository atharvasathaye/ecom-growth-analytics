-- Session funnel counts and session-to-purchase conversion.
SELECT
    COUNT(*)                                                AS sessions,
    COUNTIF(step_product_view)                              AS product_view_sessions,
    COUNTIF(step_add_to_cart)                               AS add_to_cart_sessions,
    COUNTIF(step_begin_checkout)                            AS checkout_sessions,
    COUNTIF(step_purchase)                                  AS purchase_sessions,
    ROUND(SAFE_DIVIDE(COUNTIF(step_purchase), COUNT(*)), 4) AS session_conversion_rate
FROM {{ ref('fct_sessions') }}
