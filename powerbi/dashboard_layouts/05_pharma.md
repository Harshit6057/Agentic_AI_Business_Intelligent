# Dashboard Page 5 — Pharmaceutical Analytics

**Workspace:** Pharma  
**Purpose:** Drug category demand, seasonal patterns, simulated financial performance.  
**Data sources:** REAL: salesdaily/monthly/weekly. SIMULATED: pricing, inventory, expiry.

---

## Layout

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Pharmaceutical Analytics   [Date slicer] [ATC code multi-select]             │
├──────────────────────────────────────────────────────────────────────────────│
│ KPI Row:                                                                      │
│  Total Units [R] │ Best Category [R] │ [SIM]Revenue EUR │ [SIM]Gross Margin% │
│  127,595        │   N02BE (Parac.)  │   EUR 147,085    │       57.1%        │
├─────────────────────────────────────┬────────────────────────────────────────│
│ Monthly Volume by ATC Code          │ Volume Share by Category (Donut)       │
│ Area/Stacked Bar Chart [REAL]       │ 8 segments, colour per ATC code [REAL]  │
│ X: year_month                       │ N02BE dominates (~49%)                  │
│ Y: quantity_sold_units              │                                        │
│ Legend: atc_code                    │                                        │
├─────────────────────────────────────┴────────────────────────────────────────│
│ Seasonal Pattern (Avg units by Month)         │ Weekday Demand Heatmap       │
│ Line/Bar chart [REAL]                         │ Grid: month vs weekday       │
│ X: month_number (1-12)                        │ Colour: avg demand intensity │
│ Y: avg_daily_units                            │ REAL data                   │
│ One line per ATC code                         │                              │
├───────────────────────────────────────────────┴──────────────────────────────│
│ [SIM] Revenue & Margin by ATC Code (Table)                                   │
│ ATC │ Units │ Sim Rev EUR │ Sim Margin% │ MoM% │ YoY%                       │
│ All rows labelled SIMULATED                                                   │
│ Tooltip: "Unit prices are synthetic estimates for demonstration"              │
└──────────────────────────────────────────────────────────────────────────────┘
```

## ATC Code Colour Scheme

| ATC Code | Colour | Drug Class |
|---|---|---|
| M01AB | #1F4E79 | Diclofenac |
| M01AE | #2E75B6 | Ibuprofen |
| N02BA | #4472C4 | Aspirin |
| N02BE | #ED7D31 | Paracetamol (highest volume) |
| N05B  | #FFC000 | Anxiolytics |
| N05C  | #FF0000 | Hypnotics |
| R03   | #70AD47 | Respiratory |
| R06   | #A9D18E | Antihistamines |

## Key Business Insights to Highlight

1. **N02BE (Paracetamol) dominates** — accounts for ~49% of all units sold. Flag with annotation on donut.
2. **January has highest demand** — seasonal peak across most categories. Add reference line on seasonal chart.
3. **Saturday peaks** — highest demand weekday across categories. Visible in weekday heatmap.
4. **N05C (Hypnotics) is lowest volume** — may warrant inventory de-prioritisation or reorder policy review.

## Year-over-Year Availability
- Dataset covers January 2014 → October 2019 (5+ years)
- YoY comparison available for all full calendar years (2015-2019)
- Partial year 2019 (Jan–Oct only): add footnote to YoY charts

## Drill-Down
- Monthly chart → daily (using pharma.daily_sales if loaded)
- Category → no sub-category level available (ATC codes are the finest granularity in this dataset)
