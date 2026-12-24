# Pharmaceutical Expiry Management Policy

**Document ID:** PHARM-POL-004  
**Version:** 1.0  
**Effective Date:** 2026-12-24  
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


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.