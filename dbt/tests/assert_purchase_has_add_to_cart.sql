/*
  Singular test: assert that sessions with a purchase
  also have an add_to_cart event in the same session.

  Returns rows that violate this expectation (instrumentation gaps).
  Test passes if zero rows are returned.

  Note: In practice ~2% of purchase sessions lack add_to_cart.
  This test is set to WARN (not ERROR) in dbt_project.yml.
  Violations are logged, not failures — they represent accelerated
  checkout paths and gift card redemptions.
*/

{{ config(severity = 'warn') }}

SELECT
    session_id,
    user_pseudo_id,
    session_date,
    session_revenue,
    'purchase_without_add_to_cart' AS violation_type
FROM {{ ref('fct_sessions') }}
WHERE step_purchase = TRUE
  AND step_add_to_cart = FALSE
