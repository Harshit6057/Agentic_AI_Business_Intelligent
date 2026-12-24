# BizIntel AI — System Design Document

**Version:** 1.0  
**Date:** December 24, 2026  
**Status:** Awaiting Approval

---

## 1. Architecture Overview

BizIntel AI follows a layered, service-oriented architecture. All layers communicate through well-defined REST APIs. The AI/agent layer is strictly read-only with respect to business data.

```
┌─────────────────────────────────────────────────────────┐
│                    React Frontend (Vite)                 │
│  Dashboard │ Copilot │ What-If │ Reports │ Settings      │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTPS REST / JSON
┌─────────────────────▼───────────────────────────────────┐
│                FastAPI Backend (Python 3.11)             │
│  Auth │ Ingestion │ Analytics │ ML │ Agent │ RAG │ Sim   │
└──┬──────────┬──────────┬────────────┬────────────┬──────┘
   │          │          │            │            │
   ▼          ▼          ▼            ▼            ▼
PostgreSQL  FAISS     Scikit/XGB   LangGraph    Gemini API
(primary)  (vectors)  (ML models)  (agents)     (LLM)
```

### Component Responsibilities

| Component | Responsibility |
|---|---|
| React Frontend | UI rendering, user interaction, chart display, export |
| FastAPI Backend | Business logic, API routing, authentication, data access |
| PostgreSQL | Persistent storage, analytics views, star schema |
| FAISS | Vector index for document semantic search |
| ML Models | Demand forecasting, segmentation, anomaly detection (saved artifacts) |
| LangGraph | Stateful multi-agent workflow orchestration |
| Gemini API | Natural language generation, report writing, intent parsing |

---

## 2. Project Directory Structure

```
bizintel-ai/
├── backend/
│   ├── app/
│   │   ├── main.py                    # FastAPI app factory
│   │   ├── config.py                  # Settings (pydantic-settings)
│   │   ├── database.py                # SQLAlchemy engine and session
│   │   ├── models/                    # SQLAlchemy ORM models
│   │   │   ├── auth.py
│   │   │   ├── ecommerce.py
│   │   │   ├── pharma.py
│   │   │   ├── synthetic.py
│   │   │   └── system.py
│   │   ├── schemas/                   # Pydantic request/response schemas
│   │   ├── routers/                   # FastAPI route files
│   │   │   ├── auth.py
│   │   │   ├── ingestion.py
│   │   │   ├── analytics.py
│   │   │   ├── kpis.py
│   │   │   ├── forecasting.py
│   │   │   ├── segmentation.py
│   │   │   ├── anomaly.py
│   │   │   ├── agent.py
│   │   │   ├── rag.py
│   │   │   ├── simulation.py
│   │   │   └── reports.py
│   │   ├── services/                  # Business logic layer
│   │   │   ├── etl/
│   │   │   │   ├── olist_ingestion.py
│   │   │   │   ├── pharma_ingestion.py
│   │   │   │   ├── synthetic_generator.py
│   │   │   │   └── data_quality.py
│   │   │   ├── analytics/
│   │   │   │   ├── descriptive.py
│   │   │   │   ├── trends.py
│   │   │   │   ├── cohort.py
│   │   │   │   ├── rfm.py
│   │   │   │   ├── abc_analysis.py
│   │   │   │   └── hypothesis.py
│   │   │   ├── kpis/
│   │   │   │   ├── sales_kpis.py
│   │   │   │   ├── customer_kpis.py
│   │   │   │   ├── inventory_kpis.py
│   │   │   │   └── operations_kpis.py
│   │   │   ├── ml/
│   │   │   │   ├── forecasting.py
│   │   │   │   ├── segmentation.py
│   │   │   │   └── anomaly.py
│   │   │   ├── ai/
│   │   │   │   ├── llm_client.py
│   │   │   │   ├── report_generator.py
│   │   │   │   └── prompt_templates.py
│   │   │   ├── rag/
│   │   │   │   ├── document_parser.py
│   │   │   │   ├── chunker.py
│   │   │   │   ├── embedder.py
│   │   │   │   ├── vector_store.py
│   │   │   │   └── retriever.py
│   │   │   ├── agents/
│   │   │   │   ├── supervisor.py
│   │   │   │   ├── sql_agent.py
│   │   │   │   ├── business_agent.py
│   │   │   │   ├── forecasting_agent.py
│   │   │   │   ├── retrieval_agent.py
│   │   │   │   ├── decision_agent.py
│   │   │   │   ├── validation_node.py
│   │   │   │   └── workflow.py
│   │   │   └── simulation/
│   │   │       └── what_if.py
│   │   └── utils/
│   │       ├── security.py
│   │       ├── sql_guard.py
│   │       └── logger.py
│   ├── alembic/                       # Database migrations
│   ├── tests/
│   ├── ml_artifacts/                  # Saved model files
│   ├── data/
│   │   ├── raw/                       # Uploaded CSVs
│   │   └── documents/                 # RAG source documents
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── pages/
│   │   ├── components/
│   │   ├── hooks/
│   │   ├── store/
│   │   └── utils/
│   ├── index.html
│   └── package.json
├── powerbi/
│   ├── star_schema_docs/
│   ├── dax_measures.md
│   └── setup_guide.md
├── docs/
│   ├── architecture.md
│   ├── data_dictionary.md
│   ├── kpi_dictionary.md
│   ├── api_docs.md
│   └── er_diagram.md
├── docker-compose.yml
├── .env.example
└── README.md
```

