-- =============================================================================
-- BizIntel AI — Star Schema Analytics Views
-- File: analytics/sql/02_star_schema_views.sql
-- Creates the analytics schema: dim tables, fact tables, analytical views.
-- Separates REAL metrics from SIMULATED metrics with explicit column labels.
-- =============================================================================

-- ─── DIM: Date Calendar ───────────────────────────────────────────────────────
-- Pre-generate a calendar dimension covering all dataset date ranges.

CREATE TABLE IF NOT EXISTS analytics.dim_date AS
SELECT
    d::DATE                                    AS date_key,
    EXTRACT(YEAR  FROM d)::SMALLINT            AS year,
    EXTRACT(QUARTER FROM d)::SMALLINT          AS quarter,
    EXTRACT(MONTH FROM d)::SMALLINT            AS month,
    TO_CHAR(d, 'Month')                        AS month_name,
    EXTRACT(WEEK FROM d)::SMALLINT             AS week_of_year,
    EXTRACT(DOW FROM d)::SMALLINT              AS day_of_week,
    TO_CHAR(d, 'Day')                          AS weekday_name,
    CASE WHEN EXTRACT(DOW FROM d) IN (0,6)
         THEN TRUE ELSE FALSE END              AS is_weekend,
    CASE WHEN EXTRACT(DOW FROM d) = 1
         AND EXTRACT(DAY FROM d) <= 7
         THEN TRUE ELSE FALSE END              AS is_month_start_week,
    DATE_TRUNC('month', d)::DATE               AS month_start,
    (DATE_TRUNC('month', d) + INTERVAL '1 month' - INTERVAL '1 day')::DATE AS month_end,
    DATE_TRUNC('quarter', d)::DATE             AS quarter_start,
    DATE_TRUNC('year', d)::DATE                AS year_start
FROM generate_series('2013-01-01'::DATE, '2026-12-31'::DATE, '1 day'::INTERVAL) AS gs(d);

-- PK on date dimension
ALTER TABLE analytics.dim_date ADD PRIMARY KEY (date_key);
CREATE INDEX IF NOT EXISTS ix_dim_date_ym ON analytics.dim_date (year, month);

-- ─── DIM: Product ─────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW analytics.dim_product AS
SELECT
    p.product_id,
    p.product_category_name,
    COALESCE(p.product_category_name_en, p.product_category_name, 'unknown') AS category_en,
    p.product_weight_g,
    p.product_length_cm,
    p.product_height_cm,
    p.product_width_cm,
    p.product_photos_qty,
    -- Simulated cost per product (most recent effective date)
    pc.unit_cost_brl    AS simulated_unit_cost_brl,
    pc.supplier_id      AS simulated_supplier_id,
    pc.is_synthetic     AS cost_is_synthetic
FROM ecommerce.products p
LEFT JOIN LATERAL (
    SELECT unit_cost_brl, supplier_id, is_synthetic
    FROM synthetic.product_costs pc2
    WHERE pc2.product_id = p.product_id
    ORDER BY effective_from DESC
    LIMIT 1
) pc ON TRUE;

-- ─── DIM: Customer ────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW analytics.dim_customer AS
SELECT
    c.customer_id,
    c.customer_unique_id,
    c.zip_code_prefix,
    c.city          AS customer_city,
    c.state         AS customer_state,
    g.lat,
    g.lng
FROM ecommerce.customers c
LEFT JOIN ecommerce.geolocations g
       ON LEFT(c.zip_code_prefix, 5) = g.zip_code_prefix;

-- ─── DIM: Seller ──────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW analytics.dim_seller AS
SELECT
    s.seller_id,
    s.zip_code_prefix,
    s.city  AS seller_city,
    s.state AS seller_state,
    g.lat,
    g.lng
FROM ecommerce.sellers s
LEFT JOIN ecommerce.geolocations g
       ON LEFT(s.zip_code_prefix, 5) = g.zip_code_prefix;

-- ─── DIM: Drug ────────────────────────────────────────────────────────────────

CREATE OR REPLACE VIEW analytics.dim_drug AS
SELECT
    d.atc_code,
    d.atc_name,
    d.description,
    p.unit_cost_eur    AS simulated_unit_cost_eur,
    p.unit_price_eur   AS simulated_unit_price_eur,
    p.gross_margin_pct AS simulated_gross_margin_pct,
    p.is_synthetic
