# Operational Standard Operating Procedures

**Document ID:** OPS-SOP-008  
**Version:** 1.3  
**Effective Date:** 2026-12-24  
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


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.