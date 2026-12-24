"""
BizIntel AI — Business Document Generator
Generates 10 fictional business policy and reference documents for the RAG knowledge base.

DISCLAIMER: All documents are entirely fictional, created for software demonstration
purposes only. They do not represent actual policies of Olist, any pharmaceutical
company, or any real organization.

Usage:
    .venv\Scripts\python.exe scripts\generate_business_documents.py
"""

from pathlib import Path
from datetime import date

ROOT    = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "data" / "documents"
OUT_DIR.mkdir(parents=True, exist_ok=True)

TODAY = str(date.today())

DISCLAIMER = (
    "\n\n---\n"
    "> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI "
    "software demonstration project. It does not represent the policies of any real company, "
    "pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures "
    "are illustrative examples designed to populate the RAG knowledge base.\n"
)

DOCS = {}

# ─────────────────────────────────────────────────────────────────────────────
# DOC 1 — Inventory Management Policy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["INV-POL-001_inventory_management_policy.md"] = f"""
# Inventory Management Policy

**Document ID:** INV-POL-001  
**Version:** 2.1  
**Effective Date:** {TODAY}  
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
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 2 — Procurement Policy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["PROC-POL-002_procurement_policy.md"] = f"""
# Procurement Policy

**Document ID:** PROC-POL-002  
**Version:** 1.4  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Business Objectives

- Source products at competitive prices while maintaining quality standards.
- Diversify the supplier base to reduce single-supplier dependency.
- Ensure timely deliveries by monitoring supplier lead times and on-time delivery rates.
- Maintain a full audit trail for all purchase orders.

---

## 2. Supplier Evaluation Criteria

| Criterion | Weight | Measurement |
|-----------|--------|-------------|
| Unit cost | 35%    | Average unit cost vs. market benchmark |
| On-time delivery | 30% | % of orders delivered on or before expected date |
| Lead time | 20%   | Average days from PO placement to delivery |
| Quality / return rate | 15% | % of received units returned or rejected |

**Composite Supplier Score** = Σ (Criterion Score × Weight)

A supplier scoring below 60 is placed on a Watch List. Below 50, the relationship is reviewed for termination.

---

## 3. Purchase Order Workflow

1. Inventory system generates a replenishment alert when stock ≤ Reorder Point.
2. Analyst reviews alert and selects supplier using evaluation scores.
3. Manager approves order. No PO is placed without approval.
4. PO is transmitted to supplier. Expected delivery date is recorded.
5. Goods Received Note (GRN) is raised on delivery. Quantity and quality are inspected.
6. Payment is processed according to agreed payment terms (Net 30, 45, or 60 days).

---

## 4. Approval Thresholds

| Order Value | Approver |
|-------------|----------|
| < BRL 5,000 (or EUR 1,000) | Team Lead |
| BRL 5,000–50,000 (or EUR 1,000–10,000) | Operations Manager |
| > BRL 50,000 (or EUR 10,000) | Finance Director |

---

## 5. Lead Time Benchmarks

| Domain | Acceptable Lead Time | Critical Threshold |
|--------|---------------------|--------------------|
| E-Commerce | 3–21 days | > 30 days triggers review |
| Pharmaceutical | 5–15 days | > 20 days triggers emergency protocol |

---

## 6. Simulated Data Reminder

All supplier lead times, unit costs, and purchase order values in this system are **simulated estimates**. They do not represent actual contracts or financial commitments.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 3 — Supplier Evaluation Policy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["SUPP-POL-003_supplier_evaluation_policy.md"] = f"""
# Supplier Evaluation and Performance Management Policy

**Document ID:** SUPP-POL-003  
**Version:** 1.2  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Purpose

Establish a consistent, evidence-based process for evaluating, selecting, and monitoring suppliers.

---

## 2. Evaluation Framework

### 2.1 Initial Qualification

Before onboarding a new supplier, the following must be verified:
- Business registration and tax compliance documentation.
- Product quality certification (ISO, GMP for pharma, ANVISA for Brazilian pharma products).
- Financial stability assessment (credit check, years in business).
- Sample product evaluation (pass/fail quality test).

### 2.2 Ongoing Performance Monitoring

Suppliers are scored quarterly using the following KPIs:

