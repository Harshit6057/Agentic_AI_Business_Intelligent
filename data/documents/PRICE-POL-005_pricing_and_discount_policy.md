# Pricing and Discount Policy

**Document ID:** PRICE-POL-005  
**Version:** 1.1  
**Effective Date:** 2026-12-24  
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


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.