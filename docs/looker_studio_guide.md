# Looker Studio Dashboard — Build Guide

This guide walks through building the 5-page executive dashboard connected live to the BigQuery mart tables.

**Prerequisites:** dbt models run successfully, mart tables exist in BigQuery under `ecom-analytics-504715.marts.*`

---

## Step 1 — Create a New Report

1. Go to [lookerstudio.google.com](https://lookerstudio.google.com)
2. Sign in with the same Google account as your GCP project
3. Click **"Blank Report"** (or **"+"** / **"Create"** → **"Report"**)
4. A data source dialog opens immediately

---

## Step 2 — Connect to BigQuery

1. In the data source dialog, click **"BigQuery"** (under Google Connectors)
2. Click **"Authorize"** if prompted
3. In the left panel: select **"My Projects"** → **"ecom-analytics-504715"**
4. Select dataset: **"marts"**
5. Select table: **"fct_sessions"**
6. Click **"Add"** → **"Add to Report"**

Repeat to add additional data sources (you'll need one per mart table):
- `fct_sessions` — funnel and conversion charts
- `fct_orders` — revenue trend and AOV
- `dim_users` — cohort and segment charts

To add more sources: **Resource** → **"Manage added data sources"** → **"Add a data source"**

---

## Step 3 — Set Up the Report Filter Bar

This filter bar will control all 5 pages.

1. Click **"Add a control"** in the toolbar → **"Date range control"**
2. Drag it to the top of the report header area
3. Set default: **Jan 1, 2021 – Dec 31, 2021**
4. Add a second control: **"Drop-down list"**
   - Data source: `fct_sessions`
   - Control field: `device_category`
   - Label: "Device"
5. Add a third: **"Drop-down list"**
   - Control field: `traffic_source`
   - Label: "Traffic Source"
6. Select all three controls → Right-click → **"Make report-level"** (so they apply across all pages)

---

## Step 4 — Page 1: Executive KPI Header

**Layout:** 5 scorecards in a horizontal row, then a revenue trend line below.

### Scorecards
For each scorecard: **Add a chart** → **"Scorecard"**

| Scorecard | Metric | Format |
|---|---|---|
| Total Revenue | SUM(session_revenue) from fct_sessions | Currency, $0 decimal |
| Conversion Rate | SUM(step_purchase) / SUM(step_session) | % with 2 decimals |
| Avg Order Value | SUM(session_revenue) / SUM(step_purchase) | Currency |
| Sessions | SUM(step_session) | Number, comma-separated |
| Repeat Rate | Count of users in dim_users where total_orders >= 2 / total users | % |

**Comparison period:** For each scorecard, enable "Comparison date range" → "Previous period" to show MoM change.

### Revenue Trend Line
1. **Add a chart** → **"Time series chart"**
2. Data source: `fct_orders`
3. Dimension: `order_date` (set granularity to **Day**)
4. Metric: SUM(`order_value`)
5. Style: smooth line, fill area below, hex color `#4F46E5` (indigo)

---

## Step 5 — Page 2: Funnel Analysis

1. Add a new page: click **"+"** next to page tab → Rename "Funnel"

### Funnel Bar Chart
1. **Add a chart** → **"Bar chart"**
2. Data source: `fct_sessions`
3. Dimension: Create a calculated field:
   ```
   CASE
     WHEN step_purchase = true THEN "5. Purchase"
     WHEN step_begin_checkout = true THEN "4. Checkout Started"
     WHEN step_add_to_cart = true THEN "3. Add to Cart"
     WHEN step_product_view = true THEN "2. Product View"
     ELSE "1. Session"
   END
   ```
4. Metric: `Record Count` (each row = one session)
5. Sort: Descending by metric
6. Style: Horizontal bars, color by dimension (automatically creates a waterfall-like look)

### Conversion by Device (Grouped Bar)
1. **Add a chart** → **"Bar chart"**
2. Dimension: `device_category`
3. Breakdown dimension: none
4. Metric 1: SUM(step_purchase) / SUM(step_session) — name this "Conversion Rate"
5. Style: Show data labels, format as percentage

---

## Step 6 — Page 3: Cohort Retention Heatmap

1. Add page → Rename "Retention"

Looker Studio doesn't have a native heatmap, so use a **Pivot Table with heatmap styling**:

1. **Add a chart** → **"Pivot table with heatmap"**
2. Data source: `fct_orders`
3. Row dimension: `order_month` (derived from order_date, set to Month)
4. Column dimension: Create a calculated field for months since first order (requires a self-join — use the `dim_users.first_purchase_cohort` field)
5. Metric: `Record count (distinct users)`
6. Style: Enable "Heatmap" → Color scale: white (low) to indigo `#4F46E5` (high)

**Alternative (easier):** Export the Python cohort retention DataFrame from `analysis/02_cohort_retention.ipynb` as a CSV, upload to Google Sheets, and connect Looker Studio to Google Sheets for this chart only.

---

## Step 7 — Page 4: RFM Segment Breakdown

1. Add page → Rename "Segments"

### Revenue by Segment (Donut Chart)
1. Data source: `dim_users`
2. **Add a chart** → **"Donut chart"**
3. Dimension: `purchase_tier` (or connect to RFM output if uploaded to BQ)
4. Metric: SUM(`total_revenue`)

### Segment Table
1. **Add a chart** → **"Table with bars"**
2. Dimensions: `purchase_tier`
3. Metrics: COUNT(user_pseudo_id), SUM(total_revenue), AVG(total_revenue), AVG(recency_days)
4. Enable in-cell bars for the revenue column
5. Sort: SUM(total_revenue) descending

---

## Step 8 — Page 5: Anomaly Detection Timeline

1. Add page → Rename "Anomalies"
2. Data source: `fct_sessions` aggregated to daily level

### Daily Conversion Rate Line
1. **Add a chart** → **"Time series"**
2. Dimension: `session_date`
3. Metric: SUM(step_purchase) / SUM(step_session) — name it "Daily Conversion Rate"
4. Add a second metric: a calculated field for the 14-day rolling average:
   ```
   -- Note: Looker Studio rolling window functions are limited.
   -- Simplest approach: add the rolling mean as a column in your BQ view.
   ```
5. Style: Primary metric as solid line (indigo), rolling mean as dashed line (gray)

**Tip:** For the rolling z-score and anomaly flags, create a BigQuery view that pre-computes them using SQL window functions, then connect Looker Studio to that view.

---

## Step 9 — Final Polish

1. **Theme:** File → **Report settings** → pick the **"Dark"** theme or customize:
   - Background: `#0F0F1A`
   - Text: `#F8F8F2`
   - Accent: `#4F46E5`
2. **Title bar:** Add a text box at the top of every page: "E-Commerce Growth Analytics | Google Merchandise Store | 2021"
3. **Navigation:** Add a text link on each page to the other pages (Looker Studio auto-creates tabs, but explicit nav improves UX)
4. **Share:** Click **"Share"** → **"Get link"** → set to **"Anyone with the link can view"** → copy link for your README
