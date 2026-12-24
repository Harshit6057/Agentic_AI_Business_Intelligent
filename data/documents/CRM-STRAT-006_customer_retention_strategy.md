# Customer Retention Strategy

**Document ID:** CRM-STRAT-006  
**Version:** 1.0  
**Effective Date:** 2026-12-24  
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


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.