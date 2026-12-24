-- =============================================================================
-- BizIntel AI — PostgreSQL ETL Load Statements
-- File: analytics/sql/04_etl_load.sql
-- Run after creating tables (01_schemas_and_tables.sql).
-- Uses PostgreSQL COPY command for fast CSV ingestion.
-- Replace <PROJECT_ROOT> with the absolute path to your project root.
-- =============================================================================

-- ─── Seed Pharma Drug Categories ─────────────────────────────────────────────
INSERT INTO pharma.drug_categories (atc_code, atc_name, description)
VALUES
  ('M01AB', 'Anti-inflammatory Acetic Acid Derivatives',
   'Non-steroidal anti-inflammatory drugs — acetic acid derivatives (e.g. Diclofenac).'),
  ('M01AE', 'Anti-inflammatory Propionic Acid Derivatives',
   'Non-steroidal anti-inflammatory drugs — propionic acid derivatives (e.g. Ibuprofen).'),
  ('N02BA', 'Salicylic Acid and Derivatives',
   'Analgesics and antipyretics — salicylates (e.g. Aspirin).'),
  ('N02BE', 'Anilides',
   'Analgesics and antipyretics — anilide compounds (e.g. Paracetamol/Acetaminophen).'),
  ('N05B',  'Anxiolytics',
   'Psycholeptics — anxiolytics including benzodiazepines (e.g. Diazepam).'),
  ('N05C',  'Hypnotics and Sedatives',
   'Psycholeptics — hypnotics and sedatives.'),
  ('R03',   'Drugs for Obstructive Airway Diseases',
   'Respiratory system — bronchodilators and anti-inflammatory agents (e.g. Salbutamol).'),
  ('R06',   'Antihistamines for Systemic Use',
   'Respiratory system — antihistamines (e.g. Cetirizine).')
ON CONFLICT (atc_code) DO NOTHING;


-- ─── Load Olist Data ──────────────────────────────────────────────────────────
-- Note: COPY requires superuser or the pg_read_server_files role.
-- Adjust file paths for your OS. Use forward slashes even on Windows.
-- If COPY fails, use \copy in psql (runs client-side):
--   \copy ecommerce.customers FROM '...path...' CSV HEADER

COPY ecommerce.customers (customer_id, customer_unique_id,
    zip_code_prefix, city, state)
FROM '<PROJECT_ROOT>/data/raw/olist/olist_customers_dataset.csv'
CSV HEADER;

COPY ecommerce.sellers (seller_id, zip_code_prefix, city, state)
FROM '<PROJECT_ROOT>/data/raw/olist/olist_sellers_dataset.csv'
CSV HEADER;

-- Load products (without English category — updated below)
COPY ecommerce.products (product_id, product_category_name,
    product_name_length, product_description_length, product_photos_qty,
    product_weight_g, product_length_cm, product_height_cm, product_width_cm)
FROM '<PROJECT_ROOT>/data/raw/olist/olist_products_dataset.csv'
CSV HEADER;