| KPI | Formula | Target |
|-----|---------|--------|
| On-Time Delivery Rate | Orders delivered on-time ÷ Total orders × 100 | ≥ 92% |
| Order Fill Rate | Quantity received ÷ Quantity ordered × 100 | ≥ 98% |
| Average Lead Time | Mean days from PO to delivery | ≤ 15 days (pharma), ≤ 21 days (e-com) |
| Return / Rejection Rate | Rejected units ÷ Total received units × 100 | ≤ 2% |
| Price Stability | Std deviation of unit price over trailing 12 months | ≤ 5% |

### 2.3 Composite Supplier Score

```
Score = (On-Time Rate × 0.30) + (Fill Rate × 0.25) + 
        (Lead Time Score × 0.20) + (Quality Score × 0.15) + 
        (Price Stability × 0.10)
```

Scores are normalised to 0–100. Suppliers with score < 60 are issued a formal improvement notice.

---

## 3. Preferred Supplier Designation

A supplier achieving a composite score ≥ 85 for three consecutive quarters is designated Preferred Supplier, eligible for:
- Extended payment terms (Net 60).
- Priority in new product onboarding.
- Joint demand planning meetings.

---

## 4. Supplier Disqualification Criteria

Immediate disqualification (without notice period) if:
- Product causes confirmed safety incident.
- Supplier is found to have misrepresented documentation.
- Three consecutive quarterly scores below 50.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 4 — Pharmaceutical Expiry Management Policy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["PHARM-POL-004_pharma_expiry_management_policy.md"] = f"""
# Pharmaceutical Expiry Management Policy

**Document ID:** PHARM-POL-004  
**Version:** 1.0  
**Effective Date:** {TODAY}  
**Applicable Workspace:** Pharmaceutical Only

---

## 1. Purpose

Prevent dispensing of expired pharmaceutical products, minimise expiry-related financial losses, and comply with fictional good distribution practice guidelines.

---

## 2. Definitions

| Term | Definition |
|------|-----------|
| Expiry Date | Date after which a product batch must not be dispensed |
| Short-Dated Stock | Products expiring within 90 days |
| Near-Expiry Alert | System flag raised 90 days before expiry |
| FEFO | First-Expiry, First-Out — oldest expiry batch dispensed first |
| Expiry Wastage | Financial value of products that expire without being sold |

---

## 3. FEFO Rotation Rule

All pharmaceutical dispensing must follow FEFO rotation:
1. Products are always sorted by expiry date, ascending.
2. The shortest-dated batch in stock is allocated to the next sale before longer-dated batches.
3. No sale is recorded from a batch if the expiry date has already passed.

---

## 4. Alert Thresholds and Actions

| Days to Expiry | Risk Level | Required Action |
|---------------|-----------|-----------------|
| 90–60 days | MEDIUM | Generate review report; consider promotional pricing |
| 60–30 days | HIGH | Escalate to manager; negotiate return to supplier |
| < 30 days | CRITICAL | Remove from active stock; arrange safe disposal |

---

## 5. Expiry Wastage KPI

```
Expiry Wastage Rate = Quantity Expired ÷ Total Quantity Received × 100
Expiry Wastage Value = Quantity Expired × Unit Cost
Target: Expiry Wastage Rate < 1.5% per month
```

---

## 6. Simulation Notes

In this system, expiry wastage is simulated at **0.5% of daily opening stock** per day. This is an illustrative assumption, not an observed rate. The actual wastage rate for a specific pharmacy would depend on demand variability, storage conditions, and procurement practices.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 5 — Pricing and Discount Policy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["PRICE-POL-005_pricing_and_discount_policy.md"] = f"""
# Pricing and Discount Policy

**Document ID:** PRICE-POL-005  
**Version:** 1.1  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Pricing Principles

1. **Cost-Plus Pricing (Pharmaceutical):** Selling price = Unit Cost × (1 + Target Margin). Target gross margin is 50–55% for pharmaceutical products.
2. **Market-Based Pricing (E-Commerce):** Selling price is set by marketplace dynamics. Procurement cost is estimated post-facto for profitability analysis.
3. **Minimum Acceptable Price:** No product may be sold below 110% of its simulated unit cost.

---

## 2. Discount Framework