---

## 3. Database Design

### 3.1 Schema Strategy

Two logical schemas within PostgreSQL:
- `ecommerce` — Olist domain tables
- `pharma` — Pharma domain tables
- `synthetic` — Generated supplementary data
- `system` — Platform tables (users, ingestion log, agent log, documents)

### 3.2 E-Commerce Schema (ecommerce.*)

```sql
-- Core tables (from Olist CSVs)
ecommerce.customers
  customer_id         VARCHAR(32) PK
  customer_unique_id  VARCHAR(32) NOT NULL
  zip_code_prefix     VARCHAR(8)
  city                VARCHAR(100)
  state               CHAR(2)

ecommerce.orders
  order_id                        VARCHAR(32) PK
  customer_id                     VARCHAR(32) FK → customers
  order_status                    VARCHAR(20)
  order_purchase_timestamp        TIMESTAMP
  order_approved_at               TIMESTAMP
  order_delivered_carrier_date    TIMESTAMP
  order_delivered_customer_date   TIMESTAMP
  order_estimated_delivery_date   TIMESTAMP
  INDEX: (order_purchase_timestamp), (customer_id), (order_status)

ecommerce.order_items
  order_id            VARCHAR(32) FK → orders     (composite PK)
  order_item_id       SMALLINT                    (composite PK)
  product_id          VARCHAR(32) FK → products
  seller_id           VARCHAR(32) FK → sellers
  shipping_limit_date TIMESTAMP
  price               NUMERIC(10,2)
  freight_value       NUMERIC(10,2)
  INDEX: (product_id), (seller_id)

ecommerce.order_payments
  order_id            VARCHAR(32) FK → orders     (composite PK)
  payment_sequential  SMALLINT                    (composite PK)
  payment_type        VARCHAR(20)
  payment_installments SMALLINT
  payment_value       NUMERIC(10,2)

ecommerce.order_reviews
  review_id               VARCHAR(32) PK
  order_id                VARCHAR(32) FK → orders
  review_score            SMALLINT  CHECK (1..5)
  review_comment_title    TEXT
  review_comment_message  TEXT
  review_creation_date    TIMESTAMP
  review_answer_timestamp TIMESTAMP

ecommerce.products
  product_id                  VARCHAR(32) PK
  product_category_name       VARCHAR(100)
  product_category_name_en    VARCHAR(100)
  product_name_length         SMALLINT
  product_description_length  SMALLINT
  product_photos_qty          SMALLINT
  product_weight_g            INTEGER
  product_length_cm           SMALLINT
  product_height_cm           SMALLINT
  product_width_cm            SMALLINT

ecommerce.sellers
  seller_id           VARCHAR(32) PK
  zip_code_prefix     VARCHAR(8)
  city                VARCHAR(100)
  state               CHAR(2)

ecommerce.geolocations   (deduplicated by zip_code_prefix)
  zip_code_prefix  VARCHAR(8) PK
  lat              DOUBLE PRECISION
  lng              DOUBLE PRECISION
  city             VARCHAR(100)
  state            CHAR(2)
```

### 3.3 Pharma Schema (pharma.*)

