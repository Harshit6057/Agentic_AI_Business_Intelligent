# BizIntel AI — Data Dictionary

**Generated:** 2026-12-24 16:48:16  
**Status:** Auto-generated from dataset inspection

---

## Table of Contents

1. [E-Commerce Domain (Olist)](#e-commerce-domain-olist)
2. [Pharma Domain](#pharma-domain)
3. [Real vs Synthetic Data Summary](#real-vs-synthetic-data-summary)

---

## E-Commerce Domain (Olist)

**Source:** Olist Brazilian E-Commerce Dataset (Kaggle)  
**Date range:** September 2016 – August 2018  
**Currency:** Brazilian Real (BRL)  
**Synthetic data:** None in these tables — procurement costs, discounts, inventory are generated separately.

### olist_customers

- **Rows:** 99,441  
- **Columns:** 5  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| customer_id | object | 0 | 0.0% | 99,441 | 06b8999e2fba1a1fbc88172c00ba8bc7:1, c023f30c1147aeb0358474f3b1dbc707:1, b5cbf43f42281920a175fc99650c91d6:1 |
| customer_unique_id | object | 0 | 0.0% | 96,096 | 8d50f5eadf50201ccdcedfb9e2ac8455:17, 3e43e6105506432c953e165fb2acf44c:9, 1b6c7548a2a1f9037c1fd3ddfed95f33:7 |
| customer_zip_code_prefix | int64 | 0 | 0.0% | 14,994 | min=1003.0, max=99990.0, mean=35137.4746 |
| customer_city | object | 0 | 0.0% | 4,119 | sao paulo:15540, rio de janeiro:6882, belo horizonte:2773 |
| customer_state | object | 0 | 0.0% | 27 | SP:41746, RJ:12852, MG:11635 |

### olist_orders

- **Rows:** 99,441  
- **Columns:** 8  
- **Duplicate rows:** 0  
- **Data quality score:** 99.7/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| order_id | object | 0 | 0.0% | 99,441 | e481f51cbdc54678b7cc49136f2d6af7:1, f01059d0d674e1282df4e8fbbe015aa2:1, fbc17f0f2a2125054d5ac5c22d2d5120:1 |
| customer_id | object | 0 | 0.0% | 99,441 | 9ef432eb6251297304e76186b10a928d:1, 413f7e58270a32396af030a075b924be:1, eb4350b67a0264c67e5e06a038e4afbb:1 |
| order_status | object | 0 | 0.0% | 8 | delivered:96478, shipped:1107, canceled:625 |
| order_purchase_timestamp | datetime64[ns] | 0 | 0.0% | 98,875 | range: 2016-09-04 21:15:19 → 2018-10-17 17:30:18 |
| order_approved_at | datetime64[ns] | 160 | 0.16% | 90,733 | range: 2016-09-15 12:16:38 → 2018-09-03 17:40:06 |
| order_delivered_carrier_date | datetime64[ns] | 1,783 | 1.79% | 81,018 | range: 2016-10-08 10:34:01 → 2018-09-11 19:48:28 |
| order_delivered_customer_date | datetime64[ns] | 2,965 | 2.98% | 95,664 | range: 2016-10-11 13:46:32 → 2018-10-17 13:22:46 |
| order_estimated_delivery_date | datetime64[ns] | 0 | 0.0% | 459 | range: 2016-09-30 00:00:00 → 2018-11-12 00:00:00 |

### olist_order_items

- **Rows:** 112,650  
- **Columns:** 7  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| order_id | object | 0 | 0.0% | 98,666 | 8272b63d03f5f79c56e9e4120aec44ef:21, 1b15974a0141d54e36626dca3fdc731a:20, ab14fdcfbe524636d65ee38360e22ce8:20 |
| order_item_id | int64 | 0 | 0.0% | 21 | min=1.0, max=21.0, mean=1.1978 |
| product_id | object | 0 | 0.0% | 32,951 | aca2eb7d00ea1a7b8ebd4e68314663af:527, 99a4788cb24856965c36a24e339b6058:488, 422879e10f46682990de24d770e7f83d:484 |
| seller_id | object | 0 | 0.0% | 3,095 | 6560211a19b47992c3666cc44a7e94c0:2033, 4a3ca9315b744ce9f8e9374361493884:1987, 1f50f920176fa81dab994f9023523100:1931 |
| shipping_limit_date | datetime64[ns] | 0 | 0.0% | 93,318 | range: 2016-09-19 00:15:34 → 2020-04-09 22:35:08 |
| price | float64 | 0 | 0.0% | 5,968 | min=0.85, max=6735.0, mean=120.6537 |
| freight_value | float64 | 0 | 0.0% | 6,999 | min=0.0, max=409.68, mean=19.9903 |

### olist_order_payments

- **Rows:** 103,886  
- **Columns:** 5  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| order_id | object | 0 | 0.0% | 99,440 | fa65dad1b0e818e3ccc5cb0e39231352:29, ccf804e764ed5650cd8759557269dc13:26, 285c2e15bebd4ac83635ccc563dc71f4:22 |
| payment_sequential | int64 | 0 | 0.0% | 29 | min=1.0, max=29.0, mean=1.0927 |
| payment_type | object | 0 | 0.0% | 5 | credit_card:76795, boleto:19784, voucher:5775 |
| payment_installments | int64 | 0 | 0.0% | 24 | min=0.0, max=24.0, mean=2.8533 |
| payment_value | float64 | 0 | 0.0% | 29,077 | min=0.0, max=13664.08, mean=154.1004 |

### olist_order_reviews

- **Rows:** 99,224  
- **Columns:** 7  
- **Duplicate rows:** 0  
- **Data quality score:** 89.5/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| review_id | object | 0 | 0.0% | 98,410 | 7b606b0d57b078384f0b58eac1d41d78:3, dbdf1ea31790c8ecfcc6750525661a9b:3, 32415bbf6e341d5d517080a796f79b5c:3 |
| order_id | object | 0 | 0.0% | 98,673 | c88b1d1b157a9999ce368f218a407141:3, 8e17072ec97ce29f0e1f111e598b0c85:3, df56136b8031ecd28e200bb18e6ddb2e:3 |
| review_score | int64 | 0 | 0.0% | 5 | min=1.0, max=5.0, mean=4.0864 |
| review_comment_title | object | 87,656 | 88.34% | 4,527 | Recomendo:423, recomendo:345, Bom:293 |
| review_comment_message | object | 58,247 | 58.7% | 36,159 | Muito bom:230, Bom:189, muito bom:122 |
| review_creation_date | datetime64[ns] | 0 | 0.0% | 636 | range: 2016-10-02 00:00:00 → 2018-08-31 00:00:00 |
| review_answer_timestamp | datetime64[ns] | 0 | 0.0% | 98,248 | range: 2016-10-07 18:32:28 → 2018-10-29 12:27:35 |

### olist_products

- **Rows:** 32,951  
- **Columns:** 9  
- **Duplicate rows:** 0  
- **Data quality score:** 99.6/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| product_id | object | 0 | 0.0% | 32,951 | 1e9e8ef04dbcff4541ed26657ea517e5:1, d05cc9afc85771f597cf4bc9d8f12546:1, 71b7afd92c42feab780d5ea512fc7348:1 |
| product_category_name | object | 610 | 1.85% | 73 | cama_mesa_banho:3029, esporte_lazer:2867, moveis_decoracao:2657 |
| product_name_lenght | float64 | 610 | 1.85% | 66 | min=5.0, max=76.0, mean=48.4769 |
| product_description_lenght | float64 | 610 | 1.85% | 2,960 | min=4.0, max=3992.0, mean=771.4953 |
| product_photos_qty | float64 | 610 | 1.85% | 19 | min=1.0, max=20.0, mean=2.189 |
| product_weight_g | float64 | 2 | 0.01% | 2,204 | min=0.0, max=40425.0, mean=2276.4725 |
| product_length_cm | float64 | 2 | 0.01% | 99 | min=7.0, max=105.0, mean=30.8151 |
| product_height_cm | float64 | 2 | 0.01% | 102 | min=2.0, max=105.0, mean=16.9377 |
| product_width_cm | float64 | 2 | 0.01% | 95 | min=6.0, max=118.0, mean=23.1967 |

### olist_sellers

- **Rows:** 3,095  
- **Columns:** 4  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| seller_id | object | 0 | 0.0% | 3,095 | 3442f8959a84dea7ee197c632cb2df15:1, e26901d5ab434ce92fd9b5c256820a4e:1, 7e3f87d16fb353f408d467e74fbd8014:1 |
| seller_zip_code_prefix | int64 | 0 | 0.0% | 2,246 | min=1001.0, max=99730.0, mean=32291.0595 |
| seller_city | object | 0 | 0.0% | 611 | sao paulo:694, curitiba:127, rio de janeiro:96 |
| seller_state | object | 0 | 0.0% | 23 | SP:1849, PR:349, MG:244 |

### olist_geolocation

- **Rows:** 1,000,163  
- **Columns:** 5  
- **Duplicate rows:** 261,831  
- **Data quality score:** 86.9/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| geolocation_zip_code_prefix | int64 | 0 | 0.0% | 19,015 | min=1001.0, max=99990.0, mean=36574.1665 |
| geolocation_lat | float64 | 0 | 0.0% | 717,360 | min=-36.6053744107061, max=45.06593318269697, mean=-21.1762 |
| geolocation_lng | float64 | 0 | 0.0% | 717,613 | min=-101.46676644931476, max=121.10539381057764, mean=-46.3905 |
| geolocation_city | object | 0 | 0.0% | 8,011 | sao paulo:135800, rio de janeiro:62151, belo horizonte:27805 |
| geolocation_state | object | 0 | 0.0% | 27 | SP:404268, MG:126336, RJ:121169 |

### product_category_translation

- **Rows:** 71  
- **Columns:** 2  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique | Notes |
|--------|------|-------|-------|--------|-------|
| product_category_name | object | 0 | 0.0% | 71 | beleza_saude:1, alimentos:1, fashion_esporte:1 |
| product_category_name_english | object | 0 | 0.0% | 71 | health_beauty:1, food:1, fashion_sport:1 |

### Olist Extra Statistics (from actual data)

- **order_status_distribution:** {'delivered': 96478, 'shipped': 1107, 'canceled': 625, 'unavailable': 609, 'invoiced': 314, 'processing': 301, 'created': 5, 'approved': 2}
- **total_gmv_brl:** 15843553.24
- **avg_item_price_brl:** 120.65
- **unique_products:** 32951
- **unique_sellers:** 3095
- **avg_review_score:** 4.086
- **review_score_distribution:** {1: 11424, 2: 3151, 3: 8179, 4: 19142, 5: 57328}
- **total_customers_customer_id:** 99441
- **unique_customers_customer_unique_id:** 96096
- **unique_product_categories:** 73
- **products_missing_category:** 610

---

## Pharma Domain

**Source:** Pharma Sales Data (Kaggle)  
**Date range:** January 2014 – October 2019  
**Unit:** Quantity sold (packs/units) — NOT currency  
**Note:** ATC codes represent drug categories, not individual products.  
**Synthetic data:** Prices, costs, inventory are generated separately.

**ATC Code Descriptions:**
- **M01AB:** Anti-inflammatory / Acetic acid derivatives (e.g. Diclofenac)
- **M01AE:** Anti-inflammatory / Propionic acid derivatives (e.g. Ibuprofen)
- **N02BA:** Salicylic acid and derivatives (e.g. Aspirin)
- **N02BE:** Anilides (e.g. Paracetamol / Acetaminophen)
- **N05B:** Anxiolytics (e.g. Diazepam)
- **N05C:** Hypnotics and sedatives
- **R03:** Drugs for obstructive airway diseases (e.g. Salbutamol)
- **R06:** Antihistamines (e.g. Cetirizine)

### pharma_daily

- **Rows:** 2,106  
- **Columns:** 13  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique |
|--------|------|-------|-------|--------|
| datum | object | 0 | 0.0% | 2,106 |
| M01AB | float64 | 0 | 0.0% | 218 |
| M01AE | float64 | 0 | 0.0% | 694 |
| N02BA | float64 | 0 | 0.0% | 199 |
| N02BE | float64 | 0 | 0.0% | 713 |
| N05B | float64 | 0 | 0.0% | 77 |
| N05C | float64 | 0 | 0.0% | 20 |
| R03 | float64 | 0 | 0.0% | 64 |
| R06 | float64 | 0 | 0.0% | 98 |
| Year | int64 | 0 | 0.0% | 6 |
| Month | int64 | 0 | 0.0% | 12 |
| Hour | int64 | 0 | 0.0% | 3 |
| Weekday Name | object | 0 | 0.0% | 7 |

### pharma_hourly

- **Rows:** 50,532  
- **Columns:** 13  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique |
|--------|------|-------|-------|--------|
| datum | object | 0 | 0.0% | 50,532 |
| M01AB | float64 | 0 | 0.0% | 80 |
| M01AE | float64 | 0 | 0.0% | 271 |
| N02BA | float64 | 0 | 0.0% | 82 |
| N02BE | float64 | 0 | 0.0% | 362 |
| N05B | float64 | 0 | 0.0% | 41 |
| N05C | float64 | 0 | 0.0% | 14 |
| R03 | float64 | 0 | 0.0% | 41 |
| R06 | float64 | 0 | 0.0% | 38 |
| Year | int64 | 0 | 0.0% | 6 |
| Month | int64 | 0 | 0.0% | 12 |
| Hour | int64 | 0 | 0.0% | 24 |
| Weekday Name | object | 0 | 0.0% | 7 |

### pharma_monthly

- **Rows:** 70  
- **Columns:** 9  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique |
|--------|------|-------|-------|--------|
| datum | object | 0 | 0.0% | 70 |
| M01AB | float64 | 0 | 0.0% | 70 |
| M01AE | float64 | 0 | 0.0% | 70 |
| N02BA | float64 | 0 | 0.0% | 70 |
| N02BE | float64 | 0 | 0.0% | 70 |
| N05B | float64 | 0 | 0.0% | 66 |
| N05C | float64 | 0 | 0.0% | 29 |
| R03 | float64 | 0 | 0.0% | 60 |
| R06 | float64 | 0 | 0.0% | 70 |

### pharma_weekly

- **Rows:** 302  
- **Columns:** 9  
- **Duplicate rows:** 0  
- **Data quality score:** 100.0/100  

| Column | Type | Nulls | Null% | Unique |
|--------|------|-------|-------|--------|
| datum | object | 0 | 0.0% | 302 |
| M01AB | float64 | 0 | 0.0% | 260 |
| M01AE | float64 | 0 | 0.0% | 300 |
| N02BA | float64 | 0 | 0.0% | 222 |
| N02BE | float64 | 0 | 0.0% | 293 |
| N05B | float64 | 0 | 0.0% | 115 |
| N05C | float64 | 0 | 0.0% | 24 |
| R03 | float64 | 0 | 0.0% | 97 |
| R06 | float64 | 0 | 0.0% | 169 |

### Pharma Extra Statistics (from actual data)

- **daily_total_M01AB:** 10600.94
- **daily_mean_M01AB:** 5.0337
- **daily_total_M01AE:** 8204.62
- **daily_mean_M01AE:** 3.8958
- **daily_total_N02BA:** 8172.21
- **daily_mean_N02BA:** 3.8804
- **daily_total_N02BE:** 63005.4
- **daily_mean_N02BE:** 29.9171
- **daily_total_N05B:** 18645.74
- **daily_mean_N05B:** 8.8536
- **daily_total_N05C:** 1249.96
- **daily_mean_N05C:** 0.5935
- **daily_total_R03:** 11608.82
- **daily_mean_R03:** 5.5123
- **daily_total_R06:** 6107.82
- **daily_mean_R06:** 2.9002
- **monthly_total_M01AB:** 10499.44
- **monthly_total_M01AE:** 8156.0
- **monthly_total_N02BA:** 8051.46
- **monthly_total_N02BE:** 62477.95
- **monthly_total_N05B:** 18348.3
- **monthly_total_N05C:** 1249.0
- **monthly_total_R03:** 11737.25
- **monthly_total_R06:** 6066.38

---

## Real vs Synthetic Data Summary

| Data Type | Domain | Source | Available KPIs |
|-----------|--------|--------|----------------|
| Real | ecommerce | Olist Brazilian E-Commerce Dataset (Kaggle) | Total GMV (price + freight); Order volume; Average order value; Order status distribution … |
| Real | pharma | Pharma Sales Data (Kaggle) | Sales volume by ATC category; MoM and YoY volume growth; Seasonal demand patterns; Weekday vs weekend demand … |

### KPIs Requiring Synthetic Data

- Gross profit (requires unit_cost)
- Gross profit margin (requires unit_cost)
- Pharma revenue (requires unit_price)
- Stockout rate (requires inventory observations)
- Inventory turnover (requires inventory + cost)
- Days of inventory (requires inventory)
- Reorder point and safety stock
- Expiry wastage
- Supplier lead time performance

### Synthetic Data to Generate


**Ecommerce workspace:**
- Product procurement costs (unit_cost per product)
- Discount percentages per order item
- Inventory levels (opening/closing stock per product per day)
- Supplier records (name, country, lead time)
- Purchase orders and receipts
- Operational costs (warehouse, logistics)
- Business targets (monthly GMV, order volume)

**Pharma workspace:**
- Unit price per ATC code (packs do not have prices in dataset)
- Unit cost per ATC code
- Daily inventory (opening/closing stock, reorder point, safety stock)
- Supplier records
- Purchase orders
- Product batch records with expiry dates
- Business targets (monthly volume by category)