| Discount Type | Maximum Allowed | Approval Required |
|--------------|-----------------|------------------|
| Promotional / Seasonal | 20% | Marketing Manager |
| Bulk Order (>50 units) | 15% | Sales Lead |
| Loyalty Customer | 10% | Automatic (if segment = Champion or Loyal) |
| Clearance / Near-Expiry | 30% | Operations Manager |
| Employee Purchase | 15% | HR Manager |

---

## 3. Discount Impact Analysis

```
Revenue After Discount  = Gross Revenue × (1 - Average Discount Rate)
Gross Profit (Simulated) = Revenue After Discount - Total Cost of Goods Sold
Gross Margin %           = Gross Profit ÷ Revenue After Discount × 100
```

---

## 4. Discount Guardrails

- No single discount may exceed 30% of the listed selling price.
- Stacked discounts (applying multiple discount types simultaneously) require Finance approval.
- Discounts applied in this system are **simulated estimates** for analytical demonstration purposes.
- In the Olist dataset, prices reflect actual market transactions; discounts are synthetic additions.

---

## 5. Price Elasticity Assumptions (What-If Analysis)

For what-if scenario modelling, the following default price elasticity coefficients are used:

| Category | Elasticity (ε) | Interpretation |
|----------|----------------|----------------|
| Health & Beauty | -1.2 | Moderately elastic |
| Electronics | -1.5 | Elastic |
| Food & Drinks | -0.8 | Inelastic |
| Pharmaceutical (OTC) | -0.6 | Inelastic |
| Fashion | -1.8 | Highly elastic |

```
% Change in Demand = ε × % Change in Price
New Revenue = (Original Price × (1 + ΔP%)) × (Original Volume × (1 + ε × ΔP%))
```

These are illustrative defaults. Real elasticity must be estimated from observed data.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 6 — Customer Retention Strategy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["CRM-STRAT-006_customer_retention_strategy.md"] = f"""
# Customer Retention Strategy

**Document ID:** CRM-STRAT-006  
**Version:** 1.0  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce

---

## 1. Business Objective

Increase customer repeat purchase rate from the current baseline through targeted engagement strategies based on RFM segmentation.

---

## 2. RFM Segmentation Model

Customers are scored on three dimensions using quintile scoring (1 = lowest, 5 = highest):

| Dimension | Definition | Scoring Direction |
|-----------|-----------|-----------------|
| Recency (R) | Days since last purchase (inverted) | 5 = most recent |
| Frequency (F) | Total number of orders | 5 = highest frequency |
| Monetary (M) | Total lifetime spend | 5 = highest spend |

**RFM Score** = concatenation of R, F, M scores (e.g., "555" = Champion).

---

## 3. Customer Segments and Actions

| Segment | RFM Pattern | % of Base (Estimated) | Retention Action |
|---------|-------------|----------------------|-----------------|
| Champions | R≥4, F≥4, M≥4 | ~10–15% | VIP program, exclusive offers |
| Loyal Customers | R≥3, F≥3 | ~15–20% | Loyalty points, upsell campaigns |
| Potential Loyalists | R≥4, F≤2 | ~10–12% | Welcome series, second-purchase incentive |
| New Customers | R=5, F=1 | ~8–12% | Onboarding email, 10% next-order coupon |
| At Risk | R≤2, F≥3 | ~8–10% | Re-engagement campaign, win-back offer |
| Cannot Lose | R≤2, F≥4, M≥4 | ~3–5% | Personal outreach, significant incentive |
| Lost | R=1, F≤2 | ~15–25% | Passive re-engagement or sunset |

---

## 4. Customer Lifetime Value (CLV) Estimation

```
Historical CLV  = Average Order Value × Purchase Frequency × Customer Lifetime (years)
Predicted CLV   = (Average Order Value × Purchase Frequency per year) ÷ Churn Rate
```

**Churn Rate Proxy:** % of customers with no purchase in the last 180 days.

---

## 5. Satisfaction KPIs

| KPI | Formula | Target |
|-----|---------|--------|
| Net Promoter Score Proxy | (% 5-star) - (% 1-star + % 2-star) | ≥ 50 |
| Average Review Score | Mean review_score (1–5) | ≥ 4.0 |
| Response Rate | Reviews with comment ÷ Total reviews | ≥ 25% |

---

## 6. Data Limitations

The Olist dataset does not contain customer names, emails, or contact information. Segmentation is based on transaction history only. Retention campaign implementation is not in scope for this analytics system.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 7 — Business KPI Dictionary
# ─────────────────────────────────────────────────────────────────────────────

DOCS["KPI-DICT-007_business_kpi_dictionary.md"] = f"""
# Business KPI Dictionary

