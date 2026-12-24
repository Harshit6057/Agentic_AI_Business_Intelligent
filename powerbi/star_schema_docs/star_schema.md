# BizIntel AI — Star Schema Documentation

**Schema:** `analytics.*` in PostgreSQL  
**Purpose:** Analytics-ready reporting layer for Power BI and SQL queries.

---

## Schema Diagram

```
                        ┌─────────────────┐
                        │   dim_date      │
                        │─────────────────│
                        │ date_key (PK)   │
                        │ year            │
                        │ quarter         │
                        │ month           │
                        │ month_name      │
                        │ weekday_name    │
                        │ is_weekend      │
                        │ month_start     │
                        └────────┬────────┘
                                 │ M:1
              ┌──────────────────┼──────────────────┐
              │                  │                  │
   ┌──────────▼──────┐  ┌────────▼──────┐  ┌───────▼──────────┐
   │ dim_product     │  │ dim_customer  │  │ dim_seller       │
   │─────────────────│  │───────────────│  │──────────────────│
   │ product_id (PK) │  │customer_id PK │  │ seller_id (PK)   │
   │ category_en     │  │customer_uid   │  │ seller_city      │
   │ [sim]unit_cost  │  │ city, state   │  │ seller_state     │
   └──────────┬──────┘  └───────┬───────┘  └───────┬──────────┘
              │                 │                   │
              └────────────────►◄───────────────────┘
                                │ 1:M
                   ┌────────────▼─────────────────┐
                   │   fact_order_items (VIEW)     │
                   │───────────────────────────────│
                   │ order_id, order_item_id       │
                   │ product_id (FK)               │
                   │ customer_id (FK)              │
                   │ seller_id (FK)                │
                   │ order_date (FK → dim_date)    │
                   │ ── REAL metrics ──            │
                   │ item_price_brl                │
                   │ freight_value_brl             │
                   │ total_gmv_brl                 │
                   │ delivery_delay_days           │
                   │ is_on_time                    │
                   │ ── SIMULATED metrics ──       │
                   │ simulated_unit_cost_brl       │
                   │ simulated_gross_profit_brl    │
                   │ simulated_gross_margin_pct    │
                   │ simulated_discount_pct        │
                   └───────────────────────────────┘

                   ┌──────────────────────────────┐
                   │ dim_drug                     │
                   │──────────────────────────────│
                   │ atc_code (PK)                │
                   │ atc_name                     │
                   │ [sim] unit_cost_eur          │
                   │ [sim] unit_price_eur         │
                   └────────────┬─────────────────┘
                                │ 1:M
                   ┌────────────▼─────────────────┐
                   │   fact_pharma_sales (VIEW)   │
                   │──────────────────────────────│
                   │ sale_month (FK → dim_date)   │
                   │ atc_code (FK → dim_drug)     │
                   │ ── REAL metrics ──           │
                   │ quantity_sold_units          │
                   │ ── SIMULATED metrics ──      │
                   │ simulated_revenue_eur        │
                   │ simulated_gross_profit_eur   │
                   │ simulated_avg_monthly_stock  │
                   │ simulated_volume_target      │
                   └──────────────────────────────┘
```

---

## Fact Table Grain

| Fact Table | Grain | Rows | Workspace |
|---|---|---|---|
| `fact_order_items` | One row per order item (delivered) | ~96K items | E-Commerce |
| `fact_pharma_sales` | One row per month per ATC code | 560 rows | Pharma |

---

## Dimension Tables

| Dimension | Grain | Key | Used By |
|---|---|---|---|
| `dim_date` | One row per calendar day (2013–2026) | `date_key` | Both fact tables |
| `dim_product` | One row per product | `product_id` | fact_order_items |
| `dim_customer` | One row per customer_id | `customer_id` | fact_order_items |
| `dim_seller` | One row per seller | `seller_id` | fact_order_items |
| `dim_drug` | One row per ATC code (8 rows) | `atc_code` | fact_pharma_sales |

---

## Aggregation Levels

Do not SUM `payment_value` directly against `fact_order_items` without first aggregating at order level — an order can have multiple payments (installments, mixed methods). Use:

```sql
-- Correct: aggregate payments to order level first
SELECT SUM(order_total) FROM (
    SELECT order_id, SUM(payment_value) AS order_total
    FROM ecommerce.order_payments
    GROUP BY order_id
) sub
```

---

## Real vs Simulated Column Naming Convention

| Column Prefix | Meaning |
|---|---|
| (no prefix) | Real data from source CSV |
| `simulated_` | Computed from synthetic cost/price data |
| `[sim]` in dim tables | Joined from synthetic schema |

All simulated columns are `NULL` until synthetic data is loaded.

---

## Power BI Relationships Summary

```
fact_order_items[order_date]  → dim_date[date_key]        (Many-to-One)
fact_order_items[product_id]  → dim_product[product_id]   (Many-to-One)
fact_order_items[customer_id] → dim_customer[customer_id] (Many-to-One)
fact_order_items[seller_id]   → dim_seller[seller_id]     (Many-to-One)
fact_pharma_sales[sale_month] → dim_date[month_start]     (Many-to-One)
fact_pharma_sales[atc_code]   → dim_drug[atc_code]        (Many-to-One)
```

All cross-filter direction: **Single** (from fact to dimension only).
