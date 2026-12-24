-- =============================================================================
-- BizIntel AI — Core Analytical SQL Queries
-- File: analytics/sql/03_analytical_queries.sql
-- All queries run against the analytics schema views.
-- Use bizintel_readonly role for execution.
-- =============================================================================

-- ─── Q1: Executive KPI Summary (most recent full month) ──────────────────────
-- REAL data: order count, GMV, AOV, on-time rate
-- SIMULATED: gross profit, gross margin

WITH latest_month AS (
    SELECT MAX(order_month) AS peak_month
    FROM analytics.v_olist_monthly_kpis
    WHERE order_year < EXTRACT(YEAR FROM CURRENT_DATE)
       OR order_month_num < EXTRACT(MONTH FROM CURRENT_DATE)
)
SELECT
    m.order_month,
    m.order_count,
    m.total_gmv_brl,
    m.aov_brl,
    m.on_time_rate_pct,
    m.sim_gross_profit_brl,
    m.sim_gross_margin_pct,
    -- MoM changes
    ROUND((m.total_gmv_brl - LAG(m.total_gmv_brl) OVER (ORDER BY m.order_month))
          / NULLIF(LAG(m.total_gmv_brl) OVER (ORDER BY m.order_month),0) * 100, 2)
        AS gmv_mom_pct,
    ROUND((m.order_count - LAG(m.order_count) OVER (ORDER BY m.order_month))
          / NULLIF(LAG(m.order_count) OVER (ORDER BY m.order_month),0) * 100, 2)
        AS orders_mom_pct
FROM analytics.v_olist_monthly_kpis m
ORDER BY m.order_month;


-- ─── Q2: Total GMV — All Time (double-aggregation safe) ──────────────────────
-- Prevents double-counting by summing at item level before aggregating.

SELECT
    COUNT(DISTINCT order_id)                       AS total_delivered_orders,
    COUNT(*)                                       AS total_items,
    ROUND(SUM(item_price_brl), 2)                  AS total_item_gmv_brl,
    ROUND(SUM(freight_value_brl), 2)               AS total_freight_brl,
    ROUND(SUM(total_gmv_brl), 2)                   AS total_gmv_brl,
    ROUND(SUM(total_gmv_brl) / COUNT(DISTINCT order_id), 2) AS aov_brl,
    'REAL'                                         AS data_type
FROM analytics.fact_order_items;


-- ─── Q3: Monthly Revenue Trend with YoY Comparison ───────────────────────────

WITH monthly AS (
    SELECT
        order_year,
        order_month_num,
        order_month,
        SUM(total_gmv_brl)        AS gmv,
        COUNT(DISTINCT order_id)  AS orders
    FROM analytics.fact_order_items
    GROUP BY order_year, order_month_num, order_month
)
SELECT
    cur.order_month,
    cur.gmv                        AS current_gmv_brl,
    prev.gmv                       AS prev_year_gmv_brl,
    ROUND((cur.gmv - prev.gmv) / NULLIF(prev.gmv,0) * 100, 2) AS yoy_pct,
    cur.orders                     AS current_orders,
    prev.orders                    AS prev_year_orders
FROM monthly cur
LEFT JOIN monthly prev
       ON prev.order_year      = cur.order_year - 1
      AND prev.order_month_num = cur.order_month_num
ORDER BY cur.order_month;


-- ─── Q4: Category Performance (ABC-compatible) ───────────────────────────────

