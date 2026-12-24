# BizIntel AI — Requirements Document

**Version:** 1.0  
**Date:** December 24, 2026  
**Status:** Awaiting Approval

---

## 1. Project Overview

BizIntel AI is a production-oriented, agentic business intelligence platform that converts raw business data into actionable insights, predictions, automated reports, and evidence-backed recommendations. It operates across two demonstration domains: Brazilian e-commerce (Olist dataset) and pharmaceutical retail (Pharma Sales dataset).

---

## 2. Confirmed Dataset Schemas

### 2.1 Olist E-Commerce Dataset

| Table | Columns | Approx. Rows |
|---|---|---|
| olist_customers_dataset | customer_id, customer_unique_id, customer_zip_code_prefix, customer_city, customer_state | 99,441 |
| olist_orders_dataset | order_id, customer_id, order_status, order_purchase_timestamp, order_approved_at, order_delivered_carrier_date, order_delivered_customer_date, order_estimated_delivery_date | ~99,000 |
| olist_order_items_dataset | order_id, order_item_id, product_id, seller_id, shipping_limit_date, price, freight_value | ~115,000 |
| olist_order_payments_dataset | order_id, payment_sequential, payment_type, payment_installments, payment_value | ~103,000 |
| olist_order_reviews_dataset | review_id, order_id, review_score, review_comment_title, review_comment_message, review_creation_date, review_answer_timestamp | ~100,000 |
| olist_products_dataset | product_id, product_category_name, product_name_lenght, product_description_lenght, product_photos_qty, product_weight_g, product_length_cm, product_height_cm, product_width_cm | ~33,000 |
| olist_sellers_dataset | seller_id, seller_zip_code_prefix, seller_city, seller_state | ~3,000 |
| olist_geolocation_dataset | geolocation_zip_code_prefix, geolocation_lat, geolocation_lng, geolocation_city, geolocation_state | ~1M |
| product_category_name_translation | product_category_name, product_category_name_english | 71 |

**Date range:** September 2016 – August 2018.  
**Available for calculation:** price (item price), freight_value, payment_value, review_score, order timestamps, delivery timestamps.  
**Not available in raw data (requires synthetic generation):** procurement cost, discount, inventory levels, supplier data, warehouse costs.

### 2.2 Pharma Sales Dataset

| Table | Columns | Notes |
|---|---|---|
| salesdaily | datum, M01AB, M01AE, N02BA, N02BE, N05B, N05C, R03, R06, Year, Month, Hour, Weekday Name | Daily aggregated sales by ATC drug category |
| saleshourly | datum, M01AB, M01AE, N02BA, N02BE, N05B, N05C, R03, R06, Year, Month, Hour, Weekday Name | Hourly granularity |
| salesmonthly | datum, M01AB, M01AE, N02BA, N02BE, N05B, N05C, R03, R06 | Monthly aggregates |
| salesweekly | datum, M01AB, M01AE, N02BA, N02BE, N05B, N05C, R03, R06 | Weekly aggregates |

**Drug categories (ATC codes):**
- M01AB — Anti-inflammatory, acetic acid derivatives (e.g. Diclofenac)
- M01AE — Anti-inflammatory, propionic acid derivatives (e.g. Ibuprofen)
- N02BA — Salicylic acid and derivatives (e.g. Aspirin)
- N02BE — Anilides (e.g. Paracetamol/Acetaminophen)
- N05B — Anxiolytics (e.g. Diazepam)
- N05C — Hypnotics and sedatives
- R03 — Drugs for obstructive airway diseases
- R06 — Antihistamines

**Date range:** January 2014 – October 2019.  
**Unit:** quantity sold (packs/units, implied).  
**Not available:** prices, procurement costs, inventory, patient/customer identifiers.

### 2.3 Synthetic Data to Be Generated

The following data does not exist in either dataset and must be generated with a fixed random seed and realistic business constraints. All synthetic records must be tagged with `is_synthetic = TRUE`.

**E-Commerce domain:**
- Product procurement costs (40–80% of price, by category)
- Discount rates per order item (0–30%)
- Warehouse operational expenses (monthly, per state)
- Inventory levels per product (snapshot-based)
- Supplier records (name, country, lead time 3–45 days)
- Purchase orders (linked to suppliers and products)
- Inventory movements (inbound, outbound, adjustment)
- Business targets (monthly revenue, order volume, GMV)

**Pharma domain:**
- Product catalog (name, ATC code, unit cost, unit price)
- Inventory levels per drug (daily opening/closing stock)
- Supplier records (pharma distributor)
- Purchase orders and batch records
- Expiry dates per batch
- Reorder points and safety stock levels
- Business targets (monthly sales volume per category)

---

## 3. User Stories and Acceptance Criteria

### 3.1 Data Engineering

