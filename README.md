# E-Commerce Growth Analytics

An end-to-end data pipeline and executive dashboard that extracts Google Analytics 4 event data, builds a Medallion architecture star schema, and visualizes revenue loss across the customer lifecycle.

### 📊 [View the Live Looker Studio Dashboard Here](https://datastudio.google.com/reporting/93966a20-8996-4136-b6af-3db1207c504d)

---

## 📸 Dashboard Previews

*(Note: To make these images appear on GitHub, save your screenshots as `dashboard1.png` and `dashboard2.png` inside the `docs/images/` folder and push them to your repository!)*

![Executive KPIs](docs/images/dashboard1.png)
![Funnel and Segments](docs/images/dashboard2.png)

## 🎯 The Business Problem

This project analyzes real event-level e-commerce data from the Google Merchandise Store. It identifies where users drop off in the purchase funnel, segments them by retention behavior, and visualizes exactly where revenue is lost.

## 🛠️ Tech Stack

| Layer | Tools |
|---|---|
| **Warehouse** | Google BigQuery |
| **Transformation** | dbt Core |
| **Visualization** | Looker Studio |
| **Analysis** | Python, pandas, scikit-learn |

## 🏗️ Architecture

- **BigQuery**: Acts as our data warehouse. The raw GA4 obfuscated dataset is hosted natively in BigQuery as nested JSON arrays.
- **dbt**: Our transformation engine. We use a Medallion architecture (Staging -> Intermediate -> Marts) to flatten nested event parameters, clean the data, calculate funnel steps, and build a highly performant star schema for dashboarding.
- **Looker Studio**: Connects live to the final `marts` tables in BigQuery to serve an interactive, 5-page executive dashboard.
- **Data Quality**: Enforced via 40+ automated dbt tests (uniqueness, null checks, accepted values, and custom business logic assertions).

## 📁 Project Structure

```text
ecom-growth-analytics/
├── dbt/
│   ├── models/
│   │   ├── staging/        # Flattens nested GA4 JSON arrays into flat tables
│   │   ├── intermediate/   # Calculates session durations and funnel step flags
│   │   └── marts/          # Fact and dimension tables for end-user querying
│   └── tests/              # Validates unique constraints and non-null values
├── src/                    # Python scripts for advanced statistical models
├── analysis/               # Jupyter notebooks for interactive analysis
└── docs/                   # Documentation and executive summary
```

## 🚀 How to Run Locally

Run these exact commands in Windows PowerShell. Ensure you have saved your BigQuery service account key to `C:\Users\[username]\credentials\bq-key.json` before starting.

```powershell
# Clone the repository
git clone https://github.com/yourusername/ecom-growth-analytics.git
cd ecom-growth-analytics

# Create and activate virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# Install dbt and Python dependencies
pip install -r requirements.txt

# Run the dbt pipeline
cd dbt
$env:GOOGLE_APPLICATION_CREDENTIALS="C:\Users\$env:USERNAME\credentials\bq-key.json"
dbt deps
dbt run
dbt test
```

## 📈 Key Findings

- **Top-of-Funnel Loss**: Out of 114,882 total sessions, a massive 98.9% of traffic falls into the `non_purchaser` segment. 
- **Revenue Concentration**: 100% of the $57k monthly revenue is driven by a fraction of a percent of overall traffic.
- **Checkout Abandonment**: The funnel chart shows significant drop-off between "Add to Cart" and "Checkout Started". Optimizing the cart page UX is the highest-ROI opportunity.
