# E-Commerce Growth Analytics

An end-to-end analytics pipeline that extracts Google Analytics 4 event data, builds a star schema, and applies statistical and machine learning models to identify revenue drop-off across the customer lifecycle.

[View Looker Studio Dashboard](https://lookerstudio.google.com/reporting/93966a20-8996-4136-b6af-3db1207c504d) | [Read Executive Memo](docs/executive_memo.md)

## Dashboard Previews

![Executive KPIs](docs/images/dashboard1.png)
![Funnel and Segments](docs/images/dashboard2.png)

## Business Problem

This project analyzes event-level e-commerce data from the Google Merchandise Store to move beyond basic vanity metrics. It identifies specific funnel drop-off points, models user retention through RFM segmentation, and quantifies lost revenue using statistical inference and machine learning.

## Technology Stack

| Component | Technology |
|---|---|
| Warehouse | Google BigQuery |
| Transformation | dbt Core |
| Visualization | Looker Studio |
| Analysis | Python, pandas, scikit-learn, SHAP |

## Architecture

* **BigQuery**: Hosts the raw GA4 obfuscated dataset natively as nested JSON arrays.
* **dbt**: A 3-layer architecture (Staging, Intermediate, Marts) flattens nested event parameters, cleans data, calculates funnel steps, and outputs a star schema.
* **Data Quality**: 43 dbt tests: not-null, unique, accepted-values, a relationship check, an order-value check, and a singular test that flags purchase sessions with no add_to_cart event (set to warn). The full list is in [validation/results/dbt_test_inventory.md](validation/results/dbt_test_inventory.md).
* **Looker Studio**: Connects to the marts tables to serve an interactive dashboard.

## Data Window

Google's public GA4 sample covers November 1, 2020 to January 31, 2021. `dbt_project.yml` selects 2021, so the models cover January 2021.

## Validated Results

Rerun on December 18, 2026 with `python validation/run_local_checks.py`. These need no warehouse login, and the output is saved in [validation/results](validation/results).

* **dbt tests**: 43 defined (26 not-null, 8 unique, 6 accepted-values, 1 relationship, 1 expression check, 1 singular), confirmed with `dbt parse`.
* **Unit tests**: 24 pytest tests for `src/` pass on synthetic data.
* **Experiment design**: Detecting a 3-point lift on a 29.8% mobile checkout completion baseline (alpha 0.05, power 0.80) takes 3,749 users per arm, or 35 days at 218 users per day.
* **Peeking simulation**: In 2,000 simulated A/A tests, a fixed-horizon test kept false positives at 5.0%. Stopping at the first significant daily look over 35 days raised them to 30.5%.

## Analysis Methods

* **Funnel and device analysis**: session funnel from product view to purchase, checkout completion by device, and revenue sizing per funnel step.
* **Retention**: monthly purchase cohorts and RFM segmentation.
* **Repeat-purchase model**: gradient boosting with SHAP feature importance.
* **Experimentation**: A/B test power analysis, a peeking simulation, and a difference-in-differences estimator.

The data figures (conversion rate, average order value, device gap, purchase sessions without add_to_cart, model ROC-AUC, revenue at risk) come from the BigQuery run. `python validation/run_warehouse_checks.py` rebuilds the models, runs all 43 tests, and saves the figures to `validation/results/`. See [validation/VALIDATION.md](validation/VALIDATION.md) for what was and wasn't reproduced.

## Project Structure

```text
ecom-growth-analytics/
├── dbt/
│   ├── models/
│   │   ├── staging/        # Flattens nested JSON arrays
│   │   ├── intermediate/   # Calculates session durations and funnel steps
│   │   └── marts/          # Fact and dimension tables
│   └── tests/              # Validates unique constraints
├── src/                    # Python scripts for statistical models
├── analysis/               # Jupyter notebooks for interactive analysis
├── validation/             # Rerun scripts and saved results
└── docs/                   # Documentation and case study
```

## Setup and Installation

The BigQuery service account key must be saved locally prior to execution.

### Mac / Linux
```bash
git clone https://github.com/atharvasathaye/ecom-growth-analytics.git
cd ecom-growth-analytics

python -m venv venv
source venv/bin/activate
pip install -r requirements.txt

export GOOGLE_APPLICATION_CREDENTIALS="/path/to/your/bq-key.json"
./setup.sh
```

### Windows (PowerShell)
```powershell
git clone https://github.com/atharvasathaye/ecom-growth-analytics.git
cd ecom-growth-analytics

python -m venv venv
.\venv\Scripts\Activate.ps1
pip install -r requirements.txt

$env:GOOGLE_APPLICATION_CREDENTIALS="C:\path\to\your\bq-key.json"
cd dbt
dbt deps
dbt run
dbt test
```

## Author

Atharva Sathaye
