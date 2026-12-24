-- =============================================================================
-- BizIntel AI — PostgreSQL Schema DDL
-- File: analytics/sql/01_schemas_and_tables.sql
-- Creates all schemas, tables, indexes, and constraints.
-- Run once on a fresh database: psql -d bizintel -f 01_schemas_and_tables.sql
-- =============================================================================

-- ─── Create schemas ───────────────────────────────────────────────────────────
CREATE SCHEMA IF NOT EXISTS ecommerce;
CREATE SCHEMA IF NOT EXISTS pharma;
CREATE SCHEMA IF NOT EXISTS synthetic;
CREATE SCHEMA IF NOT EXISTS system_log;
CREATE SCHEMA IF NOT EXISTS analytics;

-- ─── ECOMMERCE SCHEMA ─────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS ecommerce.customers (
    customer_id         VARCHAR(32) PRIMARY KEY,
    customer_unique_id  VARCHAR(32) NOT NULL,
    zip_code_prefix     VARCHAR(8),
    city                VARCHAR(100),
    state               CHAR(2)
);
CREATE INDEX IF NOT EXISTS ix_ec_cust_uid   ON ecommerce.customers (customer_unique_id);
CREATE INDEX IF NOT EXISTS ix_ec_cust_state ON ecommerce.customers (state);