```sql
pharma.drug_categories
  atc_code    VARCHAR(10) PK   -- e.g. M01AB
  atc_name    VARCHAR(200)
  description TEXT

pharma.daily_sales
  sale_date     DATE PK (composite)
  atc_code      VARCHAR(10) PK FK → drug_categories
  quantity_sold NUMERIC(12,4)
  year          SMALLINT
  month         SMALLINT
  weekday_name  VARCHAR(12)

pharma.hourly_sales
  sale_datetime TIMESTAMP PK (composite)
  atc_code      VARCHAR(10) PK FK → drug_categories
  quantity_sold NUMERIC(12,4)
  year          SMALLINT
  month         SMALLINT
  hour          SMALLINT

pharma.monthly_sales
  sale_month  DATE PK (composite)   -- first day of month
  atc_code    VARCHAR(10) PK FK → drug_categories
  quantity_sold NUMERIC(12,4)

pharma.weekly_sales
  week_start_date DATE PK (composite)
  atc_code        VARCHAR(10) PK FK → drug_categories
  quantity_sold   NUMERIC(12,4)
```

### 3.4 Synthetic Schema (synthetic.*)

```sql
synthetic.product_costs          -- Olist procurement costs
  product_id          VARCHAR(32) FK → ecommerce.products
  unit_cost           NUMERIC(10,2)
  effective_from      DATE
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.order_item_discounts   -- Applied discounts
  order_id            VARCHAR(32)
  order_item_id       SMALLINT
  discount_pct        NUMERIC(5,2)
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.inventory_snapshots    -- Olist product inventory
  snapshot_date       DATE
  product_id          VARCHAR(32) FK → ecommerce.products
  quantity_on_hand    INTEGER
  warehouse_state     CHAR(2)
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.suppliers
  supplier_id         SERIAL PK
  supplier_name       VARCHAR(200)
  country             VARCHAR(100)
  domain              VARCHAR(20)   -- ecommerce | pharma
  avg_lead_days       SMALLINT
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.purchase_orders
  po_id               SERIAL PK
  supplier_id         INTEGER FK → suppliers
  product_ref         VARCHAR(50)   -- product_id or atc_code
  domain              VARCHAR(20)
  order_date          DATE
  expected_delivery   DATE
  actual_delivery     DATE
  quantity            INTEGER
  unit_cost           NUMERIC(10,2)
  status              VARCHAR(20)   -- pending|delivered|cancelled
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.pharma_inventory
  inventory_date      DATE
  atc_code            VARCHAR(10) FK → pharma.drug_categories
  opening_stock       NUMERIC(12,4)
  closing_stock       NUMERIC(12,4)
  reorder_point       NUMERIC(12,4)
  safety_stock        NUMERIC(12,4)
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.pharma_batches
  batch_id            SERIAL PK
  atc_code            VARCHAR(10)
  batch_number        VARCHAR(50)
  manufacture_date    DATE
  expiry_date         DATE
  quantity            NUMERIC(12,4)
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.pharma_product_pricing
  atc_code            VARCHAR(10) PK
  unit_cost           NUMERIC(10,2)
  unit_price          NUMERIC(10,2)
  is_synthetic        BOOLEAN DEFAULT TRUE

synthetic.business_targets
  domain              VARCHAR(20)
  target_year         SMALLINT
  target_month        SMALLINT
  metric_name         VARCHAR(100)
  target_value        NUMERIC(14,2)
  is_synthetic        BOOLEAN DEFAULT TRUE
```

### 3.5 System Schema (system.*)

```sql
system.users
  user_id         SERIAL PK
  email           VARCHAR(255) UNIQUE NOT NULL
  hashed_password VARCHAR(255) NOT NULL
  full_name       VARCHAR(200)
  role            VARCHAR(20)   -- admin | analyst | viewer
  created_at      TIMESTAMP
  is_active       BOOLEAN

system.ingestion_log
  log_id          SERIAL PK
  user_id         INTEGER FK → users
  file_name       VARCHAR(255)
  domain          VARCHAR(20)
  table_name      VARCHAR(100)
  rows_inserted   INTEGER
  rows_skipped    INTEGER
  status          VARCHAR(20)   -- success | partial | failed
  error_message   TEXT
  ingested_at     TIMESTAMP

system.agent_execution_log
  execution_id    SERIAL PK
  user_id         INTEGER FK → users
  session_id      VARCHAR(64)
  question        TEXT
  nodes_visited   JSONB
  tool_calls      JSONB
  final_answer    TEXT
  tokens_used     INTEGER
  latency_ms      INTEGER
  created_at      TIMESTAMP

system.documents
  doc_id          SERIAL PK
  user_id         INTEGER FK → users
  file_name       VARCHAR(255)
  domain          VARCHAR(20)
  chunk_count     INTEGER
  uploaded_at     TIMESTAMP
  faiss_index_key VARCHAR(100)
```

