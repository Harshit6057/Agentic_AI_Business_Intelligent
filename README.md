# BizIntel AI — Agentic Business Intelligence Platform

> **Status:** Phase 7 Complete — Business Decision Support and Optimization  
> **Last updated:** December 24, 2026

---

## Project Overview

BizIntel AI is an end-to-end, production-oriented business intelligence platform that converts raw business data into actionable insights, predictions, and evidence-backed recommendations. It demonstrates skills relevant to Business Analyst, Data Analyst, AI Analyst, BI Analyst, Data Scientist, and AI Engineer roles.

The platform integrates: Data Analytics · Business Analytics · Business Intelligence · Machine Learning · Generative AI · Retrieval-Augmented Generation · Agentic AI · Business Decision Support

---

## Business Domains

| Domain | Dataset | Date Range | Key Analyses |
|--------|---------|-----------|-------------|
| E-Commerce | Olist Brazilian E-Commerce (Kaggle) | Sep 2016 – Oct 2018 | Sales, customers, sellers, delivery, profitability (simulated) |
| Pharmaceutical | Pharma Sales Data (Kaggle) | Jan 2014 – Oct 2019 | Drug category demand, forecasting, inventory (simulated) |

The two domains are **fully isolated** — they share no business identifiers and are never joined.

---

## Technology Stack

| Layer | Technology |
|-------|-----------|
| Frontend | React 18, Vite 5, TypeScript, Tailwind CSS 3, Recharts |
| Backend API | FastAPI, Python 3.11 |
| Database | PostgreSQL 15, SQLAlchemy 2.0, Alembic |
| Analytics | Pandas, NumPy, SciPy, Statsmodels |
| Machine Learning | Scikit-learn, XGBoost |
| Generative AI | Gemini API (LangChain) |
| Agent Orchestration | LangGraph |
| Vector Database | FAISS (CPU) |
| Containerization | Docker, Docker Compose |
| Testing | Pytest |

---

## Dataset Statistics (Phase 1 Verified)

### Olist E-Commerce

| Table | Rows | Quality Score |
|-------|------|--------------|
| olist_customers_dataset | 99,441 | 100/100 |
| olist_orders_dataset | 99,441 | 99.7/100 |
| olist_order_items_dataset | 112,650 | 100/100 |
| olist_order_payments_dataset | 103,886 | 100/100 |
| olist_order_reviews_dataset | 99,224 | 89.5/100 |
| olist_products_dataset | 32,951 | 99.6/100 |
| olist_sellers_dataset | 3,095 | 100/100 |
| olist_geolocation_dataset | 1,000,163 | 86.9/100 |

**Key metrics from real data:**
- Total GMV: BRL 15,843,553
- Average item price: BRL 120.65
- Average review score: 4.09/5
- Unique customers (customer_unique_id): 96,096
- Order date range: 2016-09-04 → 2018-10-17

### Pharma Sales

| Table | Rows | Granularity |
|-------|------|------------|
| salesdaily | 2,106 | Daily |
| saleshourly | 50,532 | Hourly |
| salesmonthly | 70 | Monthly |
| salesweekly | 302 | Weekly |

**8 ATC drug categories:** M01AB (Diclofenac), M01AE (Ibuprofen), N02BA (Aspirin), N02BE (Paracetamol), N05B (Anxiolytics), N05C (Hypnotics), R03 (Respiratory), R06 (Antihistamines)

---

## Setup Instructions

### Prerequisites

- Python 3.11 (available via uv at `C:\Users\Harsh\AppData\Roaming\uv\python\cpython-3.11.11-windows-x86_64-none\python.exe`)
- PostgreSQL 15+ (for Phase 2+)
- Node.js 20+ (for Phase 3+)

### 1. Create Virtual Environment

```powershell
# From project root
$py311 = "C:\Users\Harsh\AppData\Roaming\uv\python\cpython-3.11.11-windows-x86_64-none\python.exe"
& $py311 -m venv .venv
& .\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
& .\.venv\Scripts\python.exe -m pip install -r requirements.txt
```

### 2. Configure Environment

```powershell
Copy-Item .env.example .env
# Edit .env with your PostgreSQL credentials and Gemini API key
```