FROM pharma.drug_categories d
LEFT JOIN synthetic.pharma_product_pricing p ON p.atc_code = d.atc_code;

-- ─── FACT: Order Items (E-Commerce) ──────────────────────────────────────────
-- Grain: one row per order item (delivered orders only)
-- REAL columns: order metrics, prices, payment values
-- SIMULATED columns: cost, gross profit, discount

CREATE OR REPLACE VIEW analytics.fact_order_items AS
SELECT
    -- Keys
    oi.order_id,
    oi.order_item_id,
    oi.product_id,
    oi.seller_id,
    o.customer_id,
    c.customer_unique_id,
    -- Date keys
    o.order_purchase_timestamp::DATE                AS order_date,
    DATE_TRUNC('month', o.order_purchase_timestamp)::DATE AS order_month,
    EXTRACT(YEAR  FROM o.order_purchase_timestamp)::SMALLINT AS order_year,
    EXTRACT(MONTH FROM o.order_purchase_timestamp)::SMALLINT AS order_month_num,
    -- Product classification
    COALESCE(p.product_category_name_en,
             p.product_category_name, 'unknown')    AS category_en,
    -- Customer geography
    cust.city   AS customer_city,
    cust.state  AS customer_state,
    -- Seller geography
    s.city      AS seller_city,
    s.state     AS seller_state,
    -- REAL financial metrics
    oi.price                                        AS item_price_brl,
    oi.freight_value                                AS freight_value_brl,
    (oi.price + oi.freight_value)                   AS total_gmv_brl,
    -- Payment: total order payment split proportionally to items
    -- (approximation: payment attached to order, not individual items)
    -- SIMULATED financial metrics
    pc.unit_cost_brl                                AS simulated_unit_cost_brl,
    CASE WHEN pc.unit_cost_brl IS NOT NULL
         THEN oi.price - pc.unit_cost_brl
         ELSE NULL END                              AS simulated_gross_profit_brl,
    CASE WHEN pc.unit_cost_brl IS NOT NULL AND oi.price > 0
         THEN ROUND((oi.price - pc.unit_cost_brl) / oi.price * 100, 2)
         ELSE NULL END                              AS simulated_gross_margin_pct,
    disc.discount_pct                               AS simulated_discount_pct,
    disc.discount_brl                               AS simulated_discount_brl,
    CASE WHEN disc.discount_brl IS NOT NULL
         THEN oi.price - disc.discount_brl
         ELSE oi.price END                          AS simulated_net_price_brl,
    -- Delivery performance (REAL)
    o.order_status,
    o.order_delivered_customer_date::DATE           AS delivered_date,
    o.order_estimated_delivery_date::DATE           AS estimated_delivery_date,
    CASE WHEN o.order_delivered_customer_date IS NOT NULL
              AND o.order_estimated_delivery_date IS NOT NULL
         THEN (o.order_delivered_customer_date::DATE
               - o.order_estimated_delivery_date::DATE)
         ELSE NULL END                              AS delivery_delay_days,
    CASE WHEN o.order_delivered_customer_date <= o.order_estimated_delivery_date
              AND o.order_delivered_customer_date IS NOT NULL
              AND o.order_estimated_delivery_date IS NOT NULL
         THEN TRUE ELSE FALSE END                   AS is_on_time,
    -- Data provenance
    TRUE                                            AS cost_is_synthetic,
    TRUE                                            AS discount_is_synthetic
FROM ecommerce.order_items oi
JOIN ecommerce.orders   o    ON o.order_id    = oi.order_id
JOIN ecommerce.products p    ON p.product_id  = oi.product_id
JOIN ecommerce.customers cust ON cust.customer_id = o.customer_id
JOIN ecommerce.sellers  s    ON s.seller_id   = oi.seller_id
LEFT JOIN synthetic.product_costs pc
       ON pc.product_id = oi.product_id
LEFT JOIN synthetic.order_item_discounts disc
       ON disc.order_id = oi.order_id
      AND disc.order_item_id = oi.order_item_id
WHERE o.order_status = 'delivered';

