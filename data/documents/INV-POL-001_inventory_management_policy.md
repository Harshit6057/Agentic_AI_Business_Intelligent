# Inventory Management Policy

**Document ID:** INV-POL-001  
**Version:** 2.1  
**Effective Date:** 2026-12-24  
**Applicable Workspace:** E-Commerce and Pharmaceutical  
**Owner:** Operations and Supply Chain Team

---

## 1. Business Objectives

- Maintain optimal stock levels to fulfil customer demand without excess capital tied up in inventory.
- Minimise stockout incidents that lead to lost sales and customer dissatisfaction.
- Reduce overstock situations that increase holding costs and, in pharma, expiry risk.
- Support accurate demand forecasting by maintaining reliable inventory records.

---

## 2. Key Definitions

| Term | Definition |
|------|-----------|
| Opening Stock | Quantity on hand at the beginning of a measurement period |
| Closing Stock | Opening Stock + Receipts − Sales − Wastage |
| Reorder Point (ROP) | Stock level that triggers a purchase order |
| Safety Stock | Buffer stock held to protect against demand variability |
| Days of Inventory (DOI) | Closing Stock ÷ Average Daily Sales |
| Inventory Turnover | Cost of Goods Sold ÷ Average Inventory Value |
| Stockout | Closing stock reaches zero before next replenishment |
| Overstock | Closing stock exceeds 90-day average demand |

---

## 3. Reorder Point Formula

```
Reorder Point = (Average Daily Demand × Lead Time in Days) + Safety Stock
Safety Stock  = Z × σ_demand × √(Lead Time)
```

Where:
- Z = service level factor (1.65 for 95% service level; 1.28 for 90%)
- σ_demand = standard deviation of daily demand over the last 90 days
- Lead Time = average supplier lead time in days

**Simplified formula used in this system (when σ is not available):**
```
Safety Stock  = Average Daily Demand × 7 days
Reorder Point = Average Daily Demand × Lead Time + Safety Stock
```

---

## 4. ABC Classification Thresholds

| Class | Cumulative Revenue Share | Review Frequency | Action |
|-------|--------------------------|-----------------|--------|
| A     | 0–80%                    | Weekly          | Tight control, frequent reorders |
| B     | 80–95%                   | Monthly         | Standard control |
| C     | 95–100%                  | Quarterly       | Minimal control, bulk orders |

---

## 5. Replenishment Rules

1. Orders must not be placed automatically. All purchase orders require manager approval.
2. Order quantity = (Forecasted Demand × Replenishment Cycle) − Available Stock + Safety Stock.
3. When multiple suppliers are available, select by lowest total landed cost unless lead time is critical.
4. Emergency orders (lead time < 3 days) require Finance Director approval above BRL 10,000.

---

## 6. E-Commerce Specific Rules

- Inventory is tracked at the product level (product_id), not SKU or batch level.
- Freight costs are excluded from inventory valuation in this system.
- Procurement cost is a **simulated estimate** (40–75% of average selling price by category).
- Inventory value = Closing Stock × Simulated Unit Cost.

---

## 7. Pharmaceutical Specific Rules

- All pharmaceutical inventory must use FEFO (First-Expiry, First-Out) rotation.
- Batches expiring within 90 days must be flagged for expedited sales or return to supplier.
- Expiry wastage is estimated at 0.5% of opening stock per day for simulation purposes.
- Physical count reconciliation must occur at least monthly.


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.