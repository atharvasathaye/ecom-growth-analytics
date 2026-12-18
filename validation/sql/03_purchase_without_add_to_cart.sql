-- The instrumentation gap the singular test flags: purchase sessions with no add_to_cart event.
SELECT
    COUNTIF(step_purchase AND NOT step_add_to_cart)                              AS purchase_sessions_without_add_to_cart,
    COUNTIF(step_purchase)                                                       AS purchase_sessions,
    ROUND(SAFE_DIVIDE(COUNTIF(step_purchase AND NOT step_add_to_cart),
                      COUNTIF(step_purchase)), 4)                                AS share_of_purchase_sessions
FROM {{ ref('fct_sessions') }}