-- ─── FACT: Pharma Sales (monthly grain) ──────────────────────────────────────

CREATE OR REPLACE VIEW analytics.fact_pharma_sales AS
SELECT
    ms.sale_month,
    DATE_TRUNC('quarter', ms.sale_month)::DATE  AS sale_quarter,
    EXTRACT(YEAR  FROM ms.sale_month)::SMALLINT AS sale_year,
    EXTRACT(MONTH FROM ms.sale_month)::SMALLINT AS sale_month_num,
    ms.atc_code,
    dc.atc_name,
    -- REAL: volume
    ms.quantity_sold                                        AS quantity_sold_units,
    -- SIMULATED: revenue and cost
    pp.unit_price_eur                                       AS simulated_unit_price_eur,
    pp.unit_cost_eur                                        AS simulated_unit_cost_eur,
    ROUND(ms.quantity_sold * pp.unit_price_eur, 4)          AS simulated_revenue_eur,
    ROUND(ms.quantity_sold * pp.unit_cost_eur,  4)          AS simulated_cogs_eur,
    ROUND(ms.quantity_sold * (pp.unit_price_eur - pp.unit_cost_eur), 4)
                                                            AS simulated_gross_profit_eur,
    pp.gross_margin_pct                                     AS simulated_margin_pct,
    -- Inventory (SIMULATED)
    pi_agg.avg_closing_stock                                AS simulated_avg_monthly_stock,
    pi_agg.total_expiry_waste                               AS simulated_monthly_expiry_waste,
    -- Targets (SIMULATED)
    bt.target_value                                         AS simulated_volume_target,
    -- Data provenance
    TRUE AS financial_data_is_simulated
FROM pharma.monthly_sales ms
JOIN pharma.drug_categories dc      ON dc.atc_code = ms.atc_code
LEFT JOIN synthetic.pharma_product_pricing pp ON pp.atc_code = ms.atc_code
LEFT JOIN (
    SELECT
        atc_code,
        DATE_TRUNC('month', inventory_date)::DATE AS inv_month,
        AVG(closing_stock)                         AS avg_closing_stock,
        SUM(simulated_expiry_waste)                AS total_expiry_waste
    FROM synthetic.pharma_inventory
    GROUP BY atc_code, DATE_TRUNC('month', inventory_date)::DATE
) pi_agg ON pi_agg.atc_code = ms.atc_code AND pi_agg.inv_month = ms.sale_month
LEFT JOIN synthetic.business_targets bt
       ON bt.atc_code    = ms.atc_code
      AND bt.target_year  = EXTRACT(YEAR  FROM ms.sale_month)
      AND bt.target_month = EXTRACT(MONTH FROM ms.sale_month)
      AND bt.metric_name  = 'monthly_volume_units'
      AND bt.domain       = 'pharma';

-- ─── KPI VIEWS ────────────────────────────────────────────────────────────────

-- Monthly Olist KPIs (for executive dashboard)
CREATE OR REPLACE VIEW analytics.v_olist_monthly_kpis AS
SELECT
    order_month,
    order_year,
    order_month_num,
    COUNT(DISTINCT order_id)                                AS order_count,
    COUNT(*)                                                AS item_count,
    ROUND(SUM(item_price_brl),2)                           AS item_gmv_brl,
    ROUND(SUM(total_gmv_brl),2)                            AS total_gmv_brl,
    ROUND(SUM(total_gmv_brl) / NULLIF(COUNT(DISTINCT order_id),0), 2)
                                                            AS aov_brl,
    ROUND(AVG(CASE WHEN delivery_delay_days IS NOT NULL
              THEN CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END END) * 100, 2)
                                                            AS on_time_rate_pct,
    -- Simulated
    ROUND(SUM(simulated_gross_profit_brl),2)               AS sim_gross_profit_brl,
    ROUND(SUM(simulated_gross_profit_brl)
          / NULLIF(SUM(simulated_net_price_brl),0) * 100, 2)
                                                            AS sim_gross_margin_pct,
    'REAL_gmv_SIMULATED_profit'                            AS data_type
FROM analytics.fact_order_items
GROUP BY order_month, order_year, order_month_num
ORDER BY order_month;

