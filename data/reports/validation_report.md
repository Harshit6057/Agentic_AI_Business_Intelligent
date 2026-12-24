# BizIntel AI — Data Validation Report

**Run date:** 2026-12-24

| Status | Count |
|--------|-------|
| Pass | 110 |
| Fail | 1 |
| Warn | 0 |


## Detailed Results

| # | Test | Status | Detail |
|---|------|--------|--------|
| 1 | Load olist_customers_dataset.csv (99,441 rows) | [PASS] | expected 99,441, got 99,441 |
| 2 | Load olist_orders_dataset.csv (99,441 rows) | [PASS] | expected 99,441, got 99,441 |
| 3 | Load olist_order_items_dataset.csv (112,650 rows) | [PASS] | expected 112,650, got 112,650 |
| 4 | Load olist_order_payments_dataset.csv (103,886 rows) | [PASS] | expected 103,886, got 103,886 |
| 5 | Load olist_order_reviews_dataset.csv (99,224 rows) | [PASS] | expected 99,224, got 99,224 |
| 6 | Load olist_products_dataset.csv (32,951 rows) | [PASS] | expected 32,951, got 32,951 |
| 7 | Load olist_sellers_dataset.csv (3,095 rows) | [PASS] | expected 3,095, got 3,095 |
| 8 | Load product_category_name_translation.csv (71 rows) | [PASS] | expected 71, got 71 |
| 9 | Load salesdaily.csv (2,106 rows) | [PASS] | expected 2,106, got 2,106 |
| 10 | Load saleshourly.csv (50,532 rows) | [PASS] | expected 50,532, got 50,532 |
| 11 | Load salesmonthly.csv (70 rows) | [PASS] | expected 70, got 70 |
| 12 | Load salesweekly.csv (302 rows) | [PASS] | expected 302, got 302 |
| 13 | Load synthetic olist/suppliers.csv | [PASS] | expected 15, got 15 |
| 14 | Load synthetic olist/product_costs.csv | [PASS] | expected 32,951, got 32,951 |
| 15 | Load synthetic olist/order_item_discounts.csv | [PASS] | expected 112,650, got 112,650 |
| 16 | Load synthetic olist/inventory.csv | [PASS] | expected 92,587, got 92,587 |
| 17 | Load synthetic olist/inventory_movements.csv | [PASS] | expected 33,189, got 33,189 |
| 18 | Load synthetic olist/purchase_orders.csv | [PASS] | expected 33,189, got 33,189 |
| 19 | Load synthetic olist/purchase_receipts.csv | [PASS] | expected 33,189, got 33,189 |
| 20 | Load synthetic olist/operational_costs.csv | [PASS] | expected 390, got 390 |
| 21 | Load synthetic olist/business_targets.csv | [PASS] | expected 96, got 96 |
| 22 | Load synthetic pharma/suppliers.csv | [PASS] | expected 8, got 8 |
| 23 | Load synthetic pharma/pharma_product_pricing.csv | [PASS] | expected 8, got 8 |
| 24 | Load synthetic pharma/inventory.csv | [PASS] | expected 16,848, got 16,848 |
| 25 | Load synthetic pharma/inventory_movements.csv | [PASS] | expected 801, got 801 |
| 26 | Load synthetic pharma/purchase_orders.csv | [PASS] | expected 801, got 801 |
| 27 | Load synthetic pharma/purchase_receipts.csv | [PASS] | expected 801, got 801 |
| 28 | Load synthetic pharma/product_batches.csv | [PASS] | expected 801, got 801 |
| 29 | Load synthetic pharma/business_targets.csv | [PASS] | expected 560, got 560 |
| 30 | Schema olist_customers_dataset | [PASS] | all columns present |
| 31 | Schema olist_orders_dataset | [PASS] | all columns present |
| 32 | Schema olist_order_items_dataset | [PASS] | all columns present |
| 33 | Schema olist_order_payments_dataset | [PASS] | all columns present |
| 34 | Schema olist_order_reviews_dataset | [PASS] | all columns present |
| 35 | Schema olist_products_dataset | [PASS] | all columns present |
| 36 | Schema olist_sellers_dataset | [PASS] | all columns present |
| 37 | Schema salesdaily | [PASS] | all columns present |
| 38 | Schema salesmonthly | [PASS] | all columns present |
| 39 | No nulls in olist_customers_dataset.customer_id | [PASS] | 0 null values found |
| 40 | No nulls in olist_customers_dataset.customer_unique_id | [PASS] | 0 null values found |
| 41 | No nulls in olist_orders_dataset.order_id | [PASS] | 0 null values found |
| 42 | No nulls in olist_orders_dataset.customer_id | [PASS] | 0 null values found |
| 43 | No nulls in olist_orders_dataset.order_purchase_timestamp | [PASS] | 0 null values found |
| 44 | No nulls in olist_order_items_dataset.order_id | [PASS] | 0 null values found |
| 45 | No nulls in olist_order_items_dataset.product_id | [PASS] | 0 null values found |
| 46 | No nulls in olist_order_items_dataset.price | [PASS] | 0 null values found |
| 47 | No nulls in olist_order_payments_dataset.order_id | [PASS] | 0 null values found |
| 48 | No nulls in olist_order_payments_dataset.payment_value | [PASS] | 0 null values found |
| 49 | No nulls in salesdaily.datum | [PASS] | 0 null values found |
| 50 | No duplicate PK in olist_customers_dataset | [PASS] | 0 duplicate rows on ['customer_id'] |
| 51 | No duplicate PK in olist_orders_dataset | [PASS] | 0 duplicate rows on ['order_id'] |
| 52 | No duplicate PK in olist_order_items_dataset | [PASS] | 0 duplicate rows on ['order_id', 'order_item_id'] |
| 53 | No duplicate PK in olist_order_payments_dataset | [PASS] | 0 duplicate rows on ['order_id', 'payment_sequential'] |
| 54 | No duplicate PK in olist_order_reviews_dataset | [FAIL] | 814 duplicate rows on ['review_id'] |
| 55 | No duplicate PK in olist_products_dataset | [PASS] | 0 duplicate rows on ['product_id'] |
| 56 | No duplicate PK in olist_sellers_dataset | [PASS] | 0 duplicate rows on ['seller_id'] |
| 57 | FK olist_orders_dataset.customer_id → olist_customers_dataset.customer_id | [PASS] | 0 orphans |
| 58 | FK olist_order_items_dataset.order_id → olist_orders_dataset.order_id | [PASS] | 0 orphans |
| 59 | FK olist_order_items_dataset.product_id → olist_products_dataset.product_id | [PASS] | 0 orphans |
| 60 | FK olist_order_items_dataset.seller_id → olist_sellers_dataset.seller_id | [PASS] | 0 orphans |
| 61 | FK olist_order_payments_dataset.order_id → olist_orders_dataset.order_id | [PASS] | 0 orphans |
| 62 | FK olist_order_reviews_dataset.order_id → olist_orders_dataset.order_id | [PASS] | 0 orphans |
| 63 | order_items.price  is numeric | [PASS] |  |
| 64 | order_items.freight_value is numeric | [PASS] |  |
| 65 | order_items.price >= 0 | [PASS] |  |
| 66 | order_items.freight_value >= 0 | [PASS] |  |
| 67 | review_score in [1,5] | [PASS] | min=1, max=5 |
| 68 | pharma_daily.M01AB is non-negative numeric | [PASS] |  |
| 69 | pharma_daily.M01AE is non-negative numeric | [PASS] |  |
| 70 | pharma_daily.N02BA is non-negative numeric | [PASS] |  |
| 71 | pharma_daily.N02BE is non-negative numeric | [PASS] |  |
| 72 | pharma_daily.N05B is non-negative numeric | [PASS] |  |
| 73 | pharma_daily.N05C is non-negative numeric | [PASS] |  |
| 74 | pharma_daily.R03 is non-negative numeric | [PASS] |  |
| 75 | pharma_daily.R06 is non-negative numeric | [PASS] |  |
| 76 | olist orders date range 2016–2018 | [PASS] | actual range: 2016-09-04 → 2018-10-17 |
| 77 | pharma daily date range 2014–2019 | [PASS] | actual range: 2014-01-02 → 2019-10-08 |
| 78 | Olist inventory balance: closing = opening + receipts - sales - waste | [PASS] | 92,587 rows checked |
| 79 | Olist inventory balance: no negative closing stock | [PASS] |  |
| 80 | Pharma inventory balance: closing = opening + receipts - sales - waste | [PASS] | 16,848 rows checked |
| 81 | Pharma inventory balance: no negative closing stock | [PASS] |  |
| 82 | Reproducibility: olist/suppliers.csv | [PASS] | expected 15, re-run produced 15 |
| 83 | Reproducibility: olist/product_costs.csv | [PASS] | expected 32,951, re-run produced 32,951 |
| 84 | Reproducibility: olist/order_item_discounts.csv | [PASS] | expected 112,650, re-run produced 112,650 |
| 85 | Reproducibility: olist/inventory.csv | [PASS] | expected 92,587, re-run produced 92,587 |
| 86 | Reproducibility: olist/inventory_movements.csv | [PASS] | expected 33,189, re-run produced 33,189 |
| 87 | Reproducibility: olist/purchase_orders.csv | [PASS] | expected 33,189, re-run produced 33,189 |
| 88 | Reproducibility: olist/purchase_receipts.csv | [PASS] | expected 33,189, re-run produced 33,189 |
| 89 | Reproducibility: olist/operational_costs.csv | [PASS] | expected 390, re-run produced 390 |
| 90 | Reproducibility: olist/business_targets.csv | [PASS] | expected 96, re-run produced 96 |
| 91 | Reproducibility: pharma/suppliers.csv | [PASS] | expected 8, re-run produced 8 |
| 92 | Reproducibility: pharma/pharma_product_pricing.csv | [PASS] | expected 8, re-run produced 8 |
| 93 | Reproducibility: pharma/inventory.csv | [PASS] | expected 16,848, re-run produced 16,848 |
| 94 | Reproducibility: pharma/inventory_movements.csv | [PASS] | expected 801, re-run produced 801 |
| 95 | Reproducibility: pharma/purchase_orders.csv | [PASS] | expected 801, re-run produced 801 |
| 96 | Reproducibility: pharma/purchase_receipts.csv | [PASS] | expected 801, re-run produced 801 |
| 97 | Reproducibility: pharma/product_batches.csv | [PASS] | expected 801, re-run produced 801 |
| 98 | Reproducibility: pharma/business_targets.csv | [PASS] | expected 560, re-run produced 560 |
| 99 | olist PO: actual_delivery >= order_date | [PASS] | 33,189 POs checked |
| 100 | pharma PO: actual_delivery >= order_date | [PASS] | 801 POs checked |
| 101 | Pharma batches: expiry_date > manufacture_date | [PASS] | 801 batches checked |
| 102 | Pharma batches: shelf life 180–730 days | [PASS] | min=365 days, max=546 days |
| 103 | No supplier_id overlap between ecommerce and pharma | [PASS] | clean separation |
| 104 | Olist purchase orders domain = 'ecommerce' | [PASS] |  |
| 105 | Pharma purchase orders domain = 'pharma' | [PASS] |  |
| 106 | olist/product_costs.csv: unit_cost_brl >= 0 | [PASS] | min value = 0.4000 |
| 107 | olist/purchase_orders.csv: total_cost_brl >= 0 | [PASS] | min value = 12.0600 |
| 108 | pharma/pharma_product_pricing.csv: unit_cost_eur >= 0 | [PASS] | min value = 0.2090 |
| 109 | pharma/pharma_product_pricing.csv: unit_price_eur >= 0 | [PASS] | min value = 0.6170 |
| 110 | pharma/inventory.csv: inventory_value_eur >= 0 | [PASS] | min value = 1.2021 |
| 111 | Pharma pricing: unit_price > unit_cost (margin > 0) | [PASS] |  |