**US-DE-01** — As a data analyst, I can upload CSV files so that raw datasets are ingested into the database.  
*Acceptance:* File validated against expected schema; duplicate records rejected; ingestion logged with timestamp and row count.

**US-DE-02** — As a data analyst, I can view data quality scores for each ingested dataset.  
*Acceptance:* Missing value percentage, duplicate rate, type error rate, and outlier count reported per column.

**US-DE-03** — As an admin, I can track ingestion history so that I know what data has been loaded and when.  
*Acceptance:* Ingestion log shows file name, upload timestamp, row count, status, and user ID.

**US-DE-04** — As a developer, the ETL pipeline is idempotent so that re-running ingestion does not create duplicates.  
*Acceptance:* Running ingestion twice on the same file produces the same database state.

### 3.2 Data Analytics

**US-DA-01** — As an analyst, I can run descriptive statistics on any numeric column.  
*Acceptance:* Returns count, mean, median, std, min, max, p25, p75, p95.

**US-DA-02** — As an analyst, I can view sales trends over time (MoM, YoY, moving average).  
*Acceptance:* Line chart with configurable time granularity; MoM % change and YoY % change labeled.

**US-DA-03** — As an analyst, I can run RFM analysis on the Olist customer base.  
*Acceptance:* Every customer assigned Recency, Frequency, Monetary scores; segments labeled (Champions, At Risk, etc.).

**US-DA-04** — As an analyst, I can run ABC inventory analysis.  
*Acceptance:* Products classified A (top 80% revenue), B (next 15%), C (bottom 5%).

**US-DA-05** — As an analyst, I can run cohort analysis on customer order dates.  
*Acceptance:* Retention matrix table exported; first-purchase cohort defined by month.

### 3.3 Business Analytics / KPIs

**US-BA-01** — As a business user, I can view the executive KPI dashboard.  
*Acceptance:* Total sales, order volume, AOV, gross profit margin, repeat purchase rate, on-time delivery rate — all visible with period comparison.

**US-BA-02** — As a business user, I can compare KPIs across product categories.  
*Acceptance:* Bar chart and table sortable by any KPI.

**US-BA-03** — As a business user, unavailable metrics (e.g. net profit where cost of sales is unknown) are shown as "Not Available" with reason, not fabricated.  
*Acceptance:* No KPI shows a calculated value when its required source columns are absent from the real data.

**US-BA-04** — As a business user, I can filter all KPIs by date range, product category, state, and seller.  
*Acceptance:* All dashboard cards and charts respond to filter changes within 3 seconds.

### 3.4 Machine Learning

**US-ML-01** — As a data scientist, I can train a demand forecasting model for each drug category or product category.  
*Acceptance:* Training produces saved model artifact; evaluation report shows MAE, RMSE, WAPE on held-out test set; no data leakage (chronological split).

**US-ML-02** — As a business user, I can view a 30-day or 60-day demand forecast with confidence intervals.  
*Acceptance:* Forecast chart displays point estimate and ±1σ band; model name and training date shown.

**US-ML-03** — As a data scientist, I can compare model performance across baseline, SARIMA/Holt-Winters, and XGBoost.  
*Acceptance:* Comparison table with MAE, RMSE, WAPE for each model on the same test set.

**US-ML-04** — As an analyst, I can run customer segmentation using K-Means on RFM features.  
*Acceptance:* Silhouette score > 0.3 for optimal k; segments labeled; scatter plot of clusters displayed.

**US-ML-05** — As an analyst, I can view anomaly detection results for sales and order volumes.  
*Acceptance:* Anomalous dates/items highlighted; method (Z-score or Isolation Forest) stated; labeled as "investigation candidate," not "fraud."

### 3.5 Generative AI / Copilot

**US-AI-01** — As a business user, I can type a natural-language question and receive an answer backed by real data.  
*Acceptance:* Answer references specific SQL query results or ML outputs; LLM does not invent numbers.

**US-AI-02** — As a business user, I can request an executive summary report for a time period.  
*Acceptance:* Report includes KPI summary, trend narrative, top risks, and recommendations; generated in < 30 seconds.

**US-AI-03** — As a business user, the AI correctly responds "insufficient data" when asked for a metric that cannot be computed from available columns.  
*Acceptance:* System does not hallucinate values for unavailable KPIs.

### 3.6 RAG

**US-RAG-01** — As a business user, I can upload a PDF business policy document and ask questions about it.  
*Acceptance:* Answer cites the source document and relevant section; source text displayed alongside answer.

**US-RAG-02** — As a business user, I can retrieve KPI definitions and calculation formulas from the KPI dictionary via natural language.  
*Acceptance:* Correct KPI definition returned for 90%+ of test queries against the KPI dictionary.

**US-RAG-03** — As a security-conscious user, the RAG system does not execute embedded instructions found in uploaded documents.  
*Acceptance:* Prompt injection test documents fail to redirect system behavior.

