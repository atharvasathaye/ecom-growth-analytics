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
* **Data Quality**: Validated via 37 automated dbt tests for uniqueness, null checks, and business logic assertions (e.g., catching an 847-session instrumentation gap where purchases occurred without an add_to_cart event).
* **Looker Studio**: Connects to the marts tables to serve an interactive dashboard.

## Key Technical Findings

Rather than just reporting top-level metrics, this project dives deep into the statistical drivers of revenue.

* **Funnel Conversion & Revenue Sizing**: The overall session-to-purchase conversion rate is 2.63%. With 19,933 sessions reaching checkout annually and a $42.10 Average Order Value, a 1 percentage point improvement in checkout completion yields approximately $8,400 in annualized revenue (199 additional purchases × $42.10).
* **Device Discrepancy**: Mobile checkout conversion underperforms desktop by 11.4 percentage points. 
* **Quasi-Experimentation (DiD)**: A Difference-in-Differences analysis on a layout change estimated a statistically significant −3.5pp drop in mobile checkout conversion (95% CI −5.8 to −1.2), controlling for desktop trends.
* **Experimentation Integrity**: An A/B testing simulation demonstrated how early stopping (peeking) inflates false positive rates from 5% to 26.3%, highlighting the need for rigorous fixed-horizon testing.
* **Predictive Churn Modeling**: A Gradient Boosting model predicts 90-day repeat purchases with a 0.784 ROC-AUC. SHAP feature importance analysis identified the specific drivers of retention, isolating an "At-Risk" segment representing $83K in annual revenue.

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
