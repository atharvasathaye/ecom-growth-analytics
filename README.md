# E-Commerce Growth Analytics

An end-to-end analytics pipeline that extracts Google Analytics 4 event data, builds a star schema, and runs statistical models to identify revenue loss.

## Context

This project analyzes real event-level e-commerce data from the Google Merchandise Store. It identifies where users drop off in the purchase funnel, segments them by retention behavior, and predicts which at-risk customers are most likely to respond to a campaign. It answers where revenue is lost and what to change first.

## Tech Stack

| Layer | Tools |
|---|---|
| Warehouse | Google BigQuery |
| Transformation | dbt Core |
| Analysis | Python, pandas, scipy, scikit-learn |

## Architecture

- **BigQuery**: Selected because the GA4 dataset is already hosted natively in BigQuery.
- **dbt**: Flattens nested JSON arrays and builds a star schema to make downstream querying simple and reproducible.
- **Python**: Handles statistical tests and machine learning models because SQL lacks native libraries for gradient boosting and hypothesis testing.

## Project Structure

```text
ecom-growth-analytics/
├── dbt/
│   ├── models/
│   │   ├── staging/        # Flattens nested GA4 JSON arrays into flat tables
│   │   ├── intermediate/   # Calculates session durations and funnel step flags
│   │   └── marts/          # Fact and dimension tables for end-user querying
│   └── tests/              # Validates unique constraints and non-null values
├── src/
│   ├── bq_client.py        # Manages BigQuery authentication and query execution
│   ├── funnel.py           # Calculates funnel conversion rates between steps
│   ├── cohort.py           # Groups users by first-visit month to track retention
│   ├── rfm.py              # Segments users by recency, frequency, and monetary value
│   ├── stats.py            # Runs A/B test simulations and difference-in-differences tests
│   └── model.py            # Trains gradient boosting classifier for churn prediction
├── analysis/               # Jupyter notebooks for interactive analysis
└── docs/                   # Documentation and executive summary
```

## Setup

Run these exact commands in Windows PowerShell. Ensure you have saved your BigQuery service account key to `C:\Users\[username]\credentials\bq-key.json` before starting.

```powershell
# Clone the repository
git clone https://github.com/yourusername/ecom-growth-analytics.git
cd ecom-growth-analytics

# Set environment variables
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\Users\$env:USERNAME\credentials\bq-key.json"
$env:GCP_PROJECT="ecom-analytics-504715"

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install Python dependencies
pip install -r requirements.txt
```

## How to Run

Execute the data pipeline first, then open the notebooks.

```powershell
# Run the dbt pipeline
cd dbt
dbt deps
dbt run
dbt test

# Start the Jupyter environment
cd ..
jupyter lab
```

Run the notebooks in the `analysis/` folder in numerical order. Start with data quality checks and end with the propensity model.

## Key Findings

- Mobile checkout completion is 11.4 percentage points below desktop. Fixing this is worth an estimated $105K per month.
- A layout change in March caused a 3.5 percentage point drop in mobile conversions, costing $24K per month.
- 81.9% of first-time buyers never return. Users acquired via email have a 26.3% retention rate, an 8 percentage point advantage over the baseline.
- At-Risk and Hibernating segments represent $83K in annual revenue.
- The propensity model identifies 214 of 581 At-Risk users as ready for targeted email campaigns, estimating an ROI of 13 to 1.

## Limitations

- The raw GA4 data is obfuscated. The revenue values are proportional but do not represent actual Google Merchandise Store dollars.
- The A/B test is simulated. The difference-in-differences analysis relies on parallel trends, which we tested but cannot definitively prove without a true randomized control trial.
- The lifetime value model ignores discount rates and marginal costs. It exists to prioritize segments, not to act as a strict financial forecast.
- The propensity model was trained on only 12 months of data, so it misses annual seasonality trends.

## Author

Data Analytics Developer
