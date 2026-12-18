-- Checkout completion (purchase among sessions that began checkout), by device.
SELECT
    device_category,
    COUNTIF(step_begin_checkout)                                         AS checkout_sessions,
    COUNTIF(step_begin_checkout AND step_purchase)                       AS completed_checkouts,
    ROUND(SAFE_DIVIDE(COUNTIF(step_begin_checkout AND step_purchase),
                      COUNTIF(step_begin_checkout)), 4)                  AS checkout_completion_rate
FROM {{ ref('fct_sessions') }}
GROUP BY device_category
ORDER BY checkout_sessions DESC