-- Update English category names from translation file
-- (Requires a temp table since COPY can't directly update)
CREATE TEMP TABLE _cat_trans (pt VARCHAR(100), en VARCHAR(100));
COPY _cat_trans FROM '<PROJECT_ROOT>/data/raw/olist/product_category_name_translation.csv'
CSV HEADER;
UPDATE ecommerce.products p
   SET product_category_name_en = t.en
  FROM _cat_trans t
 WHERE p.product_category_name = t.pt;
DROP TABLE _cat_trans;

-- Load geolocation (deduplicated)
CREATE TEMP TABLE _geo_raw (
    zip_code_prefix VARCHAR(8), lat DOUBLE PRECISION, lng DOUBLE PRECISION,
    city VARCHAR(100), state CHAR(2)
);
COPY _geo_raw FROM '<PROJECT_ROOT>/data/raw/olist/olist_geolocation_dataset.csv'
CSV HEADER;
INSERT INTO ecommerce.geolocations (zip_code_prefix, lat, lng, city, state)
SELECT DISTINCT ON (zip_code_prefix) zip_code_prefix, lat, lng, city, state
FROM _geo_raw
ORDER BY zip_code_prefix
ON CONFLICT (zip_code_prefix) DO NOTHING;
DROP TABLE _geo_raw;

COPY ecommerce.orders (order_id, customer_id, order_status,
    order_purchase_timestamp, order_approved_at,
    order_delivered_carrier_date, order_delivered_customer_date,
    order_estimated_delivery_date)
FROM '<PROJECT_ROOT>/data/raw/olist/olist_orders_dataset.csv'
CSV HEADER;

COPY ecommerce.order_items (order_id, order_item_id, product_id, seller_id,
    shipping_limit_date, price, freight_value)
FROM '<PROJECT_ROOT>/data/raw/olist/olist_order_items_dataset.csv'
CSV HEADER;

COPY ecommerce.order_payments (order_id, payment_sequential, payment_type,
    payment_installments, payment_value)
FROM '<PROJECT_ROOT>/data/raw/olist/olist_order_payments_dataset.csv'
CSV HEADER;

-- Reviews: deduplicate on review_id (814 duplicates in source)
CREATE TEMP TABLE _reviews_raw (
    review_id VARCHAR(32), order_id VARCHAR(32),
    review_score SMALLINT,
    review_comment_title TEXT, review_comment_message TEXT,
    review_creation_date TIMESTAMP, review_answer_timestamp TIMESTAMP
);
COPY _reviews_raw FROM '<PROJECT_ROOT>/data/raw/olist/olist_order_reviews_dataset.csv'
CSV HEADER;
INSERT INTO ecommerce.order_reviews
SELECT DISTINCT ON (review_id) *
FROM _reviews_raw
ORDER BY review_id
ON CONFLICT (review_id) DO NOTHING;
DROP TABLE _reviews_raw;


-- ─── Load Pharma Sales ────────────────────────────────────────────────────────
-- Pharma source is wide-format (one column per ATC code).
-- Use the Python ETL loader (scripts/ingest_data.py) which handles the pivot.
-- Direct SQL COPY of daily_sales requires pre-pivoted long-format CSV.
-- See: scripts/ingest_data.py --domain pharma


-- ─── Load Synthetic Data ─────────────────────────────────────────────────────

COPY synthetic.suppliers (supplier_id, supplier_name, country, domain,
    avg_lead_days, min_lead_days, max_lead_days, reliability_score,
    payment_terms_days, is_synthetic, synthetic_seed, generated_at)
FROM '<PROJECT_ROOT>/data/synthetic/olist/suppliers.csv'
CSV HEADER;

COPY synthetic.suppliers (supplier_id, supplier_name, country, domain,
    avg_lead_days, min_lead_days, max_lead_days, reliability_score,
    payment_terms_days, is_synthetic, synthetic_seed, generated_at)
FROM '<PROJECT_ROOT>/data/synthetic/pharma/suppliers.csv'
CSV HEADER;

COPY synthetic.product_costs (product_id, unit_cost_brl, cost_ratio,
    supplier_id, effective_from, currency, is_synthetic, synthetic_seed,
    generated_at, note)
FROM '<PROJECT_ROOT>/data/synthetic/olist/product_costs.csv'
CSV HEADER;

COPY synthetic.order_item_discounts (order_id, order_item_id, product_id,
    discount_pct, discount_brl, is_synthetic, synthetic_seed, generated_at, note)
FROM '<PROJECT_ROOT>/data/synthetic/olist/order_item_discounts.csv'
CSV HEADER;

COPY synthetic.inventory_snapshots (product_id, snapshot_date, opening_stock,
    receipts, units_sold, simulated_waste, closing_stock, reorder_point,
    safety_stock, unit_cost_brl, inventory_value_brl,
    is_synthetic, synthetic_seed, generated_at, note)
FROM '<PROJECT_ROOT>/data/synthetic/olist/inventory.csv'
CSV HEADER;

COPY synthetic.pharma_product_pricing (atc_code, atc_name, unit_cost_eur,
    unit_price_eur, gross_margin_pct, currency, is_synthetic,
    synthetic_seed, generated_at, note)
FROM '<PROJECT_ROOT>/data/synthetic/pharma/pharma_product_pricing.csv'
CSV HEADER;

COPY synthetic.pharma_inventory (atc_code, inventory_date, opening_stock,
    receipts, observed_sales, simulated_expiry_waste, closing_stock,
    reorder_point, safety_stock, unit_cost_eur, inventory_value_eur,
    is_synthetic, synthetic_seed, generated_at, note)
FROM '<PROJECT_ROOT>/data/synthetic/pharma/inventory.csv'
CSV HEADER;

COPY synthetic.pharma_batches (batch_id, atc_code, batch_number,
    receipt_date, manufacture_date, expiry_date, initial_quantity,
    is_synthetic, synthetic_seed, generated_at, note)
FROM '<PROJECT_ROOT>/data/synthetic/pharma/product_batches.csv'
CSV HEADER;