SELECT
    category_en,
    order_count,
    item_count,
    unique_products,
    total_gmv_brl,
    avg_item_price_brl,
    pct_of_total_gmv,
    -- Cumulative for ABC
    SUM(pct_of_total_gmv) OVER (ORDER BY total_gmv_brl DESC
                                 ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
        AS cumulative_pct,
    CASE WHEN SUM(pct_of_total_gmv) OVER (ORDER BY total_gmv_brl DESC
                                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
              <= 80 THEN 'A'
         WHEN SUM(pct_of_total_gmv) OVER (ORDER BY total_gmv_brl DESC
                                           ROWS BETWEEN UNBOUNDED PRECEDING AND CURRENT ROW)
              <= 95 THEN 'B'
         ELSE 'C' END AS abc_class,
    sim_gross_profit_brl,
    data_type
FROM analytics.v_olist_category_kpis
ORDER BY total_gmv_brl DESC;


-- ─── Q5: Customer Retention by Cohort ────────────────────────────────────────
-- Cohort = first purchase month; retention = % who purchased in later months

WITH first_purchase AS (
    SELECT
        customer_unique_id,
        DATE_TRUNC('month', MIN(order_date))::DATE AS cohort_month
    FROM analytics.fact_order_items
    GROUP BY customer_unique_id
),
customer_months AS (
    SELECT DISTINCT
        f.order_date,
        fp.customer_unique_id,
        fp.cohort_month,
        DATE_TRUNC('month', f.order_date)::DATE AS order_month
    FROM analytics.fact_order_items f
    JOIN first_purchase fp ON fp.customer_unique_id = f.customer_unique_id
),
cohort_counts AS (
    SELECT
        cohort_month,
        (DATE_PART('year', order_month) - DATE_PART('year', cohort_month)) * 12
        + (DATE_PART('month', order_month) - DATE_PART('month', cohort_month))
            AS months_since_first,
        COUNT(DISTINCT customer_unique_id) AS customers
    FROM customer_months
    GROUP BY cohort_month, months_since_first
)
SELECT
    cohort_month,
    months_since_first,
    customers,
    FIRST_VALUE(customers) OVER (PARTITION BY cohort_month ORDER BY months_since_first)
        AS cohort_size,
    ROUND(customers::NUMERIC
          / NULLIF(FIRST_VALUE(customers) OVER (
              PARTITION BY cohort_month ORDER BY months_since_first
          ), 0) * 100, 2) AS retention_pct
FROM cohort_counts
WHERE months_since_first BETWEEN 0 AND 12
ORDER BY cohort_month, months_since_first;


-- ─── Q6: RFM Scores (pre-computed, for dashboard use) ────────────────────────
-- Recency: days since last order; Frequency: order count; Monetary: total GMV

WITH reference_date AS (
    SELECT MAX(order_date) AS ref_date FROM analytics.fact_order_items
),
customer_metrics AS (
    SELECT
        f.customer_unique_id,
        (SELECT ref_date FROM reference_date) - MAX(f.order_date)
            AS recency_days,
        COUNT(DISTINCT f.order_id)              AS frequency,
        ROUND(SUM(f.total_gmv_brl), 2)          AS monetary_brl
    FROM analytics.fact_order_items f
    GROUP BY f.customer_unique_id
),
scored AS (
    SELECT
        customer_unique_id,
        recency_days,
        frequency,
        monetary_brl,
        NTILE(5) OVER (ORDER BY recency_days DESC)  AS r_score,  -- lower recency = higher score
        NTILE(5) OVER (ORDER BY frequency)           AS f_score,
        NTILE(5) OVER (ORDER BY monetary_brl)        AS m_score
    FROM customer_metrics
)
SELECT
    customer_unique_id,
    recency_days,
    frequency,
    monetary_brl,
    r_score AS R,
    f_score AS F,
    m_score AS M,
    CONCAT(r_score::TEXT, f_score::TEXT, m_score::TEXT) AS rfm_score,
    CASE
        WHEN r_score >= 4 AND f_score >= 4 AND m_score >= 4 THEN 'Champions'
        WHEN r_score >= 3 AND f_score >= 3                  THEN 'Loyal'
        WHEN r_score >= 4 AND f_score <= 2                  THEN 'Potential Loyalist'
        WHEN r_score = 5  AND f_score = 1                   THEN 'New Customer'
        WHEN r_score <= 2 AND f_score >= 3                  THEN 'At Risk'
        WHEN r_score <= 2 AND f_score >= 4 AND m_score >= 4 THEN 'Cannot Lose'
        WHEN r_score = 1  AND f_score <= 2                  THEN 'Lost'
        ELSE 'Other'
    END AS segment
FROM scored;


-- ─── Q7: Delivery Performance by Seller State ────────────────────────────────

SELECT
    seller_state,
    COUNT(DISTINCT order_id)                       AS total_orders,
    SUM(CASE WHEN is_on_time THEN 1 ELSE 0 END)    AS on_time_orders,
    ROUND(AVG(CASE WHEN is_on_time THEN 1.0 ELSE 0.0 END) * 100, 2)
                                                   AS on_time_rate_pct,
    ROUND(AVG(delivery_delay_days) FILTER (WHERE delivery_delay_days > 0), 2)
                                                   AS avg_delay_days_late_only,
    ROUND(AVG(CASE WHEN order_date IS NOT NULL AND delivered_date IS NOT NULL
              THEN (delivered_date - order_date) END), 2)
                                                   AS avg_total_delivery_days,
    'REAL'                                         AS data_type
FROM analytics.fact_order_items
WHERE order_status = 'delivered'
GROUP BY seller_state
ORDER BY on_time_rate_pct ASC;


-- ─── Q8: Payment Type Distribution ───────────────────────────────────────────

SELECT
    payment_type,
    COUNT(*)                                       AS payment_count,
    ROUND(SUM(payment_value), 2)                   AS total_value_brl,
    ROUND(AVG(payment_value), 2)                   AS avg_value_brl,
    ROUND(COUNT(*)::NUMERIC / SUM(COUNT(*)) OVER () * 100, 2)
                                                   AS pct_of_payments,
    ROUND(AVG(payment_installments), 1)            AS avg_installments,
    'REAL'                                         AS data_type
FROM ecommerce.order_payments
GROUP BY payment_type
ORDER BY total_value_brl DESC;


-- ─── Q9: Pharma Category Demand by Month ─────────────────────────────────────

SELECT
    sale_year,
    sale_month_num,
    sale_month,
    atc_code,
    quantity_sold_units,
    sim_total_revenue_eur,
    sim_gross_margin_pct,
    -- YoY growth (if prior year exists)
    LAG(quantity_sold_units, 12) OVER (PARTITION BY atc_code ORDER BY sale_month)
        AS prev_year_qty,
    ROUND(
        (quantity_sold_units - LAG(quantity_sold_units, 12) OVER (
            PARTITION BY atc_code ORDER BY sale_month
        ))
        / NULLIF(LAG(quantity_sold_units, 12) OVER (
            PARTITION BY atc_code ORDER BY sale_month
        ), 0) * 100, 2
    ) AS yoy_volume_pct,
    data_type
FROM analytics.fact_pharma_sales
ORDER BY sale_month, atc_code;


-- ─── Q10: Inventory Days of Inventory (Olist, SIMULATED) ─────────────────────
-- Uses correct per-product aggregation (not naive row-level formula)

SELECT
    product_id,
    COUNT(snapshot_date)                            AS obs_days,
    SUM(units_sold * unit_cost_brl)                AS total_cogs_brl,
    AVG((opening_stock + closing_stock) / 2.0
        * unit_cost_brl)                           AS avg_inv_value_brl,
    ROUND(
        SUM(units_sold * unit_cost_brl)
        / NULLIF(AVG((opening_stock + closing_stock) / 2.0 * unit_cost_brl), 0)
        / (MAX(snapshot_date::DATE) - MIN(snapshot_date::DATE) + 1) * 365
    , 3) AS annualized_turnover,
    ROUND(
        365 / NULLIF(
            SUM(units_sold * unit_cost_brl)
            / NULLIF(AVG((opening_stock + closing_stock) / 2.0 * unit_cost_brl), 0)
            / (MAX(snapshot_date::DATE) - MIN(snapshot_date::DATE) + 1) * 365
        , 0)
    , 1) AS days_of_inventory,
    'SIMULATED' AS data_type,
    'Per-product annualised turnover — not portfolio-level naive formula' AS formula_note
FROM synthetic.inventory_snapshots
GROUP BY product_id
ORDER BY days_of_inventory ASC NULLS LAST
LIMIT 100;


-- ─── Q11: Pharma Expiry Risk (SIMULATED) ─────────────────────────────────────

SELECT
    b.atc_code,
    dc.atc_name,
    COUNT(*)                                           AS total_batches,
    SUM(b.initial_quantity)                            AS total_quantity,
    SUM(CASE WHEN b.expiry_date <= CURRENT_DATE + 90
             THEN b.initial_quantity ELSE 0 END)       AS qty_expiring_90d,
    SUM(CASE WHEN b.expiry_date <= CURRENT_DATE + 90
             THEN b.initial_quantity * pp.unit_cost_eur
             ELSE 0 END)                               AS value_at_risk_eur,
    'SIMULATED' AS data_type,
    'Expiry dates are synthetic — batch dates generated for demonstration' AS note
FROM synthetic.pharma_batches b
JOIN pharma.drug_categories dc ON dc.atc_code = b.atc_code
LEFT JOIN synthetic.pharma_product_pricing pp ON pp.atc_code = b.atc_code
GROUP BY b.atc_code, dc.atc_name
ORDER BY value_at_risk_eur DESC;


-- ─── Q12: Supplier Performance (SIMULATED) ───────────────────────────────────

SELECT
    po.supplier_id,
    s.supplier_name,
    po.domain,
    COUNT(*)                                           AS total_pos,
    SUM(po.quantity)                                   AS total_units_ordered,
    ROUND(SUM(po.total_cost)::NUMERIC, 2)              AS total_spend,
    AVG(po.actual_delivery - po.order_date)            AS avg_lead_time_days,
    ROUND(
        SUM(CASE WHEN po.actual_delivery <= po.expected_delivery THEN 1 ELSE 0 END)::NUMERIC
        / COUNT(*) * 100, 2
    ) AS on_time_pct,
    'SIMULATED' AS data_type
FROM synthetic.purchase_orders po
LEFT JOIN synthetic.suppliers s ON s.supplier_id = po.supplier_id
GROUP BY po.supplier_id, s.supplier_name, po.domain
ORDER BY po.domain, on_time_pct DESC;