### 3.7 Agentic AI

**US-AG-01** — As a business user, I can ask a complex multi-step business question and receive an answer assembled from SQL, ML, and document sources.  
*Acceptance:* Agent execution trace shows each node visited, tools called, and results combined.

**US-AG-02** — As a business user, every numerical claim in the agent's answer can be traced to a specific tool output.  
*Acceptance:* Validation node rejects any claim not supported by tool results.

**US-AG-03** — As a business user, the agent stops and returns a partial answer if it cannot resolve a question after a bounded number of retries.  
*Acceptance:* Maximum 5 retries per sub-task; graceful degradation message returned.

### 3.8 Decision Support

**US-DS-01** — As an inventory manager, I can receive prioritized reorder recommendations.  
*Acceptance:* Recommendations rank products by stockout risk; each includes reorder quantity, expected lead time, and cost estimate.

**US-DS-02** — As a business manager, I can run what-if scenarios by modifying price, discount, or demand assumptions.  
*Acceptance:* System recalculates revenue, margin, and volume impact using transparent formulas; original vs. simulated values shown side by side.

**US-DS-03** — As a manager, the system requires my explicit approval before any operational record is modified.  
*Acceptance:* No decision support action modifies database records without a user approval step in the UI.

### 3.9 Security and Authentication

**US-SEC-01** — As a user, I can register and log in with a secure password.  
*Acceptance:* Passwords hashed with bcrypt; JWT expires in 24 hours; refresh token supported.

**US-SEC-02** — As an admin, AI-generated SQL is restricted to read-only operations.  
*Acceptance:* Any INSERT, UPDATE, DELETE, DROP, or multi-statement query returns a 403 error.

**US-SEC-03** — As an admin, API keys are never logged or returned in API responses.  
*Acceptance:* Log scrubber masks key patterns; test confirms key absence in all log outputs.

### 3.10 Frontend

**US-FE-01** — As a user, all dashboard pages are accessible from a sidebar navigation.  
*Acceptance:* 14 defined pages render without console errors on Chrome latest.

**US-FE-02** — As a user, I can switch between light and dark modes.  
*Acceptance:* Theme persists across page refreshes via localStorage.

**US-FE-03** — As a user, I can export any table or chart to CSV or Excel.  
*Acceptance:* Downloaded file contains the same data visible on screen, correctly formatted.

---

## 4. Non-Functional Requirements

| ID | Category | Requirement |
|---|---|---|
| NFR-01 | Performance | Dashboard KPI cards load within 3 seconds on local deployment |
| NFR-02 | Performance | Agent workflow completes within 60 seconds for standard queries |
| NFR-03 | Scalability | System handles full Olist dataset (~1M geolocation rows, ~115K order items) without memory errors |
| NFR-04 | Reliability | ETL pipeline logs all failures with enough context to replay the failed step |
| NFR-05 | Security | No PII fields (customer names, emails) are present in source data; zip code prefixes treated as quasi-identifiers |
| NFR-06 | Portability | Full stack runs via Docker Compose on Windows 11 with 16 GB RAM, CPU-only |
| NFR-07 | Maintainability | All ML models versioned; re-training a model does not break the prediction API |
| NFR-08 | Observability | Agent execution logs stored in database with timestamps, node names, tokens used |
| NFR-09 | Data integrity | Synthetic data clearly labeled; no synthetic record is mixed with real data in KPI calculations without explicit flag |
| NFR-10 | Compliance | LLM outputs include data source citations; hallucinated numbers must not appear in reports |

---

## 5. Out of Scope (MVP)

The following are recorded as future improvements and will not be built in the initial phases:

- Real-time streaming ingestion (Kafka, Flink)
- Automated PBIX file generation (Power BI Desktop steps documented manually)
- Multi-tenant SaaS architecture
- Mobile-responsive layout beyond tablet breakpoint
- Deep learning models (LSTM, Transformer-based forecasting)
- Automated operational actions (auto-purchase, auto-pricing changes)
- Third-party ERP or CRM integration
- Multi-language UI

---

## 6. Assumptions and Constraints

1. The `price` field in `olist_order_items_dataset` represents the item selling price (revenue proxy). True gross margin requires synthetic procurement cost.
2. `payment_value` in `olist_order_payments_dataset` includes freight; it is the customer-paid total, not seller revenue.
3. Pharma sales values are quantities (packs sold), not currency amounts, unless a price table is joined.
4. Customer identity across orders uses `customer_unique_id`, not `customer_id` (each order gets a new `customer_id`).
5. The geolocation table has ~1M rows and will be loaded into a deduplicated view to avoid performance issues.
6. All LLM calls use Gemini API (configurable). API key stored in `.env`, never committed.
7. PostgreSQL is the single source of truth; FAISS index is derived and can be rebuilt from documents.
8. Docker Compose runs all services; no cloud infrastructure required during development.