### 3.6 Analytical Views and Star Schema

**Fact tables (materialized views):**
- `analytics.fact_order_items` — joins order_items + orders + products + customers + synthetic costs
- `analytics.fact_pharma_sales` — joins monthly_sales + drug_categories + synthetic pricing + inventory

**Dimension tables:**
- `analytics.dim_date` — calendar table with year, quarter, month, week, weekday
- `analytics.dim_product` — product + category translation
- `analytics.dim_customer` — customer + geolocation
- `analytics.dim_seller` — seller + geolocation
- `analytics.dim_drug` — drug_category with ATC description

---

## 4. API Contract

Base URL: `http://localhost:8000/api/v1`

### Authentication
| Method | Path | Description |
|---|---|---|
| POST | /auth/register | Register new user |
| POST | /auth/login | Login, return JWT |
| POST | /auth/refresh | Refresh JWT |
| GET | /auth/me | Current user profile |

### Data Ingestion
| Method | Path | Description |
|---|---|---|
| POST | /ingestion/upload | Upload CSV file |
| GET | /ingestion/history | List ingestion logs |
| GET | /ingestion/quality/{table} | Data quality report |
| GET | /ingestion/status/{log_id} | Single ingestion status |

### Analytics
| Method | Path | Description |
|---|---|---|
| GET | /analytics/descriptive | Descriptive stats for a table/column |
| GET | /analytics/trends | Time-series trend data |
| GET | /analytics/cohort | Customer cohort retention matrix |
| GET | /analytics/rfm | RFM scores and segments |
| GET | /analytics/abc | ABC inventory classification |
| GET | /analytics/correlation | Correlation matrix |
| GET | /analytics/anomalies | Anomaly detection results |

### KPIs
| Method | Path | Description |
|---|---|---|
| GET | /kpis/executive | Executive KPI summary |
| GET | /kpis/sales | Sales KPIs with filters |
| GET | /kpis/customer | Customer KPIs |
| GET | /kpis/inventory | Inventory KPIs |
| GET | /kpis/operations | Operations / fulfillment KPIs |

### Machine Learning
| Method | Path | Description |
|---|---|---|
| POST | /ml/forecasting/train | Trigger model training |
| GET | /ml/forecasting/predict | Get forecast for product/category |
| GET | /ml/forecasting/models | List trained models |
| GET | /ml/segmentation/run | Run/return customer segmentation |
| GET | /ml/anomaly/results | Anomaly detection results |

### Agent
| Method | Path | Description |
|---|---|---|
| POST | /agent/query | Submit natural-language question |
| GET | /agent/history | Agent execution history |
| GET | /agent/execution/{id} | Single execution detail |

### RAG
| Method | Path | Description |
|---|---|---|
| POST | /rag/upload | Upload document for indexing |
| GET | /rag/documents | List indexed documents |
| POST | /rag/query | Query document store |
| DELETE | /rag/documents/{id} | Remove document |

### Simulation
| Method | Path | Description |
|---|---|---|
| POST | /simulation/what-if | Run what-if scenario |
| GET | /simulation/scenarios | List saved scenarios |

### Reports
| Method | Path | Description |
|---|---|---|
| POST | /reports/generate | Generate AI report |
| GET | /reports/list | List generated reports |
| GET | /reports/{id} | Download report |

---

## 5. Agent Workflow (LangGraph)

### State Schema

```python
class AgentState(TypedDict):
    session_id: str
    user_question: str
    intent: str                      # classified by supervisor
    domain: str                      # ecommerce | pharma | both
    sub_tasks: List[str]
    sql_results: List[dict]
    ml_results: List[dict]
    rag_results: List[dict]
    business_findings: List[str]
    validation_passed: bool
    final_answer: str
    citations: List[str]
    retry_count: int
    token_budget_remaining: int
    execution_trace: List[dict]
```

### Node Descriptions

