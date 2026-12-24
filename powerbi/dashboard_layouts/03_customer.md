# Dashboard Page 3 — Customer Analytics

**Workspace:** E-Commerce (Olist)  
**Purpose:** RFM segmentation, cohort retention, satisfaction metrics.

---

## Layout

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Customer Analytics  [Date slicer] [Segment dropdown]                         │
├─────────────────────────────────────────────────────────────────────────────  │
│ KPI Row:                                                                      │
│  Unique Customers │ Repeat Rate % │ Avg CLV BRL │ Churn Proxy % │ NPS Proxy │
│  93,358 [REAL]    │   3.0% [REAL] │ BRL 165 [E] │  58.9% [REAL] │  46.5[R]  │
├─────────────────────────────────────┬──────────────────────────────────────── │
│ RFM Segment Distribution (Bar/Pie)  │ Segment Details (Table)                │
│ segment vs customer_count           │ segment│count│avg_mon│churn_risk       │
│ Colour: Champions=navy, At Risk=red │ Sort by total_monetary_brl desc        │
│                                     │                                        │
├─────────────────────────────────────┴──────────────────────────────────────── │
│ Customer Cohort Retention Matrix (Matrix visual)                              │
│ Rows: cohort_month (first purchase)                                           │
│ Columns: months_since_first (0-12)                                            │
│ Values: retention_pct                                                         │
│ Conditional format: 100%=green gradient → 0%=white                           │
├─────────────────────────────────────┬──────────────────────────────────────── │
│ Review Score Distribution (Bar)     │ Monthly Satisfaction Trend             │
│ 1★ to 5★ vs count                  │ Line: avg review score over time       │
│ REAL data                           │ REAL data                              │
└─────────────────────────────────────────────────────────────────────────────  ┘
```

## Cohort Matrix Setup

1. Import `customer_cohort_data` from PostgreSQL view or build using DAX:
   - Row: `first_month` from first_purchase CTE (see SQL query Q5)
   - Column: `months_since_first` (0 to 12)
   - Value: `retention_pct`
2. Use **Matrix** visual with **Heatmap** conditional formatting

## Key Insight Notes for Tooltips
- **Olist repeat purchase rate is ~3%** — each order generates a new customer_id. This is a structural property of the marketplace model, not a data quality issue.
- **Churn proxy is ~59%** — customers inactive for 180+ days. This threshold is configurable.
- **NPS proxy ≈ 47** — calculated as % 5-star minus % 1&2-star reviews. Not a true NPS survey score.

## Filtering
- Segment slicer filters all visuals on this page
- Date slicer adjusts the customer population to those who ordered in the selected period
