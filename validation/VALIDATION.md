# Validation, December 18, 2026

This rerun checked every figure the README stated, using only what is in this repository.

## What was rerun

| Check | How | Result |
|---|---|---|
| dbt tests defined | `dbt parse`, then the manifest | 43 (42 schema tests, 1 singular test) |
| Python unit tests | `pytest tests` | 24 passed |
| A/B test sample size | `src.experiment.power_analysis` | 3,749 users per arm, 35 days at 218 users per day |
| Peeking false positive rate | `src.experiment.simulate_peeking_bias`, 2,000 runs, seed 0 | 5.0% fixed horizon, 14.3% with 4 looks, 30.5% with daily looks |

Output files: [dbt_test_inventory.md](results/dbt_test_inventory.md), [pytest.txt](results/pytest.txt), [experiment_checks.md](results/experiment_checks.md).

Run them again with `python validation/run_local_checks.py`.

## What needs the BigQuery rerun

These figures depend on the warehouse tables. No query output was saved with them, and every BigQuery cell in the notebooks is commented out, so they could not be traced to a run.

| Figure (README or memo before this change) | Status |
|---|---|
| 847 purchase sessions without add_to_cart | Not reproduced. `run_warehouse_checks.py` reports the count (dbt build summary and `03_purchase_without_add_to_cart`). |
| 2.63% session-to-purchase conversion | Not reproduced. Recomputed by `02_funnel`. |
| 19,933 sessions reaching checkout "annually" | Not reproduced. The models cover January 2021 only (see Data window), so an annual figure doesn't follow from this data. |
| $42.10 average order value | Not reproduced. Recomputed by `04_orders_aov`. |
| Mobile 29.8% vs desktop 41.2% checkout completion (11.4 points) | Not reproduced. Recomputed by `05_checkout_completion_by_device`. |
| $8,400 per 1-point checkout improvement | Arithmetic is consistent with the inputs (199 × $42.10), but the inputs are not reproduced. |
| ROC-AUC 0.784, $83K at-risk revenue, 1,785 at-risk customers, 214 targets | Not reproduced. Needs the marts plus notebooks 03 and 06. |
| 81.9% one-time buyers, 18.1% M+1 retention, 26.3% email retention | Not reproduced. Needs the marts plus notebook 02. |

## Claims that don't match the code or data

| Claim | Finding |
|---|---|
| 37 automated dbt tests | 43 are defined. |
| Peeking inflates false positives from 5% to 26.3% | The code gives 30.5% for daily looks over 35 days and 14.3% for the 4 looks the notebook uses. |
| 3,847 users per arm, 36-day runtime | `power_analysis` with the stated inputs gives 3,749 per arm and 35 days. |
| March 2021 layout change, DiD estimate of −3.5 points (95% CI −5.8 to −1.2) | Google's public sample ends January 31, 2021, so it has no March data. Notebook 05c reads `marts.fct_daily_conversion`, which no dbt model builds. The estimator itself (`diff_in_diff`) is covered by unit tests on synthetic data. |

## Data window

Google's [GA4 ecommerce sample documentation](https://developers.google.com/analytics/bigquery/web-ecommerce-demo-dataset) states the dataset covers November 1, 2020 to January 31, 2021. `dbt_project.yml` sets `start_date: '20210101'` and `end_date: '20211231'`, so the staging models read January 2021 only. `dim_date` still spans all of 2021.

## Environment for this rerun

- Python 3.13, dbt-core 1.12.8 with dbt-bigquery 1.12.5, parse only (no warehouse connection).
- dbt Hub was not reachable from the machine used, so `dbt_utils` 1.4.1 was installed from its GitHub tag for parsing. The test list does not depend on how the package is installed.
- No BigQuery login was available, so no model was built and no test was executed against data.

## Rerunning against BigQuery

With a working profile (see the README's Setup section):

```bash
python validation/run_warehouse_checks.py
```

It runs `dbt build` (all models and all 43 tests) and saves `dbt_build.txt`, `dbt_build_summary.md` and `warehouse_figures.md` to `validation/results/`.
