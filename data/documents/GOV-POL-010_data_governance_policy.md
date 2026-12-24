# Data Governance Policy

**Document ID:** GOV-POL-010  
**Version:** 1.0  
**Effective Date:** 2026-12-24  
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


---
> **DISCLAIMER:** This is a fictional document created solely for the BizIntel AI software demonstration project. It does not represent the policies of any real company, pharmaceutical regulator, or business entity. All thresholds, formulas, and procedures are illustrative examples designed to populate the RAG knowledge base.