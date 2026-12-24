# BizIntel AI — Power BI Desktop Setup Guide

**Version:** 1.0  
**Applicable:** Power BI Desktop (June 2024+)  
**Data source:** PostgreSQL 15 or CSV exports from `data/reports/`  
**Disclaimer:** All "simulated" metrics use synthetic data generated for demonstration. Do not present them as actual business financial records.

---

## Prerequisites

1. **Power BI Desktop** installed (free from https://powerbi.microsoft.com/desktop/)
2. **PostgreSQL ODBC driver** (for live DB connection) OR use the pre-generated **Excel/CSV exports** in `data/reports/`
3. If using PostgreSQL: database running with schema DDL and data loaded (see `analytics/sql/01_schemas_and_tables.sql` and `scripts/ingest_data.py`)

---

## Option A — Connect to PostgreSQL (Live Data)

### Step 1: Install PostgreSQL Connector

1. Open Power BI Desktop
2. Go to **File → Options and settings → Options → Data Extensions**
3. If the native PostgreSQL connector is not listed, download the **Npgsql** driver: https://github.com/npgsql/npgsql/releases
4. Restart Power BI Desktop

### Step 2: Connect to Database

1. Click **Home → Get Data → PostgreSQL database**
2. Enter:
   - **Server:** `localhost` (or your PostgreSQL host)
   - **Database:** `bizintel`
3. Click **OK**
4. Choose **Database** authentication tab
5. Enter username: `bizintel_readonly` and its password (from `.env`)
6. Click **Connect**

### Step 3: Select Tables / Views

In the Navigator dialog, select the following from schema `analytics`:

| Table / View | Dashboard Use |
|---|---|
| `analytics.fact_order_items` | Sales, Customer, Inventory |
| `analytics.v_olist_monthly_kpis` | Sales, Executive |
| `analytics.v_olist_category_kpis` | Sales, Inventory |
| `analytics.fact_pharma_sales` | Pharma |
| `analytics.v_pharma_monthly_kpis` | Pharma, Executive |
| `analytics.dim_date` | All dashboards (date slicer) |
| `analytics.dim_product` | Product filters |
| `analytics.dim_drug` | Pharma filters |
| `synthetic.suppliers` | Supply Chain |
| `synthetic.purchase_orders` | Supply Chain |
| `synthetic.inventory_snapshots` | Inventory |

Click **Load** (or **Transform Data** to open Power Query).

---

## Option B — Import from Excel/CSV Exports (No PostgreSQL Required)

### Step 1: Run export script

```powershell
.\.venv\Scripts\python.exe scripts\generate_reports.py
```

This creates files in `data/reports/`:
- `executive_YYYYMMDD.xlsx`
- `sales_YYYYMMDD.xlsx`
- `customer_YYYYMMDD.xlsx`
- `inventory_ec_YYYYMMDD.xlsx`
- `inventory_ph_YYYYMMDD.xlsx`
- `pharma_YYYYMMDD.xlsx`
- `monthly_trend_YYYYMMDD.csv`
- `pharma_monthly_YYYYMMDD.csv`
- `rfm_segments_YYYYMMDD.csv`
- `category_revenue_YYYYMMDD.csv`

### Step 2: Import in Power BI

1. Click **Home → Get Data → Excel workbook** (or **Text/CSV**)
2. Navigate to `data/reports/` and select the files above
3. For each file, select the relevant sheet in Navigator
4. Click **Load**

---

## Step 3: Set Up Relationships (Model View)

Go to **Model** view in Power BI (the diagram icon on the left sidebar).

Create these relationships:

| From Table | From Column | To Table | To Column | Cardinality |
|---|---|---|---|---|
| fact_order_items | order_date | dim_date | date_key | Many-to-One |
| fact_order_items | product_id | dim_product | product_id | Many-to-One |
| fact_pharma_sales | sale_month | dim_date | month_start | Many-to-One |
| fact_pharma_sales | atc_code | dim_drug | atc_code | Many-to-One |

**Important:** Set all relationships to **Single** cross-filter direction to avoid incorrect aggregation across workspaces.

---

## Step 4: Apply Power Query Transformations

See `powerbi/power_query_transforms.m` for all M scripts.  
Key transformations:
- Add `is_simulated` boolean column to fact tables for conditional formatting
- Parse date columns as proper Date type
- Rename columns to business-friendly labels
- Create a combined `month_label` column: `Text.From([order_year]) & "-" & Text.PadStart(Text.From([order_month_num]),2,"0")`

---

## Step 5: Create Date Slicer

1. Add a **Slicer** visual to every report page
2. Set Field = `dim_date[date_key]`
3. Set slicer type = **Between** (from the slicer dropdown menu)
4. This creates the universal date range filter

---

## Dashboard Pages (5 Pages)

After importing data and setting up relationships, create five report pages:

### Page 1 — Executive Overview
See `powerbi/dashboard_layouts/01_executive.md`

### Page 2 — Sales & Profitability  
See `powerbi/dashboard_layouts/02_sales.md`

### Page 3 — Customer Analytics  
See `powerbi/dashboard_layouts/03_customer.md`

### Page 4 — Inventory & Supply Chain  
See `powerbi/dashboard_layouts/04_inventory_supply_chain.md`

### Page 5 — Pharmaceutical Analytics  
See `powerbi/dashboard_layouts/05_pharma.md`

---

## Step 6: Apply Conditional Formatting

For any visual showing "SIMULATED" metrics:
1. Select the visual → **Format → Conditional formatting**
2. Set background colour rule: `data_type = "SIMULATED"` → Amber (#FFF2CC)
3. This makes it visually clear which numbers are synthetic

---

## Saving and Publishing

- Save the file as `powerbi/bizintel_ai.pbix`
- To schedule refresh (if using PostgreSQL): configure Gateway connection in Power BI Service
- For offline use with CSV exports: re-run `scripts/generate_reports.py` and refresh the Power BI file

---

## Troubleshooting

| Problem | Solution |
|---|---|
| PostgreSQL connector not found | Install Npgsql driver and restart Power BI |
| Data not loading from views | Ensure schema DDL and ETL have been run |
| Relationship ambiguity error | Set cross-filter to Single on all relationships |
| Blank visuals for simulated data | Check that synthetic CSVs exist in `data/synthetic/` |
| Date slicer not responding | Verify `order_date` is Date type (not DateTime) in Power Query |