### 3. Inspect Datasets

```powershell
.\.venv\Scripts\python.exe scripts\inspect_datasets.py
```

### 4. Generate Synthetic Data

```powershell
.\.venv\Scripts\python.exe scripts\generate_business_data.py
```

### 5. Generate Business Documents

```powershell
.\.venv\Scripts\python.exe scripts\generate_business_documents.py
```

### 6. Validate All Data

```powershell
$env:PYTHONIOENCODING="utf-8"
.\.venv\Scripts\python.exe -X utf8 scripts\validate_data.py
```

### 7. Run Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/ -v
```

---

## Project Structure

```
Agentic AI Business Intelligence/
├── .venv/                          # Python 3.11 virtual environment (not committed)
├── .kiro/specs/bizintel-ai/        # Project specifications
├── data/
│   ├── raw/olist/                  # Original Olist CSVs (13 files)
│   ├── raw/pharma/                 # Original Pharma CSVs (4 files)
│   ├── synthetic/olist/            # Generated e-commerce data (9 files, 358K rows)
│   ├── synthetic/pharma/           # Generated pharma data (9 files)
│   ├── processed/                  # Cleaned data (Phase 2)
│   ├── documents/                  # 10 business policy documents (RAG)
│   └── reports/                    # Inspection and validation reports
├── scripts/
│   ├── inspect_datasets.py         # Dataset profiling
│   ├── generate_business_data.py   # Synthetic data generator (seed=42)
│   ├── generate_business_documents.py # RAG document generator
│   └── validate_data.py            # Automated validation (111 checks)
├── backend/
│   ├── app/                        # FastAPI application (Phase 8)
│   └── database/models.py          # SQLAlchemy ORM models (all schemas)
├── docs/
│   ├── data_dictionary.md          # Complete column-level data dictionary
│   ├── er_diagram.md               # Mermaid ERD
│   └── file_manifest.md            # File provenance tracker
├── analytics/                      # SQL queries and KPI calculations (Phase 2)
├── ml/                             # Machine learning models (Phase 4)
├── rag/                            # RAG pipeline (Phase 5)
├── agents/                         # LangGraph agents (Phase 6)
├── frontend/                       # React dashboard (Phase 3)
├── powerbi/                        # Power BI integration docs (Phase 3)
├── tests/                          # Automated tests
├── requirements.txt                # Pinned Python dependencies
├── .env.example                    # Environment variable template
└── .gitignore
```

---

## Implementation Status

### Phase 1 — Data Engineering ✅ COMPLETE

| Task | Status |
|------|--------|
| Python 3.11 virtual environment | Complete |
| Project directory structure | Complete |
| Olist datasets organized | Complete (9 files, all validated) |
| Pharma datasets organized | Complete (4 files, all validated) |
| Dataset inspection and profiling | Complete |
| Data dictionary | Complete |
| ER diagram | Complete |
| Synthetic data generation | Complete (358,884 rows, seed=42) |
| Inventory balance constraints | Verified (all pass) |
| Business documents (RAG) | Complete (10 documents) |
| SQLAlchemy ORM models | Complete (4 schemas, 25 tables) |
| Data validation tests | 110/111 pass |
| File manifest | Complete |

**Known Issue:** The source `olist_order_reviews_dataset.csv` contains 814 duplicate `review_id` values. This is a known data quality issue in the original Kaggle dataset. The ETL pipeline will deduplicate on ingestion (keep first occurrence).

### Phase 2 — Data Analytics and Business Analytics ✅ COMPLETE

| Task | Status |
|------|--------|
| Descriptive statistics (EDA) | Complete — `analytics/eda/descriptive.py` |
| Monthly/YoY/MoM trends | Complete — `analytics/eda/trends.py` |
| Cohort analysis | Complete — `analytics/eda/cohort.py` |
| RFM segmentation | Complete — `analytics/eda/rfm.py` |
| ABC analysis | Complete — `analytics/eda/abc_analysis.py` |
| Sales KPIs (GMV, AOV, margin) | Complete — `analytics/kpis/sales_kpis.py` |
| Customer KPIs | Complete — `analytics/kpis/customer_kpis.py` |
| Inventory KPIs (corrected formula) | Complete — `analytics/kpis/inventory_kpis.py` |
| Operations KPIs | Complete — `analytics/kpis/operations_kpis.py` |
| Pharma KPIs | Complete — `analytics/kpis/pharma_kpis.py` |
| Inventory turnover investigation | Root cause confirmed + documented |
| Phase 2 tests | 55/55 pass |

**Inventory turnover note:** The naive formula (total COGS / avg per-row inventory value) produces 3,022x — a formula error from row-level vs product-level aggregation. The correct annualised per-product median is 0.034x, which is the expected result for synthetic safety stock of 30–50 units vs typical demand of 1 unit/day.

### Phase 3 — Business Intelligence ✅ COMPLETE

| Task | Status |
|------|--------|
| PostgreSQL DDL (all schemas + tables) | Complete — `analytics/sql/01_schemas_and_tables.sql` |
| Star schema views | Complete — `analytics/sql/02_star_schema_views.sql` |
| 12 analytical SQL queries | Complete — `analytics/sql/03_analytical_queries.sql` |
| ETL load script (Python + SQL) | Complete — `scripts/ingest_data.py` |
| Reporting service (6 dashboards) | Complete — `analytics/reporting/report_service.py` |
| Excel + CSV export | Complete — `analytics/reporting/export_service.py` |
| Power BI setup guide | Complete — `powerbi/setup_guide.md` |
| Star schema documentation | Complete — `powerbi/star_schema_docs/star_schema.md` |
| DAX measures (35+ measures) | Complete — `powerbi/dax_measures.md` |
| Power Query M scripts | Complete — `powerbi/power_query_transforms.m` |
| Dashboard layouts (5 pages) | Complete — `powerbi/dashboard_layouts/` |
| Phase 3 tests | 55/55 pass |
| **Total tests all phases** | **173/173 pass** |

## Phase 5 — Generative AI and RAG ✅ COMPLETE

| Task | Status |
|---|---|
| LangChain + Gemini client (`rag/llm_client.py`) | Complete |
| SQL Guard — 15 safety rules (`rag/sql_guard.py`) | Complete |
| Text-to-SQL generator (`rag/sql_generator.py`) | Complete |
| FAISS document store (`rag/document_store.py`) | Complete |
| FAISS index built (27 chunks, 14 docs) | Complete |
| Business Intelligence Copilot (`rag/copilot.py`) | Complete |
| Phase 5 tests | 55/55 pass, 1 skipped (live API) |

## Phase 6 — LangGraph Multi-Agent Orchestration ✅ COMPLETE

| Task | Status |
|---|---|
| Supervisor routing (`agents/supervisor.py`) | Complete — deterministic intent routing; only needed specialists run |
| Specialized agents (`agents/specialized/`) | Complete — SQL, Business Analytics, Forecasting, RAG, Decision, Validation |
| Agent tools (`agents/tools.py`) | Complete — wraps existing Text-to-SQL/guard, KPI analytics, saved ML artifacts, FAISS RAG, report service |
| LangGraph workflow (`agents/graph.py`, `agents/workflow.py`) | Complete — parallel specialist fan-out, conditional edges, bounded retries (3) / iterations (8), checkpointing by thread ID |
| Invocation service (`GraphInvocationService`) | Complete — sync + async (60s timeout), evidence/citations/data labels, execution traces, multi-turn memory; best-effort `system.agent_execution_log` persistence |
| Phase 6 tests | 16/16 pass (`tests/agents/`, mocked LLM/tools) |

Run Phase 6 tests: `.\.venv\Scripts\python.exe -m pytest tests/agents/ -q --tb=short`

### Phase 6 — Agentic AI (LangGraph) ✅

## Phase 7 — Business Decision Support and Optimization ✅ COMPLETE

| Task | Status |
|---|---|
| Inventory optimization (`decision_support/inventory.py`) | Complete — reorder points, safety stock, order qty = demand×lead − stock + safety, stockout HIGH risk (DOI < lead), overstock >3× monthly demand, pharma 60-day expiry by value at risk, holding-cost estimates |
| Supplier scorecards (`decision_support/supplier.py`) | Complete — on-time %, avg delay, PO completion, weighted composite score + rankings/risks |
| Profitability & targeting (`decision_support/profitability.py`) | Complete — margin ranking with bottom-quartile flags; retention/upsell/re-engagement segment targeting |
| What-if simulator (`decision_support/what_if.py`) | Complete — price/discount/demand/procurement-cost/inventory/operating-cost/lead-time scenarios; baseline vs simulated with deltas and formulas; best-effort `system.simulation_log` persistence |
| Decision Agent integration | Complete — `decision_support_tool` via Business Agent; structured prioritized recommendations with `approval_required=True` on all outputs |
| Phase 7 tests | 17/17 pass (`tests/decision_support/`, mocked LLM) |

Run Phase 7 tests: `.\.venv\Scripts\python.exe -m pytest tests/decision_support/ -q --tb=short`
No new dependencies were required for Phase 7 (`requirements.txt` unchanged).

### Phase 7 — Business Decision Support ✅
### Phase 7 — Business Decision Support ✅
### Phase 8 — Application Integration and Deployment 🔜

---

## Data Labelling Convention

| Label | Meaning |
|-------|---------|
| **REAL** | Directly from Olist or Pharma source CSV, no transformation |
| **SIMULATED** | Generated with seed=42; must not be presented as actual business records |
| **ESTIMATED** | Computed from real data using stated assumptions (e.g., CLV) |

---

## Known Limitations (Phase 1)

1. **No actual costs in Olist data** — All procurement costs, discounts, and margins use synthetic estimates. These are labelled SIMULATED throughout.
2. **No prices in Pharma data** — Drug category quantities cannot be converted to revenue without synthetic pricing.
3. **Olist review_id duplicates** — 814 duplicate review_id values in the source CSV; deduplicated on ETL ingestion.
4. **Pharma categories ≠ individual drugs** — ATC codes represent drug classes, not individual products/SKUs.
5. **Geolocation table** — 1,000,163 rows; loaded with deduplication on zip_code_prefix to avoid performance issues.
6. **customer_id vs customer_unique_id** — Each Olist order creates a new customer_id. Use customer_unique_id for repeat purchase analysis.

---

## Commands Reference

```powershell
# Inspect datasets
$env:PYTHONIOENCODING="utf-8"; .\.venv\Scripts\python.exe scripts\inspect_datasets.py

