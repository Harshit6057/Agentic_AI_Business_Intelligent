# Dashboard Page 2 — Sales & Profitability

**Workspace:** E-Commerce (Olist)  
**Purpose:** Revenue trends, category analysis, profitability breakdown.

---

## Layout

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Sales & Profitability  [Date slicer] [Category dropdown] [State dropdown]    │
├────────────────────────────────────────────────────────────────────────────── │
│ KPI Row:                                                                      │
│  Total GMV │ Total Orders │ AOV │ [SIM]Gross Profit │ [SIM]Gross Margin %    │
│  Items Sold│ Avg Items/Order │ [SIM]Total Discount │ [SIM]Avg Discount %     │
├──────────────────────────────────────────────┬────────────────────────────── │
│ Monthly Revenue & Margin Trend               │ Revenue by Category (Bar)     │
│ Dual-axis: GMV (bars) + Margin % (line)      │ Top 15 categories             │
│ X: month_label                               │ Colour by ABC class           │
│ Bar: Total GMV [REAL]                        │ Tooltip: sim_gross_profit_brl │
│ Line: [SIM] Gross Margin % (secondary axis)  │                               │
├──────────────────────────────────────────────┤                               │
│ MoM and YoY Growth Table                     │                               │
│ month_label | GMV | MoM% | YoY%             │                               │
│ Conditional format: green>0, red<0           │                               │
├──────────────────────────────────────────────┴────────────────────────────── │
│ Payment Type Breakdown (Donut)   │ Top 10 Products by GMV (Table)            │
│ payment_type, total payment_value│ product_id, category, GMV, order_count    │
└──────────────────────────────────────────────────────────────────────────────┘
```

## Visual Specifications

| Visual | Type | Key Measures | REAL/SIM |
|---|---|---|---|
| Monthly trend | Clustered Column + Line | GMV bars, Margin line | REAL + SIM |
| Category bar | Bar Chart | total_gmv_brl, abc_class fill | REAL |
| MoM/YoY table | Table | month_label, GMV, MoM%, YoY% | REAL |
| Payment donut | Donut Chart | payment_type, payment_value | REAL |
| Top products | Table | product_id, category_en, gmv | REAL |

## Drill-Down
- Category bar → product level (requires dim_product hierarchy: category_en → product_id)
- Monthly trend → weekly (requires fact_order_items grain)

## Conditional Formatting
- MoM% and YoY% columns: green if >0, red if <0, grey if blank
- Simulated measures: amber background
- ABC class badges: A=navy, B=blue, C=light blue