**Document ID:** KPI-DICT-007  
**Version:** 2.0  
**Effective Date:** {TODAY}  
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
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 8 — Operational Standard Operating Procedures
# ─────────────────────────────────────────────────────────────────────────────

DOCS["OPS-SOP-008_operational_standard_operating_procedures.md"] = f"""
# Operational Standard Operating Procedures

**Document ID:** OPS-SOP-008  
**Version:** 1.3  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Daily Operational Checklist

### 1.1 Inventory Review (Daily)
- [ ] Check all products at or below Reorder Point.
- [ ] Review near-expiry alerts (pharma: 90-day threshold).
- [ ] Confirm all pending purchase orders and expected delivery dates.
- [ ] Reconcile any discrepancy between system stock and physical count.

### 1.2 Order Fulfilment Review (Daily)
- [ ] Review orders in "processing" status older than 24 hours.
- [ ] Escalate orders with no carrier scan within 48 hours of approval.
- [ ] Check delivery delay rate against 92% on-time target.

---

## 2. Weekly Operational Reports

| Report | Owner | Frequency |
|--------|-------|-----------|
| Inventory Position Report | Warehouse Manager | Weekly |
| Supplier Performance Scorecard | Procurement Lead | Weekly |
| Demand vs. Forecast Variance | Analytics Team | Weekly |
| Near-Expiry Report (Pharma) | Pharmacist / Ops Lead | Weekly |
| Revenue vs. Target Report | Business Analyst | Weekly |

---

## 3. Data Quality Procedures

1. **New Dataset Ingestion:**  
   - Validate schema against expected columns before loading.  
   - Check for duplicates using primary key fields.  
   - Run null-value report on critical fields (order_id, product_id, date columns).  
   - Log ingestion: file name, row count, timestamp, validation status.  
   - Do not overwrite production data without backup.

2. **Anomaly Detection Protocol:**  
   - Flagged records are marked as "investigation candidates," not confirmed errors.  
   - Analyst must verify flagged record against source data before action.  
   - Confirmed anomalies are documented in the anomaly log with resolution notes.

---

## 4. AI-Generated Output Review

1. All AI-generated reports must be reviewed by a human analyst before distribution.
2. Any numerical claim in an AI report must be traceable to a specific data query.
3. AI outputs labelled "SIMULATED" or "ESTIMATED" must not be presented as actual financial results.
4. The agent execution trace must be retained for 30 days for audit purposes.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 9 — Business Decision Support Guidelines
# ─────────────────────────────────────────────────────────────────────────────

DOCS["DECISION-GUIDE-009_business_decision_support_guidelines.md"] = f"""
# Business Decision Support Guidelines

**Document ID:** DECISION-GUIDE-009  
**Version:** 1.1  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Purpose

Provide a structured framework for using the BizIntel AI system to support — but not replace — business decisions.

---

## 2. Decision Support Workflow

```
1. Identify Business Question
      ↓
2. Determine Available Data (Real vs Simulated)
      ↓
3. Retrieve Validated Metrics via SQL or Python
      ↓
4. Retrieve Relevant Policy via RAG (if applicable)
      ↓
5. Generate AI-Assisted Analysis (Copilot)
      ↓
6. Human Review and Validation
      ↓
7. Record Decision and Assumptions
      ↓
8. Monitor Actual Outcome vs Expected
```

---

## 3. Evidence Standards

| Claim Type | Required Evidence |
|-----------|-----------------|
| Historical fact (e.g., "Revenue was X last month") | Direct SQL query result with source table and row count |
| Trend analysis (e.g., "Revenue declined 12%") | Period-over-period comparison query with both period values shown |
| Forecast (e.g., "Demand will be X next month") | ML model output with MAE/RMSE on test set; confidence interval shown |
| Recommendation (e.g., "Reorder product X") | Supported by inventory KPI data; reorder quantity formula shown |
| Benchmarking (e.g., "Above industry average") | External source cited; not generated by this system |

