// =============================================================================
// BizIntel AI — Power Query M Transformations
// File: powerbi/power_query_transforms.m
// Apply these in Power BI Desktop → Home → Transform Data → Advanced Editor
// =============================================================================


// ─── 1. fact_order_items transformation ──────────────────────────────────────
// Use this when connecting to PostgreSQL analytics.fact_order_items view.

let
    Source = PostgreSQL.Database("localhost", "bizintel",
                                  [Schema="analytics", Query=
"SELECT * FROM analytics.fact_order_items"]),

    // Parse date columns
    #"Parse order_date" = Table.TransformColumnTypes(Source,{
        {"order_date",       type date},
        {"order_month",      type date},
        {"delivered_date",   type date},
        {"estimated_delivery_date", type date}
    }),

    // Add month label for charts
    #"Add month_label" = Table.AddColumn(
        #"Parse order_date", "month_label",
        each Text.From([order_year]) & "-"
             & Text.PadStart(Text.From([order_month_num]), 2, "0"),
        type text
    ),

    // Add data type label for conditional formatting
    #"Add data_type_label" = Table.AddColumn(
        #"Add month_label", "metric_label",
        each if [cost_is_synthetic] = true
             then "SIMULATED cost — not actual financial data"
             else "REAL",
        type text
    ),

    // Rename columns to business-friendly labels
    #"Rename columns" = Table.RenameColumns(
        #"Add data_type_label", {
            {"item_price_brl",             "Item Price (BRL)"},
            {"freight_value_brl",          "Freight (BRL)"},
            {"total_gmv_brl",              "Total GMV (BRL)"},
            {"simulated_unit_cost_brl",    "[SIM] Unit Cost (BRL)"},
            {"simulated_gross_profit_brl", "[SIM] Gross Profit (BRL)"},
            {"simulated_gross_margin_pct", "[SIM] Gross Margin %"},
            {"simulated_discount_pct",     "[SIM] Discount %"},
            {"delivery_delay_days",        "Delivery Delay (days)"},
            {"is_on_time",                 "On Time"}
        }
    )
in
    #"Rename columns"


// ─── 2. fact_pharma_sales transformation ─────────────────────────────────────

let
    Source = PostgreSQL.Database("localhost", "bizintel",
                                  [Schema="analytics", Query=
"SELECT * FROM analytics.fact_pharma_sales"]),

    #"Parse dates" = Table.TransformColumnTypes(Source, {
        {"sale_month",  type date},
        {"sale_quarter",type date}
    }),

    #"Add year_month" = Table.AddColumn(
        #"Parse dates", "year_month",
        each Text.From([sale_year]) & "-"
             & Text.PadStart(Text.From([sale_month_num]), 2, "0"),
        type text
    ),

    #"Rename columns" = Table.RenameColumns(
        #"Add year_month", {
            {"quantity_sold_units",           "Units Sold (Real)"},
            {"simulated_revenue_eur",         "[SIM] Revenue (EUR)"},
            {"simulated_cogs_eur",            "[SIM] COGS (EUR)"},
            {"simulated_gross_profit_eur",    "[SIM] Gross Profit (EUR)"},
            {"simulated_margin_pct",          "[SIM] Gross Margin %"},
            {"simulated_avg_monthly_stock",   "[SIM] Avg Monthly Stock"}
        }
    )
in
    #"Rename columns"


// ─── 3. dim_date transformation ──────────────────────────────────────────────

let
    Source = PostgreSQL.Database("localhost", "bizintel",
                                  [Schema="analytics", Query=
"SELECT date_key, year, quarter, month, month_name, week_of_year,
 day_of_week, weekday_name, is_weekend, month_start
 FROM analytics.dim_date
 WHERE date_key BETWEEN '2014-01-01' AND '2026-12-31'"]),

    #"Parse date_key" = Table.TransformColumnTypes(Source, {
        {"date_key",    type date},
        {"month_start", type date}
    }),

    #"Add Quarter Label" = Table.AddColumn(
        #"Parse date_key", "quarter_label",
        each "Q" & Text.From([quarter]) & " " & Text.From([year]),
        type text
    )
in
    #"Add Quarter Label"


// ─── 4. Olist CSV import (Option B — no PostgreSQL) ───────────────────────────
// Use when importing directly from the CSV exports in data/reports/

let
    Source = Excel.Workbook(
        File.Contents("C:\...\data\reports\executive_20261224.xlsx"),
        null, true
    ),
    Sheet = Source{[Item="Executive KPIs", Kind="Sheet"]}[Data],
    #"Promoted Headers" = Table.PromoteHeaders(Sheet, [PromoteAllScalars=true]),
    #"Trimmed Columns" = Table.RemoveColumns(#"Promoted Headers",
        List.Select(Table.ColumnNames(#"Promoted Headers"),
                    each Text.StartsWith(_, "Column")))
in
    #"Trimmed Columns"


// ─── 5. RFM Segment CSV import ────────────────────────────────────────────────

let
    Source = Csv.Document(
        File.Contents("C:\...\data\reports\rfm_segments_20261224.csv"),
        [Delimiter=",", Columns=7, Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Set Types" = Table.TransformColumnTypes(#"Promoted Headers", {
        {"customer_count",      Int64.Type},
        {"pct_of_total",        type number},
        {"avg_recency_days",    type number},
        {"avg_frequency",       type number},
        {"avg_monetary_brl",    type number},
        {"total_monetary_brl",  type number}
    }),
    // Colour encoding for conditional formatting
    #"Add Segment Colour" = Table.AddColumn(
        #"Set Types", "segment_colour",
        each if [segment] = "Champions"           then "#1F4E79"  // dark blue
             else if [segment] = "Loyal"          then "#2E75B6"  // medium blue
             else if [segment] = "Potential Loyalist" then "#70AD47" // green
             else if [segment] = "New Customer"   then "#A9D18E"  // light green
             else if [segment] = "At Risk"        then "#FF9900"  // amber
             else if [segment] = "Cannot Lose"    then "#C00000"  // red
             else if [segment] = "Lost"           then "#595959"  // grey
             else "#BFBFBF",
        type text
    )
in
    #"Add Segment Colour"


// ─── 6. Pharma monthly CSV import ────────────────────────────────────────────

let
    Source = Csv.Document(
        File.Contents("C:\...\data\reports\pharma_monthly_20261224.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Parse year_month" = Table.AddColumn(
        #"Promoted Headers", "month_date",
        each Date.FromText([year_month] & "-01"),
        type date
    )
in
    #"Parse year_month"


// ─── 7. Category Revenue ABC enrichment ──────────────────────────────────────

let
    Source = Csv.Document(
        File.Contents("C:\...\data\reports\category_revenue_20261224.csv"),
        [Delimiter=",", Encoding=65001, QuoteStyle=QuoteStyle.None]
    ),
    #"Promoted Headers" = Table.PromoteHeaders(Source, [PromoteAllScalars=true]),
    #"Numeric types" = Table.TransformColumnTypes(#"Promoted Headers", {
        {"total_gmv_brl", type number},
        {"order_count",   Int64.Type},
        {"revenue_pct",   type number},
        {"cumulative_pct",type number}
    }),
    #"ABC colour" = Table.AddColumn(
        #"Numeric types", "abc_colour",
        each if [abc_class] = "A" then "#1F4E79"
             else if [abc_class] = "B" then "#2E75B6"
             else "#BDD7EE",
        type text
    )
in
    #"ABC colour"
