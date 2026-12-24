# BizIntel AI — Entity Relationship Diagram

**Generated:** Phase 1  
**Format:** Mermaid ERD notation

```mermaid
erDiagram
    %% ═══ SYSTEM SCHEMA ════════════════════════════════════════
    USERS {
        int     user_id         PK
        string  email           UK
        string  hashed_password
        string  full_name
        string  role
        datetime created_at
        bool    is_active
    }
    INGESTION_LOG {
        int     log_id          PK
        int     user_id         FK
        string  file_name
        string  domain
        string  table_name
        int     rows_inserted
        int     rows_skipped
        string  status
        text    error_message
        datetime ingested_at
    }
    AGENT_EXECUTION_LOG {
        int     execution_id    PK
        int     user_id         FK
        string  session_id
        text    question
        json    nodes_visited
        json    tool_calls
        text    final_answer
        int     tokens_used
        int     latency_ms
        datetime created_at
    }
    DOCUMENTS {
        int     doc_id          PK
        int     user_id         FK
        string  file_name
        string  domain
        int     chunk_count
        datetime uploaded_at
        string  faiss_index_key
    }
    USERS ||--o{ INGESTION_LOG : "logs"
    USERS ||--o{ AGENT_EXECUTION_LOG : "runs"
    USERS ||--o{ DOCUMENTS : "uploads"

    %% ═══ ECOMMERCE SCHEMA ═════════════════════════════════════
    CUSTOMERS {
        string  customer_id         PK
        string  customer_unique_id
        string  zip_code_prefix
        string  city
        string  state
    }
    ORDERS {
        string  order_id                        PK
        string  customer_id                     FK
        string  order_status
        datetime order_purchase_timestamp
        datetime order_approved_at
        datetime order_delivered_carrier_date
        datetime order_delivered_customer_date
        datetime order_estimated_delivery_date
    }
    ORDER_ITEMS {
        string   order_id            PK,FK
        smallint order_item_id       PK
        string   product_id          FK
        string   seller_id           FK
        datetime shipping_limit_date
        numeric  price
        numeric  freight_value
    }
    ORDER_PAYMENTS {
        string   order_id            PK,FK
        smallint payment_sequential  PK
        string   payment_type
        smallint payment_installments
        numeric  payment_value
    }
    ORDER_REVIEWS {
        string   review_id           PK
        string   order_id            FK
        smallint review_score
        text     review_comment_title
        text     review_comment_message
        datetime review_creation_date
        datetime review_answer_timestamp
    }
    PRODUCTS {
        string   product_id                  PK
        string   product_category_name
        string   product_category_name_en
        smallint product_name_length
        smallint product_description_length
        smallint product_photos_qty
        int      product_weight_g
    }
    SELLERS {
        string  seller_id           PK
        string  zip_code_prefix
        string  city
        string  state
    }
    GEOLOCATIONS {
        string  zip_code_prefix     PK
        float   lat
        float   lng
        string  city
        string  state
    }

    CUSTOMERS ||--o{ ORDERS       : "places"
    ORDERS    ||--o{ ORDER_ITEMS  : "contains"
    ORDERS    ||--o{ ORDER_PAYMENTS : "paid by"
    ORDERS    ||--o{ ORDER_REVIEWS  : "reviewed via"
    PRODUCTS  ||--o{ ORDER_ITEMS  : "included in"
    SELLERS   ||--o{ ORDER_ITEMS  : "fulfils"

    %% ═══ PHARMA SCHEMA ════════════════════════════════════════
    DRUG_CATEGORIES {
        string  atc_code    PK
        string  atc_name
        text    description
    }
    DAILY_SALES {
        date    sale_date       PK
        string  atc_code        PK,FK
        numeric quantity_sold
        smallint year
        smallint month
        string   weekday_name
    }
    MONTHLY_SALES {
        date    sale_month      PK
        string  atc_code        PK,FK
        numeric quantity_sold
    }
    WEEKLY_SALES {
        date    week_start_date PK
        string  atc_code        PK,FK
        numeric quantity_sold
    }
    HOURLY_SALES {
        datetime sale_datetime  PK
        string   atc_code       PK,FK
        numeric  quantity_sold
        smallint hour
    }

    DRUG_CATEGORIES ||--o{ DAILY_SALES   : "measured in"
    DRUG_CATEGORIES ||--o{ MONTHLY_SALES : "measured in"
    DRUG_CATEGORIES ||--o{ WEEKLY_SALES  : "measured in"
    DRUG_CATEGORIES ||--o{ HOURLY_SALES  : "measured in"

    %% ═══ SYNTHETIC SCHEMA ═════════════════════════════════════
    SUPPLIERS {
        string   supplier_id        PK
        string   supplier_name
        string   country
        string   domain
        smallint avg_lead_days
        numeric  reliability_score
    }
    PRODUCT_COSTS {
        int      id                 PK
        string   product_id         FK
        numeric  unit_cost_brl
        numeric  cost_ratio
        string   supplier_id
        date     effective_from
        bool     is_synthetic
    }
    ORDER_ITEM_DISCOUNTS {
        int      id                 PK
        string   order_id
        smallint order_item_id
        numeric  discount_pct
        numeric  discount_brl
        bool     is_synthetic
    }
    INVENTORY_SNAPSHOTS {
        int      id                 PK
        string   product_id         FK
        date     snapshot_date
        numeric  opening_stock
        numeric  receipts
        numeric  units_sold
        numeric  closing_stock
        numeric  inventory_value_brl
        bool     is_synthetic
    }
    PURCHASE_ORDERS {
        string   po_id              PK
        string   product_id
        string   supplier_id
        string   domain
        date     order_date
        date     expected_delivery
        date     actual_delivery
        numeric  total_cost
        string   status
        bool     is_synthetic
    }
    PHARMA_INVENTORY {
        int      id                 PK
        string   atc_code
        date     inventory_date
        numeric  opening_stock
        numeric  closing_stock
        numeric  reorder_point
        bool     is_synthetic
    }
    PHARMA_BATCHES {
        string   batch_id           PK
        string   atc_code
        date     manufacture_date
        date     expiry_date
        numeric  initial_quantity
        bool     is_synthetic
    }
    PHARMA_PRODUCT_PRICING {
        string   atc_code           PK
        numeric  unit_cost_eur
        numeric  unit_price_eur
        numeric  gross_margin_pct
        bool     is_synthetic
    }
    BUSINESS_TARGETS {
        int      id                 PK
        string   domain
        smallint target_year
        smallint target_month
        string   metric_name
        numeric  target_value
        bool     is_synthetic
    }
    OPERATIONAL_COSTS {
        int      id                 PK
        date     cost_month
        string   state
        numeric  warehouse_rent_brl
        numeric  total_opex_brl
        bool     is_synthetic
    }

    PRODUCTS ||--o{ PRODUCT_COSTS        : "costed by"
    PRODUCTS ||--o{ INVENTORY_SNAPSHOTS  : "stocked in"
```

## Key Relationships

| Relationship | Type | Note |
|---|---|---|
| customers → orders | 1:many | Via customer_id |
| orders → order_items | 1:many | An order can have multiple items |
| orders → order_payments | 1:many | Multiple payment methods per order allowed |
| orders → order_reviews | 1:1 (mostly) | 814 duplicate review_ids in source data |
| products → order_items | 1:many | A product can appear in many orders |
| sellers → order_items | 1:many | A seller can fulfil many items |
| drug_categories → *_sales | 1:many | Each ATC code has daily/weekly/monthly/hourly records |
| products → product_costs | 1:1 | One synthetic cost per product (effective_from date) |
| products → inventory_snapshots | 1:many | One snapshot per product per day |

## Domain Isolation Rule

The ecommerce and pharma schemas share no foreign keys. Cross-domain joins are not permitted. The `domain` column on `suppliers`, `purchase_orders`, and `business_targets` enforces separation at the application level.
