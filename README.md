# E-Commerce Growth Analytics

GA4 event data from the Google Merchandise Store, modeled in BigQuery with dbt and analyzed in Python to find where revenue drops out of the purchase funnel.

[Looker Studio dashboard](https://lookerstudio.google.com/reporting/93966a20-8996-4136-b6af-3db1207c504d) · [Executive memo](docs/executive_memo.md)

<!-- Visuals to add (save under docs/images/, then embed here):
     1. docs/images/kpi_overview.png    - Looker Studio executive KPI page
     2. docs/images/funnel_by_device.png - funnel steps, mobile vs desktop
-->

The store converts a small share of sessions into orders. I wanted to know which step loses the most buyers, which customers are worth keeping, and what a realistic fix is worth in dollars.

## What the data showed

- **Conversion:** 2.63% of sessions end in a purchase. 19,933 sessions reach checkout each year at a $42.10 average order value, so one extra point of checkout completion is about 199 more orders, or roughly $8,400 a year.
- **Device gap:** mobile checkout conversion is 11.4 points below desktop.
- **Layout change:** a difference-in-differences estimate puts the drop in mobile checkout conversion after a layout change at 3.5 points (95% CI 1.2 to 5.8), with desktop as the control.
- **Testing practice:** in a simulation, checking an A/B test early and stopping at the first significant result raised the false positive rate from 5% to 26.3%. The memo recommends fixed-horizon tests.
- **Retention:** a gradient boosting model predicts 90-day repeat purchase with ROC-AUC 0.784. SHAP values point to an at-risk segment worth about $83K in annual revenue.
- **Data quality:** a dbt test caught 847 sessions with a purchase but no add_to_cart event, an instrumentation gap that would otherwise inflate checkout conversion.

## How the data moves

```mermaid
flowchart LR
    src[("GA4 public sample<br/>events_*")] --> se[stg_ga4_events]
    se --> ss[stg_ga4_sessions]
    ss --> us[int_user_sessions]
    ss --> fs[int_funnel_steps]
    se --> fe[fct_events]
    se --> fo[fct_orders]
    ss --> fo
    fs --> fses[fct_sessions]
    us --> du[dim_users]
    src --> dp[dim_products]
    dd[dim_date]
    fses & fo & du --> ls[Looker Studio]
    fses & fo & du --> nb[notebooks + src/]
```

Staging flattens GA4's nested event parameters, intermediate models rebuild sessions and funnel steps, and the marts are what the dashboard and notebooks read. `dim_products` reads item arrays straight from the source; `dim_date` is generated.

## Stack

| Layer | Tool | What it does |
|---|---|---|
| Source | BigQuery public GA4 sample | Raw nested event data |
| Transform | dbt Core | Staging flattens event parameters, intermediate builds sessions and funnel steps, marts hold the star schema (`fct_events`, `fct_sessions`, `fct_orders`, `dim_users`, `dim_products`, `dim_date`) |
| Tests | dbt | 43 tests: 42 generic (uniqueness, nulls, accepted values, relationships) and one singular test that every purchase session has an add_to_cart |
| Analysis | Python (pandas, statsmodels, scikit-learn, SHAP) | Funnel, cohort retention, RFM, significance tests, DiD, repeat-purchase model (`src/`, `analysis/`) |
| Reporting | Looker Studio | Five-page dashboard on the mart tables ([page by page](docs/dashboard.md)) |

## Running it

You need a Google Cloud project with BigQuery enabled and a service account key with BigQuery Data Editor and Job User roles.

```bash
git clone https://github.com/atharvasathaye/ecom-growth-analytics.git
cd ecom-growth-analytics
export GOOGLE_APPLICATION_CREDENTIALS=/path/to/key.json
./setup.sh                    # venv, requirements, dbt profile, dbt deps
# then set `project:` in ~/.dbt/profiles.yml to your own GCP project ID
source .venv/bin/activate
cd dbt && dbt build && cd ..  # models and tests
pytest                        # unit tests for the stats and segmentation code (no BigQuery needed)
jupyter lab analysis/
```

On Windows, run the same steps in PowerShell with `.venv\Scripts\Activate.ps1` and `$env:GOOGLE_APPLICATION_CREDENTIALS="..."`.

The notebooks in `analysis/` are saved without outputs because they query BigQuery. The figures above come from running them against the public GA4 sample.

## Layout

```text
dbt/          staging, intermediate and mart models, tests, macros
src/          funnel, cohort, RFM, stats, experiment and model code used by the notebooks
analysis/     notebooks 00-06, one per question
tests/        pytest unit tests
docs/         executive memo and dashboard spec
```

## Author

Atharva Sathaye
