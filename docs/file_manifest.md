# BizIntel AI — File Manifest

**Generated:** Phase 1  
**Purpose:** Documents source, destination, and status of all organized files.

---

## Raw Datasets

| Original Location | Organized Location | Rows | Type |
|---|---|---|---|
| Olist_dataset/olist_customers_dataset.csv | data/raw/olist/olist_customers_dataset.csv | 99,441 | Real |
| Olist_dataset/olist_orders_dataset.csv | data/raw/olist/olist_orders_dataset.csv | 99,441 | Real |
| Olist_dataset/olist_order_items_dataset.csv | data/raw/olist/olist_order_items_dataset.csv | 112,650 | Real |
| Olist_dataset/olist_order_payments_dataset.csv | data/raw/olist/olist_order_payments_dataset.csv | 103,886 | Real |
| Olist_dataset/olist_order_reviews_dataset.csv | data/raw/olist/olist_order_reviews_dataset.csv | 99,224 | Real |
| Olist_dataset/olist_products_dataset.csv | data/raw/olist/olist_products_dataset.csv | 32,951 | Real |
| Olist_dataset/olist_sellers_dataset.csv | data/raw/olist/olist_sellers_dataset.csv | 3,095 | Real |
| Olist_dataset/olist_geolocation_dataset.csv | data/raw/olist/olist_geolocation_dataset.csv | 1,000,163 | Real |
| Olist_dataset/product_category_name_translation.csv | data/raw/olist/product_category_name_translation.csv | 71 | Real |
| Pharama_dataset/salesdaily.csv | data/raw/pharma/salesdaily.csv | 2,106 | Real |
| Pharama_dataset/saleshourly.csv | data/raw/pharma/saleshourly.csv | 50,532 | Real |
| Pharama_dataset/salesmonthly.csv | data/raw/pharma/salesmonthly.csv | 70 | Real |
| Pharama_dataset/salesweekly.csv | data/raw/pharma/salesweekly.csv | 302 | Real |

**Original source folders preserved:** `Olist_dataset/` and `Pharama_dataset/` remain untouched.

---

## Synthetic Datasets (Seed=42, Deterministic)

| File | Rows | Description |
|---|---|---|
| data/synthetic/olist/suppliers.csv | 15 | Simulated e-commerce suppliers |
| data/synthetic/olist/product_costs.csv | 32,951 | Simulated procurement cost per product |
| data/synthetic/olist/order_item_discounts.csv | 112,650 | Simulated discount per order item |
| data/synthetic/olist/inventory.csv | 92,587 | Daily inventory snapshots per product |
| data/synthetic/olist/inventory_movements.csv | 33,189 | Receipt movements only (inbound) |
| data/synthetic/olist/purchase_orders.csv | 33,189 | Simulated POs linked to receipts |
| data/synthetic/olist/purchase_receipts.csv | 33,189 | GRN records linked to POs |
| data/synthetic/olist/operational_costs.csv | 390 | Monthly warehouse costs by state |
| data/synthetic/olist/business_targets.csv | 96 | Monthly revenue/volume targets 2017–2018 |
| data/synthetic/pharma/suppliers.csv | 8 | Simulated pharma distributors |
| data/synthetic/pharma/pharma_product_pricing.csv | 8 | Unit cost and price per ATC code |
| data/synthetic/pharma/inventory.csv | 16,848 | Daily inventory per ATC code |
| data/synthetic/pharma/inventory_movements.csv | 801 | Pharma receipt movements |
| data/synthetic/pharma/purchase_orders.csv | 801 | Pharma POs |
| data/synthetic/pharma/purchase_receipts.csv | 801 | Pharma GRN records |
| data/synthetic/pharma/product_batches.csv | 801 | Batch records with expiry dates |
| data/synthetic/pharma/expiry_records.csv | 0 | No near-expiry batches in this dataset period |
| data/synthetic/pharma/business_targets.csv | 560 | Monthly volume targets per ATC code |

---

## Business Documents (RAG Knowledge Base)

| File | Words | Scope |
|---|---|---|
| data/documents/INV-POL-001_inventory_management_policy.md | ~570 | Both domains |
| data/documents/PROC-POL-002_procurement_policy.md | ~406 | Both domains |
| data/documents/SUPP-POL-003_supplier_evaluation_policy.md | ~371 | Both domains |
| data/documents/PHARM-POL-004_pharma_expiry_management_policy.md | ~356 | Pharma only |
| data/documents/PRICE-POL-005_pricing_and_discount_policy.md | ~411 | Both domains |
| data/documents/CRM-STRAT-006_customer_retention_strategy.md | ~433 | E-Commerce only |
| data/documents/KPI-DICT-007_business_kpi_dictionary.md | ~691 | Both domains |
| data/documents/OPS-SOP-008_operational_standard_operating_procedures.md | ~388 | Both domains |
| data/documents/DECISION-GUIDE-009_business_decision_support_guidelines.md | ~428 | Both domains |
| data/documents/GOV-POL-010_data_governance_policy.md | ~431 | Both domains |

**Starter documents preserved:** `bizintel_data_starter/business_documents/` untouched.

---

## Scripts

| File | Purpose |
|---|---|
| scripts/inspect_datasets.py | Dataset inspection, quality reports, data dictionary |
| scripts/generate_business_data.py | Synthetic data generator (deterministic, seed=42) |
| scripts/generate_business_documents.py | Business document generator (10 RAG documents) |
| scripts/validate_data.py | Automated validation (13 test categories, 111 checks) |

---

## Documentation

| File | Contents |
|---|---|
| docs/data_dictionary.md | Column-level data dictionary for all tables |
| docs/er_diagram.md | Entity relationship diagram (Mermaid ERD) |
| docs/file_manifest.md | This file |
| data/reports/dataset_inspection_report.json | Full JSON inspection report |
| data/reports/dataset_quality_report.md | Quality scores table |
| data/reports/validation_report.md | Validation test results |
| data/reports/synthetic_data_manifest.json | Synthetic file provenance |