-- Category KPIs
CREATE OR REPLACE VIEW analytics.v_olist_category_kpis AS
SELECT
    category_en,
    COUNT(DISTINCT order_id)                               AS order_count,
    COUNT(*)                                               AS item_count,
    COUNT(DISTINCT product_id)                             AS unique_products,
    ROUND(SUM(item_price_brl),2)                           AS total_gmv_brl,
    ROUND(AVG(item_price_brl),2)                           AS avg_item_price_brl,
    ROUND(SUM(item_price_brl) / NULLIF(SUM(SUM(item_price_brl)) OVER (), 0) * 100, 4)
                                                            AS pct_of_total_gmv,
    ROUND(SUM(simulated_gross_profit_brl),2)               AS sim_gross_profit_brl,
    'REAL_gmv_SIMULATED_profit'                            AS data_type
FROM analytics.fact_order_items
GROUP BY category_en
ORDER BY total_gmv_brl DESC;

-- Customer KPIs summary view
CREATE OR REPLACE VIEW analytics.v_customer_kpis AS
WITH orders_per_customer AS (
    SELECT
        customer_unique_id,
        COUNT(DISTINCT order_id)         AS order_count,
        SUM(total_gmv_brl)               AS lifetime_gmv_brl,
        MIN(order_date)                  AS first_order_date,
        MAX(order_date)                  AS last_order_date
    FROM analytics.fact_order_items
    GROUP BY customer_unique_id
)
SELECT
    COUNT(*)                             AS total_unique_customers,
    SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END)
                                         AS repeat_customers,
    ROUND(SUM(CASE WHEN order_count > 1 THEN 1 ELSE 0 END)::NUMERIC
          / NULLIF(COUNT(*),0) * 100, 2) AS repeat_purchase_rate_pct,
    ROUND(AVG(lifetime_gmv_brl),2)       AS avg_lifetime_gmv_brl,
    ROUND(MEDIAN(lifetime_gmv_brl)::NUMERIC, 2) AS median_lifetime_gmv_brl,
    'REAL'                               AS data_type
FROM orders_per_customer;

-- Pharma monthly KPI view
CREATE OR REPLACE VIEW analytics.v_pharma_monthly_kpis AS
SELECT
    sale_month,
    sale_year,
    sale_month_num,
    SUM(quantity_sold_units)                                AS total_units_sold,
    ROUND(SUM(simulated_revenue_eur),4)                    AS sim_total_revenue_eur,
    ROUND(SUM(simulated_cogs_eur),4)                       AS sim_total_cogs_eur,
    ROUND(SUM(simulated_gross_profit_eur),4)               AS sim_total_gp_eur,
    ROUND(SUM(simulated_gross_profit_eur)
          / NULLIF(SUM(simulated_revenue_eur),0) * 100, 2) AS sim_gross_margin_pct,
    'REAL_volume_SIMULATED_financials'                     AS data_type
FROM analytics.fact_pharma_sales
GROUP BY sale_month, sale_year, sale_month_num
ORDER BY sale_month;

-- ─── READ-ONLY ROLE ───────────────────────────────────────────────────────────
-- Create a restricted role for AI-generated SQL and Power BI connections.
-- Run as superuser:

-- CREATE ROLE bizintel_readonly LOGIN PASSWORD 'change_me_readonly_password';
-- GRANT CONNECT ON DATABASE bizintel TO bizintel_readonly;
-- GRANT USAGE ON SCHEMA ecommerce, pharma, synthetic, analytics TO bizintel_readonly;
-- GRANT SELECT ON ALL TABLES IN SCHEMA ecommerce TO bizintel_readonly;
-- GRANT SELECT ON ALL TABLES IN SCHEMA pharma TO bizintel_readonly;
-- GRANT SELECT ON ALL TABLES IN SCHEMA synthetic TO bizintel_readonly;
-- GRANT SELECT ON ALL TABLES IN SCHEMA analytics TO bizintel_readonly;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA ecommerce GRANT SELECT ON TABLES TO bizintel_readonly;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA pharma GRANT SELECT ON TABLES TO bizintel_readonly;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA synthetic GRANT SELECT ON TABLES TO bizintel_readonly;
-- ALTER DEFAULT PRIVILEGES IN SCHEMA analytics GRANT SELECT ON TABLES TO bizintel_readonly;