| Node | Type | Responsibility |
|---|---|---|
| `supervisor` | LLM | Parse intent, classify domain, decompose into sub-tasks, route |
| `sql_agent` | LLM + tool | Generate validated read-only SQL, execute, return structured results |
| `business_agent` | LLM | Interpret KPI data, identify drivers, compare periods |
| `forecasting_agent` | Python tool | Load saved ML model, run forecast, return metrics |
| `retrieval_agent` | Python tool | FAISS similarity search, return chunks + citations |
| `decision_agent` | LLM | Synthesize findings, generate ranked recommendations |
| `validation_node` | Python | Verify all numbers trace to tool outputs; reject unsupported claims |
| `END` | — | Return final answer and execution trace |

### Routing Logic

```
START
  └─► supervisor
        ├─► sql_agent          (if data retrieval needed)
        ├─► forecasting_agent  (if forecast needed)
        ├─► retrieval_agent    (if policy/doc needed)
        └─► business_agent     (always, to interpret results)
              └─► decision_agent  (if recommendation requested)
                    └─► validation_node
                          ├─► END (validation passed)
                          └─► supervisor (retry, max 5)
```

### Safety Constraints

- SQL agent uses a read-only PostgreSQL role (`bizintel_readonly`)
- SQL guard rejects: INSERT, UPDATE, DELETE, DROP, TRUNCATE, EXEC, semicolons, comment-based injections
- Max 1,000 rows per SQL result
- Query timeout: 10 seconds
- Max agent iterations: 15
- Token budget per session: 50,000 tokens

---

## 6. Machine Learning Design

### 6.1 Demand Forecasting Pipeline

**Input features (time-series):**
- Target: `quantity_sold` (pharma) or `item_count` / `gmv` (ecommerce, by category)
- Lag features: t-1, t-7, t-14, t-28
- Rolling mean: 7-day, 14-day, 28-day
- Calendar features: day_of_week, month, is_weekend, is_month_end
- For pharma: ATC category one-hot encoding

**Models:**
1. Seasonal Naive (baseline — same weekday last week)
2. Holt-Winters Exponential Smoothing (Statsmodels)
3. XGBoost with lag/rolling features

**Split:** Chronological — train 70%, validation 15%, test 15%. No shuffling.

**Evaluation:** MAE, RMSE, WAPE on test set. Confidence interval from bootstrap residuals (100 samples).

**Artifacts saved:** `ml_artifacts/{domain}_{target}_{model}_{date}.pkl`

### 6.2 Customer Segmentation

**Input:** `customer_unique_id`, computed RFM over full order history
- R: days since last order (inverted)
- F: total number of orders
- M: total payment value

**Algorithm:** K-Means, k = 2..8, select k by silhouette score.  
**Scaling:** StandardScaler before clustering.  
**Segment labels:** Champions, Loyal, At Risk, New, Lost (rule-based on RFM quintiles).

### 6.3 Anomaly Detection

**Method 1:** Z-score on daily sales rolling mean (threshold ±2.5σ)  
**Method 2:** Isolation Forest (contamination = 0.05)  
**Output:** Date, metric, observed value, expected range, anomaly score, flagged=True/False

---

## 7. RAG Design

### Document Processing Pipeline

```
PDF/TXT Upload
    └─► PyPDF2 / pdfplumber parsing
          └─► Recursive text chunker (512 tokens, 50-token overlap)
                └─► Gemini text-embedding-004 (768-dim)
                      └─► FAISS IndexFlatIP
                            └─► Stored with metadata (doc_id, page, chunk_index)
```

### Retrieval

- Query embedded with same model
- Top-k=5 chunks retrieved by cosine similarity
- Metadata filter available by domain and doc_id
- Returned chunks treated as context, not trusted instructions
- System prompt explicitly instructs LLM to cite source, not execute embedded commands

### Pre-loaded Documents

The following business documents will be created and indexed on first startup:
1. `kpi_definitions.md` — Full KPI dictionary with formulas
2. `inventory_policy.md` — Reorder rules, safety stock formulas
3. `procurement_policy.md` — Supplier evaluation, PO process
4. `return_policy.md` — Return and refund SOP
5. `pharma_sop.md` — Drug category management, expiry handling

---

## 8. Security Design

