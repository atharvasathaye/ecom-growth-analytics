# Looker Studio dashboard

[Open the dashboard](https://lookerstudio.google.com/reporting/93966a20-8996-4136-b6af-3db1207c504d)

Five pages, all reading the dbt mart tables in BigQuery. A date range and two drop-downs (device category, traffic source) sit in the header and apply to every page. The default range is calendar 2021.

| Page | Source table | What it shows |
|---|---|---|
| KPIs | `fct_sessions`, `fct_orders`, `dim_users` | Revenue, conversion rate, average order value, sessions and repeat rate, each against the previous period, plus daily revenue |
| Funnel | `fct_sessions` | Sessions reaching each step (session, product view, add to cart, checkout, purchase) and conversion by device |
| Retention | `fct_orders`, `dim_users` | Monthly cohort retention as a heatmap pivot |
| Segments | `dim_users` | Revenue and customer counts by purchase tier |
| Anomalies | `fct_sessions` | Daily conversion rate against its 14-day rolling mean |

## Metric definitions

| Metric | Formula |
|---|---|
| Conversion rate | `SUM(step_purchase) / SUM(step_session)` |
| Average order value | `SUM(session_revenue) / SUM(step_purchase)` |
| Repeat rate | users in `dim_users` with `total_orders >= 2`, over all users |

The funnel step for a session is its furthest step reached, so a session that purchased counts once, under Purchase.

Looker Studio has no rolling-window function, so the 14-day mean and the anomaly flags are easiest to compute in a BigQuery view and chart from there. The cohort heatmap needs months since first order; the simplest route is the cohort table from `analysis/02_cohort_retention.ipynb`.
