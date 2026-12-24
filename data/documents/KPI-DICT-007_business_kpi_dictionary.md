# Business KPI Dictionary

**Document ID:** KPI-DICT-007  
**Version:** 2.0  
**Effective Date:** 2026-12-24  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Sales KPIs

### 1.1 Gross Merchandise Value (GMV) — E-Commerce
- **Formula:** SUM(order_items.price + order_items.freight_value) for delivered orders
- **Source columns:** olist_order_items.price, olist_order_items.freight_value, olist_orders.order_status
- **Unit:** BRL
- **Note:** Includes freight paid by customer. Does not subtract seller commission or procurement cost.

### 1.2 Net Revenue — E-Commerce (Simulated)
- **Formula:** GMV − Simulated Discounts
- **Source columns:** GMV + synthetic.order_item_discounts.discount_brl
- **Data type:** SIMULATED — requires synthetic discount data
- **Unit:** BRL

### 1.3 Gross Profit (Simulated) — E-Commerce
- **Formula:** Net Revenue − COGS = SUM(price × (1 − discount_pct/100) − unit_cost)
- **Source columns:** order_items.price + synthetic product_costs.unit_cost_brl
- **Data type:** SIMULATED
- **Unit:** BRL

### 1.4 Gross Profit Margin (Simulated) — E-Commerce
- **Formula:** Gross Profit ÷ Net Revenue × 100
- **Data type:** SIMULATED
- **Unit:** %

### 1.5 Average Order Value (AOV)
- **Formula:** Total GMV ÷ Total Number of Delivered Orders
- **Source columns:** Derived from olist_order_items and olist_orders
- **Unit:** BRL per order

### 1.6 Sales Volume — Pharma
- **Formula:** SUM(quantity_sold) for a given ATC code and period
- **Source columns:** pharma.daily_sales.quantity_sold (or monthly/weekly)
- **Unit:** Packs (not currency — no price in source data)

### 1.7 Simulated Revenue — Pharma
- **Formula:** SUM(quantity_sold × unit_price_eur) per ATC code
- **Source columns:** pharma.daily_sales + synthetic.pharma_product_pricing.unit_price_eur
- **Data type:** SIMULATED
- **Unit:** EUR (fictional)

---

## 2. Customer KPIs

### 2.1 Total Unique Customers
- **Formula:** COUNT(DISTINCT customer_unique_id)
- **Note:** Use customer_unique_id, not customer_id. Each order creates a new customer_id.

### 2.2 Repeat Purchase Rate
- **Formula:** Customers with ≥ 2 orders ÷ Total unique customers × 100
- **Unit:** %

### 2.3 Customer Retention Rate
- **Formula:** (Customers at end of period who existed at start) ÷ Customers at start × 100
- **Unit:** %

### 2.4 Customer Churn Rate (Proxy)
- **Formula:** Customers with no order in 180 days ÷ Total active customers × 100
- **Unit:** %

### 2.5 Customer Lifetime Value (Historical)
- **Formula:** Total payment_value ÷ COUNT(DISTINCT customer_unique_id)
- **Unit:** BRL per customer

---

## 3. Operations KPIs

### 3.1 On-Time Delivery Rate
- **Formula:** Orders where order_delivered_customer_date ≤ order_estimated_delivery_date ÷ Total delivered orders × 100
- **Source columns:** olist_orders
- **Unit:** %

### 3.2 Average Delivery Delay
- **Formula:** MEAN(order_delivered_customer_date − order_estimated_delivery_date) for late orders
- **Unit:** Days

### 3.3 Order Cancellation Rate
- **Formula:** COUNT(order_status = 'canceled') ÷ COUNT(all orders) × 100
- **Unit:** %

### 3.4 Supplier On-Time Delivery Rate (Simulated)
- **Formula:** POs with actual_delivery ≤ expected_delivery ÷ Total POs × 100
- **Source columns:** synthetic.purchase_orders
- **Data type:** SIMULATED

---

## 4. Inventory KPIs

### 4.1 Inventory Turnover (Simulated)
- **Formula:** COGS ÷ Average Inventory Value
- **Data type:** SIMULATED

### 4.2 Days of Inventory (Simulated)
- **Formula:** 365 ÷ Inventory Turnover = Average Inventory Value ÷ (COGS ÷ 365)
- **Data type:** SIMULATED
- **Unit:** Days

### 4.3 Stockout Rate (Simulated)
- **Formula:** COUNT(days where closing_stock = 0) ÷ Total observation days × 100
- **Source columns:** synthetic.inventory.closing_stock
- **Data type:** SIMULATED — observed sales are NOT evidence of unconstrained demand
- **Unit:** %

### 4.4 Reorder Point (Simulated)
- **Formula:** Average Daily Demand × Lead Time + Safety Stock
- **Data type:** SIMULATED

---

## 5. Forecasting KPIs

### 5.1 Mean Absolute Error (MAE)
- **Formula:** MEAN(|Forecast − Actual|)

### 5.2 Root Mean Square Error (RMSE)
- **Formula:** SQRT(MEAN((Forecast − Actual)²))

### 5.3 Weighted Absolute Percentage Error (WAPE)
- **Formula:** SUM(|Forecast − Actual|) ÷ SUM(Actual) × 100

---

## 6. Data Source Labels

| Label | Meaning |
|-------|---------|
| REAL | Directly from Olist or Pharma source CSV |
| SIMULATED | Requires synthetic data; clearly labelled in all outputs |
| ESTIMATED | Computed from real data using assumptions (e.g., CLV) |


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.