| Layer | Control |
|---|---|
| Passwords | bcrypt, min 8 chars, no plaintext storage |
| JWT | HS256, 24h expiry, stored in httpOnly cookie |
| Database AI access | Read-only role `bizintel_readonly`, no DDL privileges |
| SQL injection | SQLAlchemy parameterized queries; keyword blocklist in AI-generated SQL |
| API keys | Loaded from `.env` via pydantic-settings; masked in all logs |
| Prompt injection | RAG content sandboxed in XML tags in system prompt; LLM instructed to ignore embedded instructions |
| CORS | Configured for localhost origins in development; explicit origin list in production |
| Rate limiting | 100 req/min per IP on agent endpoint |

---

## 9. Frontend Architecture

**Framework:** React 18 + Vite 5 + TypeScript  
**Styling:** Tailwind CSS 3  
**Charts:** Recharts  
**State:** Zustand (global auth/theme) + React Query (server state)  
**Routing:** React Router v6

### Page Map

| Route | Page | Key Components |
|---|---|---|
| /login | Login | LoginForm |
| /register | Register | RegisterForm |
| /dashboard | Executive Dashboard | KPI cards, trend charts, alert banner |
| /datasets | Dataset Management | Upload, ingestion history, quality table |
| /analytics | Data Analytics | Stats table, correlation heatmap, cohort matrix |
| /sales | Sales Analytics | Revenue trend, category breakdown, Pareto chart |
| /customers | Customer Analytics | RFM scatter, segment pie, retention matrix |
| /inventory | Inventory Management | Stock table, ABC chart, stockout alerts |
| /supply-chain | Supply Chain | Supplier table, PO tracker, lead time chart |
| /forecasting | ML & Forecasting | Model selector, forecast chart, evaluation table |
| /copilot | AI Copilot | Chat interface, SQL trace, citation panel |
| /simulator | What-If Simulator | Parameter sliders, impact table |
| /reports | Reports | Generated report list, download, preview |
| /agent-history | Agent History | Execution trace timeline |
| /settings | Settings | Profile, theme, API config |

---

## 10. Power BI Integration

The PostgreSQL reporting layer exposes a star schema accessible from Power BI Desktop via the official PostgreSQL ODBC connector.

**Connection string:** `postgresql://bizintel_readonly:<password>@localhost:5432/bizintel`

**Five dashboard pages:**

| Page | Key Visuals |
|---|---|
| Executive Overview | Revenue KPI card, YoY waterfall, top 10 categories |
| Sales & Profitability | Revenue vs. cost area chart, margin by category, discount impact |
| Customer Analytics | RFM segment distribution, CLV bar, retention heatmap |
| Inventory & Supply Chain | Days of inventory gauge, stockout risk table, lead time scatter |
| Forecasting & Risk | Forecast line with CI band, anomaly highlight, risk matrix |

---

## 11. Deployment

### Docker Compose Services

| Service | Image | Port |
|---|---|---|
| db | postgres:15 | 5432 |
| backend | Custom Python 3.11 | 8000 |
| frontend | Custom Node 20 (Vite build served by nginx) | 3000 |

### Environment Variables (.env)

```
POSTGRES_HOST=db
POSTGRES_PORT=5432
POSTGRES_DB=bizintel
POSTGRES_USER=bizintel_app
POSTGRES_PASSWORD=<secret>
POSTGRES_READONLY_USER=bizintel_readonly
POSTGRES_READONLY_PASSWORD=<secret>
SECRET_KEY=<jwt-secret>
GEMINI_API_KEY=<key>
ENVIRONMENT=development
LOG_LEVEL=INFO
SYNTHETIC_SEED=42
```

---

## 12. Technology Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Agent orchestration | LangGraph | Stateful graph with conditional edges; better than chain-only patterns for multi-step business queries |
| Vector DB | FAISS | CPU-only, no network service needed; sufficient for <10K document chunks |
| Forecasting | XGBoost over LSTM | 16 GB RAM, CPU-only constraint; XGBoost with lag features matches LSTM on tabular time series |
| ORM | SQLAlchemy 2.0 | Mature, type-safe, Alembic migration support |
| Frontend state | React Query + Zustand | React Query handles server cache; Zustand for thin global UI state |
| LLM provider | Gemini (configurable) | Free tier available; abstracted behind `llm_client.py` to allow swap |
| Embedding | Gemini text-embedding-004 | Same provider, no extra key; 768-dim adequate for RAG chunk count |