# Generate synthetic data
.\.venv\Scripts\python.exe scripts\generate_business_data.py

# Generate business documents
.\.venv\Scripts\python.exe scripts\generate_business_documents.py

# Validate all data
$env:PYTHONIOENCODING="utf-8"; .\.venv\Scripts\python.exe -X utf8 scripts\validate_data.py

# Run tests
.\.venv\Scripts\python.exe -m pytest tests/ -v

# Check interpreter
.\.venv\Scripts\python.exe -c "import sys; print(sys.executable, sys.version)"

# Check dependencies
.\.venv\Scripts\python.exe -m pip check
```

---

*BizIntel AI — All datasets used under their respective Kaggle licenses. All synthetic data and business documents are fictional and created solely for software demonstration purposes.*

## Phase 3 Commands

```powershell
# Generate Phase 3 Excel + CSV dashboard reports
.\.venv\Scripts\python.exe scripts\generate_reports.py

# Run all Phase 2 analytics (saves JSON results)
.\.venv\Scripts\python.exe -W ignore scripts\run_analytics.py

# Ingest data into PostgreSQL (requires running DB + .env configured)
.\.venv\Scripts\python.exe scripts\ingest_data.py
.\.venv\Scripts\python.exe scripts\ingest_data.py --check-only

# Run all 173 tests (Phases 1-3)
$env:PYTHONUTF8="1"; .\.venv\Scripts\python.exe -W ignore -m pytest tests/ -v
```

## Power BI Quick Start

1. Run `.\.venv\Scripts\python.exe scripts\generate_reports.py` to generate Excel exports
2. Open Power BI Desktop
3. Import from `data/reports/` using **Get Data → Excel workbook**
4. Follow `powerbi/setup_guide.md` for full setup instructions
5. Add DAX measures from `powerbi/dax_measures.md`
6. Create dashboard pages following `powerbi/dashboard_layouts/`