---

## 4. Limitations and Red Flags

The system must NOT be used to:
- Make automated purchasing decisions without human approval.
- Assert causality from correlational findings.
- Present simulated financial results as actual company accounts.
- Replace qualified medical, legal, or regulatory advice.

Red flags in AI output that require human review:
- Numbers that cannot be reproduced by running the cited SQL query.
- Confidence intervals that are suspiciously narrow (< ±2%).
- Recommendations with no cited data source.
- Any claim about events after the dataset's cutoff date.

---

## 5. What-If Scenario Guidelines

```
Baseline Revenue   = Actual observed revenue from source data
Simulated Revenue  = Baseline × (1 + ΔPrice%) × (1 + ε × ΔPrice%)
where ε is the assumed price elasticity (see Pricing Policy DOC 5)
```

Outputs are labelled **SIMULATED SCENARIO** and require:
- Statement of all changed parameters.
- Statement of all assumptions (elasticity, constant demand).
- Confidence range (not a point estimate alone).
- Human approval before any operational action.
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# DOC 10 — Data Governance Policy
# ─────────────────────────────────────────────────────────────────────────────

DOCS["GOV-POL-010_data_governance_policy.md"] = f"""
# Data Governance Policy

**Document ID:** GOV-POL-010  
**Version:** 1.0  
**Effective Date:** {TODAY}  
**Applicable Workspace:** E-Commerce and Pharmaceutical

---

## 1. Data Classification

| Class | Description | Examples | Access |
|-------|-------------|----------|--------|
| Public | Non-sensitive business data available publicly | Product categories, ATC codes | All users |
| Internal | Operational data for business use | Sales KPIs, inventory levels | Analysts and above |
| Confidential | Sensitive business metrics | Supplier costs, margin data (simulated) | Managers and above |
| Restricted | Personal or regulated data | Customer zip codes (quasi-identifier) | Admin only |

---

## 2. Data Provenance Requirements

All datasets loaded into the system must include:
- Source file name and URL (if from external source).
- Ingestion timestamp.
- Row count before and after deduplication.
- Schema validation result.
- Real-vs-synthetic flag on every record where applicable.

---

## 3. Synthetic Data Governance

1. All synthetic records must carry `is_synthetic = TRUE` and `synthetic_seed` for reproducibility.
2. Synthetic data must never be presented as actual business results without explicit labelling.
3. Any KPI derived from synthetic data must be labelled **SIMULATED** in all outputs.
4. The synthetic data generation script must be version-controlled and reproducible with the same seed.

---

## 4. AI-Generated Content Governance

1. LLM-generated text must cite the specific data sources used.
2. Numerical claims must be verifiable against tool outputs.
3. The agent execution log (session_id, nodes visited, tool calls, tokens used) must be retained.
4. API keys must never appear in logs, database records, or API responses.

---

## 5. Access Control

| Role | Permissions |
|------|------------|
| Admin | All read/write; manage users; view agent logs |
| Analyst | Read all data; run analytics; upload documents; query agent |
| Viewer | Read dashboards and reports only; no data upload |
| AI Agent (SQL) | Read-only access to analytics schema via restricted DB role |

---

## 6. Retention Policy

| Data Type | Retention Period |
|-----------|-----------------|
| Raw ingested data | Indefinite (source of truth) |
| Processed / cleaned data | 2 years or until re-generated |
| Agent execution logs | 90 days |
| Generated reports | 1 year |
| Synthetic data | Regenerated on demand; original scripts retained |
{DISCLAIMER}
""".strip()


# ─────────────────────────────────────────────────────────────────────────────
# Write all documents
# ─────────────────────────────────────────────────────────────────────────────

print(f"Writing {len(DOCS)} business documents to {OUT_DIR} …\n")
for filename, content in DOCS.items():
    path = OUT_DIR / filename
    path.write_text(content, encoding="utf-8")
    word_count = len(content.split())
    print(f"  {filename}")
    print(f"    {word_count:,} words, {len(content):,} chars")

print(f"\n{len(DOCS)} documents written to {OUT_DIR}")
print("Done.")
