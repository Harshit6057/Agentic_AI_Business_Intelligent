# BizIntel AI — Dataset Quality Report

**Generated:** 2026-12-24 16:48:16

| Table | Domain | Rows | Cols | Duplicate Rows | Cols with Nulls | Quality Score |
|-------|--------|------|------|----------------|-----------------|---------------|
| olist_customers | ecommerce | 99,441 | 5 | 0 | 0 | 100.0/100 |
| olist_orders | ecommerce | 99,441 | 8 | 0 | 3 | 99.7/100 |
| olist_order_items | ecommerce | 112,650 | 7 | 0 | 0 | 100.0/100 |
| olist_order_payments | ecommerce | 103,886 | 5 | 0 | 0 | 100.0/100 |
| olist_order_reviews | ecommerce | 99,224 | 7 | 0 | 2 | 89.5/100 |
| olist_products | ecommerce | 32,951 | 9 | 0 | 8 | 99.6/100 |
| olist_sellers | ecommerce | 3,095 | 4 | 0 | 0 | 100.0/100 |
| olist_geolocation | ecommerce | 1,000,163 | 5 | 261,831 | 0 | 86.9/100 |
| product_category_translation | ecommerce | 71 | 2 | 0 | 0 | 100.0/100 |
| pharma_daily | pharma | 2,106 | 13 | 0 | 0 | 100.0/100 |
| pharma_hourly | pharma | 50,532 | 13 | 0 | 0 | 100.0/100 |
| pharma_monthly | pharma | 70 | 9 | 0 | 0 | 100.0/100 |
| pharma_weekly | pharma | 302 | 9 | 0 | 0 | 100.0/100 |

## Referential Integrity

| Relationship | Child Rows | Orphan Values | Coverage % |
|-------------|-----------|--------------|------------|
| orders.customer_id → customers.customer_id | 99,441 | 0 | 100.0% |
| order_items.order_id → orders.order_id | 112,650 | 0 | 100.0% |
| order_items.product_id → products.product_id | 112,650 | 0 | 100.0% |
| order_items.seller_id → sellers.seller_id | 112,650 | 0 | 100.0% |
| order_payments.order_id → orders.order_id | 103,886 | 0 | 100.0% |
| order_reviews.order_id → orders.order_id | 99,224 | 0 | 100.0% |