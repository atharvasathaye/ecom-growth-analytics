# dbt test inventory

- Run at: 2026-12-18 20:23 UTC
- Commit: 96ef717
- Python: 3.13.18

dbt version: 1.12.8

**Tests defined: 43**

| Test type | Count |
|---|---|
| not_null | 26 |
| unique | 8 |
| accepted_values | 6 |
| singular | 1 |
| relationships | 1 |
| expression_is_true | 1 |

| Model | Test | Column | Severity |
|---|---|---|---|
| (singular test) | singular | assert_purchase_has_add_to_cart | warn |
| dim_date | not_null | date_key | ERROR |
| dim_date | unique | date_key | ERROR |
| dim_products | not_null | item_id | ERROR |
| dim_products | not_null | product_sk | ERROR |
| dim_products | unique | product_sk | ERROR |
| dim_users | accepted_values | purchase_tier | ERROR |
| dim_users | not_null | user_pseudo_id | ERROR |
| dim_users | not_null | user_sk | ERROR |
| dim_users | unique | user_pseudo_id | ERROR |
| dim_users | unique | user_sk | ERROR |
| fct_events | not_null | event_name | ERROR |
| fct_events | not_null | event_sk | ERROR |
| fct_events | not_null | session_id | ERROR |
| fct_events | not_null | user_pseudo_id | ERROR |
| fct_events | unique | event_sk | ERROR |
| fct_orders | expression_is_true | order_value | ERROR |
| fct_orders | not_null | order_sk | ERROR |
| fct_orders | not_null | order_value | ERROR |
| fct_orders | not_null | transaction_id | ERROR |
| fct_orders | unique | order_sk | ERROR |
| fct_sessions | accepted_values | funnel_depth | ERROR |
| fct_sessions | not_null | funnel_depth | ERROR |
| fct_sessions | not_null | session_id | ERROR |
| fct_sessions | not_null | session_sk | ERROR |
| fct_sessions | not_null | user_pseudo_id | ERROR |
| fct_sessions | relationships | user_pseudo_id | ERROR |
| fct_sessions | unique | session_sk | ERROR |
| int_funnel_steps | accepted_values | funnel_depth | ERROR |
| int_funnel_steps | not_null | funnel_depth | ERROR |
| int_funnel_steps | not_null | session_id | ERROR |
| int_user_sessions | accepted_values | purchase_tier | ERROR |
| int_user_sessions | not_null | user_pseudo_id | ERROR |
| int_user_sessions | unique | user_pseudo_id | ERROR |
| stg_ga4_events | accepted_values | device_category | ERROR |
| stg_ga4_events | not_null | event_name | ERROR |
| stg_ga4_events | not_null | event_timestamp | ERROR |
| stg_ga4_events | not_null | session_id | ERROR |
| stg_ga4_events | not_null | user_pseudo_id | ERROR |
| stg_ga4_sessions | accepted_values | device_category | ERROR |
| stg_ga4_sessions | not_null | session_date | ERROR |
| stg_ga4_sessions | not_null | session_id | ERROR |
| stg_ga4_sessions | not_null | user_pseudo_id | ERROR |

This lists what is defined. Whether each test passes needs the warehouse run (validation/run_warehouse_checks.py).