CREATE TABLE IF NOT EXISTS ecommerce.orders (
    order_id                        VARCHAR(32) PRIMARY KEY,
    customer_id                     VARCHAR(32) NOT NULL REFERENCES ecommerce.customers(customer_id),
    order_status                    VARCHAR(20),
    order_purchase_timestamp        TIMESTAMP,
    order_approved_at               TIMESTAMP,
    order_delivered_carrier_date    TIMESTAMP,
    order_delivered_customer_date   TIMESTAMP,
    order_estimated_delivery_date   TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_ec_orders_purchase ON ecommerce.orders (order_purchase_timestamp);
CREATE INDEX IF NOT EXISTS ix_ec_orders_customer ON ecommerce.orders (customer_id);
CREATE INDEX IF NOT EXISTS ix_ec_orders_status   ON ecommerce.orders (order_status);

CREATE TABLE IF NOT EXISTS ecommerce.products (
    product_id                  VARCHAR(32) PRIMARY KEY,
    product_category_name       VARCHAR(100),
    product_category_name_en    VARCHAR(100),
    product_name_length         SMALLINT,
    product_description_length  SMALLINT,
    product_photos_qty          SMALLINT,
    product_weight_g            INTEGER,
    product_length_cm           SMALLINT,
    product_height_cm           SMALLINT,
    product_width_cm            SMALLINT
);
CREATE INDEX IF NOT EXISTS ix_ec_products_cat ON ecommerce.products (product_category_name_en);

CREATE TABLE IF NOT EXISTS ecommerce.sellers (
    seller_id       VARCHAR(32) PRIMARY KEY,
    zip_code_prefix VARCHAR(8),
    city            VARCHAR(100),
    state           CHAR(2)
);

CREATE TABLE IF NOT EXISTS ecommerce.order_items (
    order_id            VARCHAR(32) NOT NULL REFERENCES ecommerce.orders(order_id),
    order_item_id       SMALLINT    NOT NULL,
    product_id          VARCHAR(32) NOT NULL REFERENCES ecommerce.products(product_id),
    seller_id           VARCHAR(32) NOT NULL REFERENCES ecommerce.sellers(seller_id),
    shipping_limit_date TIMESTAMP,
    price               NUMERIC(10,2),
    freight_value       NUMERIC(10,2),
    PRIMARY KEY (order_id, order_item_id)
);
CREATE INDEX IF NOT EXISTS ix_ec_items_product ON ecommerce.order_items (product_id);
CREATE INDEX IF NOT EXISTS ix_ec_items_seller  ON ecommerce.order_items (seller_id);

CREATE TABLE IF NOT EXISTS ecommerce.order_payments (
    order_id             VARCHAR(32) NOT NULL REFERENCES ecommerce.orders(order_id),
    payment_sequential   SMALLINT    NOT NULL,
    payment_type         VARCHAR(20),
    payment_installments SMALLINT,
    payment_value        NUMERIC(10,2),
    PRIMARY KEY (order_id, payment_sequential)
);

CREATE TABLE IF NOT EXISTS ecommerce.order_reviews (
    review_id               VARCHAR(32) PRIMARY KEY,
    order_id                VARCHAR(32) NOT NULL REFERENCES ecommerce.orders(order_id),
    review_score            SMALLINT    CHECK (review_score BETWEEN 1 AND 5),
    review_comment_title    TEXT,
    review_comment_message  TEXT,
    review_creation_date    TIMESTAMP,
    review_answer_timestamp TIMESTAMP
);
CREATE INDEX IF NOT EXISTS ix_ec_reviews_order ON ecommerce.order_reviews (order_id);

CREATE TABLE IF NOT EXISTS ecommerce.geolocations (
    zip_code_prefix VARCHAR(8) PRIMARY KEY,
    lat             DOUBLE PRECISION,
    lng             DOUBLE PRECISION,
    city            VARCHAR(100),
    state           CHAR(2)
);

-- ─── PHARMA SCHEMA ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS pharma.drug_categories (
    atc_code    VARCHAR(10) PRIMARY KEY,
    atc_name    VARCHAR(200),
    description TEXT
);

CREATE TABLE IF NOT EXISTS pharma.daily_sales (
    sale_date     DATE        NOT NULL,
    atc_code      VARCHAR(10) NOT NULL REFERENCES pharma.drug_categories(atc_code),
    quantity_sold NUMERIC(12,4),
    year          SMALLINT,
    month         SMALLINT,
    weekday_name  VARCHAR(12),
    PRIMARY KEY (sale_date, atc_code)
);
CREATE INDEX IF NOT EXISTS ix_ph_daily_date ON pharma.daily_sales (sale_date);

CREATE TABLE IF NOT EXISTS pharma.monthly_sales (
    sale_month    DATE        NOT NULL,  -- first day of month
    atc_code      VARCHAR(10) NOT NULL REFERENCES pharma.drug_categories(atc_code),
    quantity_sold NUMERIC(12,4),
    PRIMARY KEY (sale_month, atc_code)
);

CREATE TABLE IF NOT EXISTS pharma.weekly_sales (
    week_start_date DATE        NOT NULL,
    atc_code        VARCHAR(10) NOT NULL REFERENCES pharma.drug_categories(atc_code),
    quantity_sold   NUMERIC(12,4),
    PRIMARY KEY (week_start_date, atc_code)
);

CREATE TABLE IF NOT EXISTS pharma.hourly_sales (
    sale_datetime TIMESTAMP   NOT NULL,
    atc_code      VARCHAR(10) NOT NULL REFERENCES pharma.drug_categories(atc_code),
    quantity_sold NUMERIC(12,4),
    year          SMALLINT,
    month         SMALLINT,
    hour          SMALLINT,
    PRIMARY KEY (sale_datetime, atc_code)
);

-- ─── SYNTHETIC SCHEMA ─────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS synthetic.suppliers (
    supplier_id        VARCHAR(20) PRIMARY KEY,
    supplier_name      VARCHAR(200),
    country            VARCHAR(100),
    domain             VARCHAR(20),    -- ecommerce | pharma
    avg_lead_days      SMALLINT,
    min_lead_days      SMALLINT,
    max_lead_days      SMALLINT,
    reliability_score  NUMERIC(5,3),
    payment_terms_days SMALLINT,
    is_synthetic       BOOLEAN DEFAULT TRUE,
    synthetic_seed     INTEGER,
    generated_at       DATE
);

CREATE TABLE IF NOT EXISTS synthetic.product_costs (
    id             SERIAL PRIMARY KEY,
    product_id     VARCHAR(32) NOT NULL REFERENCES ecommerce.products(product_id),
    unit_cost_brl  NUMERIC(10,2),
    cost_ratio     NUMERIC(6,4),
    supplier_id    VARCHAR(20),
    effective_from DATE,
    currency       VARCHAR(5)  DEFAULT 'BRL',
    is_synthetic   BOOLEAN     DEFAULT TRUE,
    synthetic_seed INTEGER,
    generated_at   DATE,
    note           TEXT
);
CREATE INDEX IF NOT EXISTS ix_syn_costs_product ON synthetic.product_costs (product_id);

CREATE TABLE IF NOT EXISTS synthetic.order_item_discounts (
    id             SERIAL PRIMARY KEY,
    order_id       VARCHAR(32) NOT NULL,
    order_item_id  SMALLINT    NOT NULL,
    product_id     VARCHAR(32),
    discount_pct   NUMERIC(5,2),
    discount_brl   NUMERIC(10,2),
    is_synthetic   BOOLEAN DEFAULT TRUE,
    synthetic_seed INTEGER,
    generated_at   DATE,
    note           TEXT,
    UNIQUE (order_id, order_item_id)
);

CREATE TABLE IF NOT EXISTS synthetic.inventory_snapshots (
    id                  SERIAL PRIMARY KEY,
    product_id          VARCHAR(32) NOT NULL REFERENCES ecommerce.products(product_id),
    snapshot_date       DATE        NOT NULL,
    opening_stock       NUMERIC(12,2),
    receipts            NUMERIC(12,2),
    units_sold          NUMERIC(12,2),
    simulated_waste     NUMERIC(12,2),
    closing_stock       NUMERIC(12,2),
    reorder_point       NUMERIC(12,2),
    safety_stock        NUMERIC(12,2),
    unit_cost_brl       NUMERIC(10,2),
    inventory_value_brl NUMERIC(14,2),
    is_synthetic        BOOLEAN DEFAULT TRUE,
    synthetic_seed      INTEGER,
    generated_at        DATE,
    note                TEXT,
    UNIQUE (product_id, snapshot_date)
);
CREATE INDEX IF NOT EXISTS ix_syn_inv_snap_date ON synthetic.inventory_snapshots (snapshot_date);

CREATE TABLE IF NOT EXISTS synthetic.purchase_orders (
    po_id             VARCHAR(20) PRIMARY KEY,
    product_id        VARCHAR(50),    -- product_id or atc_code
    supplier_id       VARCHAR(20),
    domain            VARCHAR(20),
    order_date        DATE,
    expected_delivery DATE,
    actual_delivery   DATE,
    quantity          NUMERIC(12,4),
    unit_cost         NUMERIC(10,4),
    total_cost        NUMERIC(14,4),
    status            VARCHAR(20),
    is_synthetic      BOOLEAN DEFAULT TRUE,
    synthetic_seed    INTEGER,
    generated_at      DATE,
    note              TEXT
);
CREATE INDEX IF NOT EXISTS ix_syn_po_domain ON synthetic.purchase_orders (domain);
CREATE INDEX IF NOT EXISTS ix_syn_po_date   ON synthetic.purchase_orders (order_date);

CREATE TABLE IF NOT EXISTS synthetic.pharma_inventory (
    id                      SERIAL PRIMARY KEY,
    atc_code                VARCHAR(10) NOT NULL,
    inventory_date          DATE        NOT NULL,
    opening_stock           NUMERIC(12,4),
    receipts                NUMERIC(12,4),
    observed_sales          NUMERIC(12,4),
    simulated_expiry_waste  NUMERIC(12,4),
    closing_stock           NUMERIC(12,4),
    reorder_point           NUMERIC(12,4),
    safety_stock            NUMERIC(12,4),
    unit_cost_eur           NUMERIC(10,4),
    inventory_value_eur     NUMERIC(14,4),
    is_synthetic            BOOLEAN DEFAULT TRUE,
    synthetic_seed          INTEGER,
    generated_at            DATE,
    note                    TEXT,
    UNIQUE (atc_code, inventory_date)
);
CREATE INDEX IF NOT EXISTS ix_syn_ph_inv_date ON synthetic.pharma_inventory (inventory_date);

CREATE TABLE IF NOT EXISTS synthetic.pharma_batches (
    batch_id          VARCHAR(20) PRIMARY KEY,
    atc_code          VARCHAR(10) NOT NULL,
    batch_number      VARCHAR(50),
    receipt_date      DATE,
    manufacture_date  DATE,
    expiry_date       DATE,
    initial_quantity  NUMERIC(12,4),
    is_synthetic      BOOLEAN DEFAULT TRUE,
    synthetic_seed    INTEGER,
    generated_at      DATE,
    note              TEXT
);
CREATE INDEX IF NOT EXISTS ix_syn_batch_expiry ON synthetic.pharma_batches (expiry_date);

CREATE TABLE IF NOT EXISTS synthetic.pharma_product_pricing (
    atc_code         VARCHAR(10) PRIMARY KEY,
    atc_name         VARCHAR(200),
    unit_cost_eur    NUMERIC(10,3),
    unit_price_eur   NUMERIC(10,3),
    gross_margin_pct NUMERIC(5,2),
    currency         VARCHAR(5)  DEFAULT 'EUR',
    is_synthetic     BOOLEAN DEFAULT TRUE,
    synthetic_seed   INTEGER,
    generated_at     DATE,
    note             TEXT
);

CREATE TABLE IF NOT EXISTS synthetic.business_targets (
    id             SERIAL PRIMARY KEY,
    domain         VARCHAR(20)  NOT NULL,
    target_year    SMALLINT     NOT NULL,
    target_month   SMALLINT     NOT NULL,
    atc_code       VARCHAR(10),  -- pharma only
    metric_name    VARCHAR(100) NOT NULL,
    target_value   NUMERIC(14,4),
    is_synthetic   BOOLEAN DEFAULT TRUE,
    synthetic_seed INTEGER,
    generated_at   DATE,
    note           TEXT,
    UNIQUE (domain, target_year, target_month, metric_name, atc_code)
);

CREATE TABLE IF NOT EXISTS synthetic.operational_costs (
    id                  SERIAL PRIMARY KEY,
    cost_month          DATE    NOT NULL,
    state               CHAR(2) NOT NULL,
    warehouse_rent_brl  NUMERIC(10,2),
    warehouse_utilities NUMERIC(10,2),
    logistics_staff_brl NUMERIC(10,2),
    packaging_brl       NUMERIC(10,2),
    other_opex_brl      NUMERIC(10,2),
    is_synthetic        BOOLEAN DEFAULT TRUE,
    synthetic_seed      INTEGER,
    generated_at        DATE,
    note                TEXT,
    UNIQUE (cost_month, state)
);

-- ─── SYSTEM SCHEMA ────────────────────────────────────────────────────────────

CREATE TABLE IF NOT EXISTS system_log.users (
    user_id         SERIAL PRIMARY KEY,
    email           VARCHAR(255) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name       VARCHAR(200),
    role            VARCHAR(20)  NOT NULL DEFAULT 'analyst',
    created_at      TIMESTAMP    DEFAULT NOW(),
    is_active       BOOLEAN      DEFAULT TRUE
);

CREATE TABLE IF NOT EXISTS system_log.ingestion_log (
    log_id        SERIAL PRIMARY KEY,
    user_id       INTEGER REFERENCES system_log.users(user_id),
    file_name     VARCHAR(255),
    domain        VARCHAR(20),
    table_name    VARCHAR(100),
    rows_inserted INTEGER DEFAULT 0,
    rows_skipped  INTEGER DEFAULT 0,
    status        VARCHAR(20),
    error_message TEXT,
    ingested_at   TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS system_log.agent_execution_log (
    execution_id SERIAL PRIMARY KEY,
    user_id      INTEGER REFERENCES system_log.users(user_id),
    session_id   VARCHAR(64),
    question     TEXT,
    nodes_visited JSONB,
    tool_calls    JSONB,
    final_answer  TEXT,
    tokens_used   INTEGER DEFAULT 0,
    latency_ms    INTEGER DEFAULT 0,
    created_at    TIMESTAMP DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS system_log.documents (
    doc_id          SERIAL PRIMARY KEY,
    user_id         INTEGER REFERENCES system_log.users(user_id),
    file_name       VARCHAR(255),
    domain          VARCHAR(20),
    chunk_count     INTEGER DEFAULT 0,
    uploaded_at     TIMESTAMP DEFAULT NOW(),
    faiss_index_key VARCHAR(100)
);
