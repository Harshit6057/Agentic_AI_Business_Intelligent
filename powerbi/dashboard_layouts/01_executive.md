# Dashboard Page 1 — Executive Overview

**Purpose:** Single-glance business health across both workspaces.  
**Audience:** Business leadership, non-technical stakeholders.  
**Refresh:** Monthly (or on demand from CSV exports).

---

## Layout (1280×720px canvas)

```
┌───────────────────────────────────────────────────────────────────────────┐
│  BizIntel AI — Executive Overview          [Date slicer: From → To]       │
├──────────┬──────────┬──────────┬──────────┬──────────┬────────────────────┤
│ Total GMV│ Orders   │   AOV    │ OTD Rate │ Review   │  NPS Proxy         │
│ BRL 15.4M│  96,478  │ BRL 159.8│  91.9%   │   4.09   │   +46.5            │
│ [REAL]   │ [REAL]   │ [REAL]   │ [REAL]   │ [REAL]   │ [REAL]             │
├──────────┴──────────┴──────────┴──────────┴──────────┴────────────────────┤
│  [SIM] Gross Profit │  [SIM] Gross Margin  │  [SIM] Avg Discount           │
│      BRL 5.8M       │        44.9%         │         2.5%                  │
│  ⚠ SIMULATED DATA   │  ⚠ SIMULATED DATA    │  ⚠ SIMULATED DATA            │
├─────────────────────────────────────────────────────────────────────────── │
│  Monthly GMV Trend (Line Chart — REAL)             │ Top 5 Categories      │
│  X: year_month  Y: Total GMV BRL                   │ (Horizontal Bar)      │
│  Secondary line: GMV 3M moving average             │ Category vs GMV BRL   │
│  Markers: anomalous months (Phase 4)               │ Coloured by ABC class  │
├────────────────────────────────────────────────────┤                       │
│  PHARMACEUTICAL SECTION                            │                       │
│  ┌────────────┬────────────┬────────────────────┐  │                       │
│  │Total Units │Best Cat    │ Sim Revenue EUR     │  │                       │
│  │ 127,595    │  N02BE     │   EUR 147,085       │  │                       │
│  │ [REAL]     │  [REAL]    │ ⚠ SIMULATED DATA    │  │                       │
│  └────────────┴────────────┴────────────────────┘  └───────────────────────┤
│  Pharma Monthly Volume (Area Chart — REAL)                                  │
│  X: year_month  Y: total_units  Split by: atc_code                          │
└─────────────────────────────────────────────────────────────────────────────┘
```

## Visual Specifications

| Visual | Type | Data Source | Fields | Note |
|---|---|---|---|---|
| Total GMV card | KPI Card | fact_order_items | [Total GMV BRL] | REAL |
| Total Orders card | KPI Card | fact_order_items | [Total Orders] | REAL |
| AOV card | KPI Card | fact_order_items | [AOV BRL] | REAL |
| OTD Rate card | KPI Card | fact_order_items | [OTD Rate %] | REAL |
| Avg Review card | KPI Card | order_reviews | avg review_score | REAL |
| NPS Proxy card | KPI Card | order_reviews | [NPS Proxy] | REAL |
| Sim Gross Profit card | KPI Card | fact_order_items | [Sim Gross Profit BRL] | ⚠ SIMULATED |
| Sim Gross Margin card | KPI Card | fact_order_items | [Sim Gross Margin %] | ⚠ SIMULATED |
| Monthly GMV line | Line Chart | v_olist_monthly_kpis | X=order_month, Y=total_gmv_brl | REAL |
| Top categories bar | Bar Chart | v_olist_category_kpis | category_en, total_gmv_brl | REAL |
| Pharma units card | KPI Card | v_pharma_monthly_kpis | [Ph Total Units] | REAL |
| Pharma area chart | Area Chart | fact_pharma_sales | sale_month, units_sold, atc_code | REAL |

## Filters / Slicers
- Date slicer on dim_date[date_key] (Between type)
- Workspace toggle: Page-level filter to switch between ecommerce and pharma cards

## Formatting Notes
- Simulated KPI cards: amber background (#FFF2CC), ⚠ prefix in title
- Real KPI cards: white background, no warning
- Add tooltip to all simulated cards: "This metric uses synthetic cost/price data generated for demonstration. It does not represent actual financial results."
- GMV line chart: add reference line at BRL 1M for scale context
