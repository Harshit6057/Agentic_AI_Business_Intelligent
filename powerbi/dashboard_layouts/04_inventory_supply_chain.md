# Dashboard Page 4 — Inventory & Supply Chain

**Workspace:** Both (toggle between E-Commerce and Pharma)  
**Purpose:** Inventory health, stockout risk, supplier performance.  
**⚠ ALL INVENTORY AND SUPPLIER METRICS ARE SIMULATED.**

---

## Layout

```
┌──────────────────────────────────────────────────────────────────────────────┐
│ Inventory & Supply Chain  ⚠ SIMULATED DATA   [Workspace toggle] [Date]       │
├──────────────────────────────────────────────────────────────────────────────│
│ KPI Row (all SIMULATED):                                                      │
│  Portfolio Turnover │ Days of Inventory │ Overstock % │ Stockout Rate %      │
│  0.07x annualised  │  ~5,200 days      │   100%      │  0.3%                 │
│  (see note below)  │  (see note)       │             │                       │
├─────────────────────────────────────┬────────────────────────────────────────│
│ [SIMULATED] Inventory Value         │ [SIMULATED] Stockout Risk Table         │
│ Bar chart: product_id vs value_brl  │ product_id │ days_stock_zero │ risk   │
│ Top 20 by value                     │ Colour: red=HIGH, amber=MEDIUM         │
│                                     │                                        │
├─────────────────────────────────────┴────────────────────────────────────────│
│ [SIMULATED] Supplier Performance Table (Olist)                                │
│ Columns: supplier_name │ total_POs │ on_time_rate% │ avg_lead_days            │
│ Conditional: on_time<80% → red, >95% → green                                 │
├─────────────────────────────────────┬────────────────────────────────────────│
│ [REAL] Delivery by State (Map)      │ Pharma: Expiry Risk (Gantt-style table) │
│ Bubble size: order_count            │ atc_code │ batches │ near_expiry_qty    │
│ Colour: on_time_rate_pct            │ ⚠ All expiry dates are SIMULATED       │
└─────────────────────────────────────────────────────────────────────────────-┘
```

## Inventory Turnover Note

The annualised per-product inventory turnover is intentionally low (median ~0.034x) because:
- Initial stock set to 2–5× max daily demand (generous safety buffer in synthetic generator)
- Each observation row = one sale event (usually 1 unit)
- This demonstrates how generous safety stock reduces turnover, which is correct business logic

**Do not use the naive formula** (total COGS / avg per-row inventory value = 3022x).  
The correct formula is per-product annualised: `(product_COGS / avg_product_inv_value) / years`.

Add this note as a **Text Box** at the bottom of the inventory KPI section.

## Supply Chain Visuals

| Visual | Type | Table | Fields |
|---|---|---|---|
| Supplier performance | Table | synthetic.purchase_orders + suppliers | supplier_name, on_time_pct, avg_lead |
| Delivery map | Map | fact_order_items | seller_state, order_count, OTD rate |
| Delivery trend | Line | v_olist_monthly_kpis | order_month, on_time_rate_pct |
| Pharma expiry | Table | synthetic.pharma_batches | atc_code, expiry_date, qty |

## Filters
- Workspace toggle: Page-level filter, `domain = "ecommerce"` or `"pharma"`
- State slicer (ecommerce only)
- Date slicer on order/inventory date
