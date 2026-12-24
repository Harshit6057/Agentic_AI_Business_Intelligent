# BizIntel AI — DAX Measures Reference

**Power BI Desktop** | Model: bizintel_ai  
All measures reference the star schema views or CSV-imported tables.  
**REAL** = from source dataset. **SIMULATED** = requires synthetic cost/price data.

---

## How to Add DAX Measures

1. In Power BI Desktop, go to **Model** view or **Report** view
2. Right-click any table → **New measure**
3. Paste the DAX formula and press Enter
4. Rename the measure to match the name in this document

---

## 1. Sales Measures (E-Commerce — REAL)

```dax
// Total GMV — sum of item price + freight for delivered orders
[Total GMV BRL] =
SUMX(
    'fact_order_items',
    'fact_order_items'[item_price_brl] + 'fact_order_items'[freight_value_brl]
)

// Total orders (deduplicated)
[Total Orders] =
DISTINCTCOUNT('fact_order_items'[order_id])

// Average Order Value
[AOV BRL] =
DIVIDE([Total GMV BRL], [Total Orders], 0)

// Total Items Sold
[Total Items] =
COUNTROWS('fact_order_items')

// Average Items per Order
[Avg Items Per Order] =
DIVIDE([Total Items], [Total Orders], 0)

// GMV Month-over-Month %
[GMV MoM %] =
VAR CurrentMonth = MAX('dim_date'[month_start])
VAR PrevMonth = EDATE(CurrentMonth, -1)
VAR CurrentGMV =
    CALCULATE([Total GMV BRL], 'dim_date'[month_start] = CurrentMonth)
VAR PrevGMV =
    CALCULATE([Total GMV BRL], 'dim_date'[month_start] = PrevMonth)
RETURN
    IF(PrevGMV = 0, BLANK(),
       DIVIDE(CurrentGMV - PrevGMV, PrevGMV) * 100)

// GMV Year-over-Year %
[GMV YoY %] =
VAR CurrentYear = MAX('dim_date'[year])
VAR CurrentMonthNum = MAX('dim_date'[month])
VAR CurrentGMV =
    CALCULATE([Total GMV BRL],
        'dim_date'[year] = CurrentYear,
        'dim_date'[month] = CurrentMonthNum)
VAR PrevGMV =
    CALCULATE([Total GMV BRL],
        'dim_date'[year] = CurrentYear - 1,
        'dim_date'[month] = CurrentMonthNum)
RETURN
    IF(PrevGMV = 0, BLANK(),
       DIVIDE(CurrentGMV - PrevGMV, PrevGMV) * 100)

// 3-Month Moving Average GMV
[GMV 3M Moving Avg BRL] =
AVERAGEX(
    DATESINPERIOD('dim_date'[date_key], LASTDATE('dim_date'[date_key]), -3, MONTH),
    CALCULATE(
        SUMX('fact_order_items',
             'fact_order_items'[item_price_brl] + 'fact_order_items'[freight_value_brl])
    )
)

// Total Payment Value (customer-paid, includes installments)
[Total Payment Value BRL] =
CALCULATE(
    SUM('order_payments'[payment_value]),
    USERELATIONSHIP('fact_order_items'[order_id], 'order_payments'[order_id])
)
```

---

## 2. Profitability Measures (SIMULATED)

```dax
// Simulated COGS
[Sim COGS BRL] =
SUMX(
    FILTER('fact_order_items', NOT(ISBLANK('fact_order_items'[simulated_unit_cost_brl]))),
    'fact_order_items'[simulated_unit_cost_brl]
)

// Simulated Net Revenue (after discount)
[Sim Net Revenue BRL] =
SUMX(
    'fact_order_items',
    'fact_order_items'[simulated_net_price_brl]
)

// Simulated Gross Profit
[Sim Gross Profit BRL] =
SUMX(
    FILTER('fact_order_items', NOT(ISBLANK('fact_order_items'[simulated_gross_profit_brl]))),
    'fact_order_items'[simulated_gross_profit_brl]
)

// Simulated Gross Margin %
[Sim Gross Margin %] =
DIVIDE([Sim Gross Profit BRL], [Sim Net Revenue BRL], 0) * 100

// Simulated Total Discount
[Sim Total Discount BRL] =
SUMX(
    FILTER('fact_order_items', NOT(ISBLANK('fact_order_items'[simulated_discount_brl]))),
    'fact_order_items'[simulated_discount_brl]
)

// Simulated Average Discount %
[Sim Avg Discount %] =
AVERAGEX(
    FILTER('fact_order_items', NOT(ISBLANK('fact_order_items'[simulated_discount_pct]))),
    'fact_order_items'[simulated_discount_pct]
)

// Label for conditional formatting
[Is Simulated] = "SIMULATED — Do not present as actual financial results"
```

---

## 3. Delivery & Operations Measures (REAL)

```dax
// On-Time Delivery Rate %
[OTD Rate %] =
DIVIDE(
    COUNTROWS(FILTER('fact_order_items', 'fact_order_items'[is_on_time] = TRUE())),
    COUNTROWS(FILTER('fact_order_items', NOT(ISBLANK('fact_order_items'[delivery_delay_days])))),
    0
) * 100

// Total Late Deliveries
[Late Deliveries] =
COUNTROWS(
    FILTER('fact_order_items',
        'fact_order_items'[delivery_delay_days] > 0)
)

// Average Delivery Delay (days, late orders only)
[Avg Delay Days] =
AVERAGEX(
    FILTER('fact_order_items', 'fact_order_items'[delivery_delay_days] > 0),
    'fact_order_items'[delivery_delay_days]
)

// Average Total Delivery Days
[Avg Total Delivery Days] =
AVERAGEX(
    FILTER('fact_order_items',
        NOT(ISBLANK('fact_order_items'[delivered_date])) &&
        NOT(ISBLANK('fact_order_items'[order_date]))),
    'fact_order_items'[delivered_date] - 'fact_order_items'[order_date]
)
```

---

## 4. Customer Measures (REAL)

```dax
// Total Unique Customers (by customer_unique_id)
[Unique Customers] =
DISTINCTCOUNT('fact_order_items'[customer_unique_id])

// Customers with Repeat Orders
[Repeat Customers] =
COUNTROWS(
    FILTER(
        SUMMARIZE('fact_order_items',
            'fact_order_items'[customer_unique_id],
            "order_count", DISTINCTCOUNT('fact_order_items'[order_id])),
        [order_count] > 1
    )
)

// Repeat Purchase Rate %
[Repeat Purchase Rate %] =
DIVIDE([Repeat Customers], [Unique Customers], 0) * 100

// Average Customer Lifetime GMV
[Avg CLV BRL] =
DIVIDE([Total GMV BRL], [Unique Customers], 0)
```

---

## 5. Pharmaceutical Measures (REAL volume, SIMULATED revenue)

```dax
// Total Units Sold (all ATC codes)
[Ph Total Units] =
SUM('fact_pharma_sales'[quantity_sold_units])

// Best Performing Category (by volume)
[Ph Best Category] =
MAXX(
    TOPN(1,
        SUMMARIZE('fact_pharma_sales',
            'fact_pharma_sales'[atc_code],
            "vol", SUM('fact_pharma_sales'[quantity_sold_units])),
        [vol], DESC),
    'fact_pharma_sales'[atc_code]
)

// Simulated Pharma Revenue
[Ph Sim Revenue EUR] =
SUMX('fact_pharma_sales',
     'fact_pharma_sales'[simulated_revenue_eur])

// Simulated Pharma Gross Profit
[Ph Sim Gross Profit EUR] =
SUMX('fact_pharma_sales',
     'fact_pharma_sales'[simulated_gross_profit_eur])

// Simulated Pharma Gross Margin %
[Ph Sim Gross Margin %] =
DIVIDE([Ph Sim Gross Profit EUR], [Ph Sim Revenue EUR], 0) * 100

// Pharma YoY Volume Growth %
[Ph Volume YoY %] =
VAR CurYear  = MAX('fact_pharma_sales'[sale_year])
VAR CurMonth = MAX('fact_pharma_sales'[sale_month_num])
VAR CurVol   = CALCULATE([Ph Total Units],
                   'fact_pharma_sales'[sale_year] = CurYear,
                   'fact_pharma_sales'[sale_month_num] = CurMonth)
VAR PrevVol  = CALCULATE([Ph Total Units],
                   'fact_pharma_sales'[sale_year] = CurYear - 1,
                   'fact_pharma_sales'[sale_month_num] = CurMonth)
RETURN
    IF(PrevVol = 0, BLANK(),
       DIVIDE(CurVol - PrevVol, PrevVol) * 100)

// Simulated Expiry Waste (monthly)
[Ph Sim Expiry Waste Units] =
SUM('fact_pharma_sales'[simulated_avg_monthly_stock]) * 0.005
// Note: 0.5% daily rate × 30 days approximation
```

---

## 6. Inventory Measures (SIMULATED)

```dax
// Total Current Inventory Value (Olist)
[Inv Total Value BRL] =
CALCULATE(
    SUMX(
        TOPN(1,
             FILTER('inventory_snapshots',
                    'inventory_snapshots'[product_id] = EARLIER('inventory_snapshots'[product_id])),
             'inventory_snapshots'[snapshot_date], DESC),
        'inventory_snapshots'[inventory_value_brl]
    )
)
// Simplified version: use latest snapshot per product

// Stockout Rate % (approximate)
[Inv Stockout Rate %] =
DIVIDE(
    COUNTROWS(FILTER('inventory_snapshots', 'inventory_snapshots'[closing_stock] <= 0.01)),
    COUNTROWS('inventory_snapshots'),
    0
) * 100

// Average Reorder Point
[Avg Reorder Point] =
AVERAGE('inventory_snapshots'[reorder_point])

// Overstock Products Count
[Overstock Products] =
COUNTROWS(
    FILTER(
        SUMMARIZE('inventory_snapshots',
            'inventory_snapshots'[product_id],
            "avg_close",  AVERAGE('inventory_snapshots'[closing_stock]),
            "avg_sold",   AVERAGE('inventory_snapshots'[units_sold])),
        [avg_close] > 2 * [avg_sold]
    )
)
```

---

## 7. ABC Classification Measure

```dax
// ABC Class based on cumulative GMV %
[ABC Class] =
VAR CurrentCategory = MAX('dim_product'[category_en])
VAR TotalRevenue = CALCULATE([Total GMV BRL], ALL('dim_product'))
VAR CategoryRevenue = [Total GMV BRL]
VAR CumulativePct =
    CALCULATE(
        [Total GMV BRL],
        FILTER(
            ALL('dim_product'),
            CALCULATE([Total GMV BRL], ALL('dim_product')) >= CategoryRevenue
        )
    ) / TotalRevenue * 100
RETURN
    IF(CumulativePct <= 80, "A",
       IF(CumulativePct <= 95, "B", "C"))
```

---

## Usage Notes

- Measures prefixed `[Sim ...]` and `[Ph Sim ...]` use **SIMULATED** synthetic data
- Always pair simulated measures with the `[Is Simulated]` label in tooltips
- Use `FORMAT([Total GMV BRL], "BRL #,##0.00")` for Brazilian Real formatting
- Use `FORMAT([Ph Sim Revenue EUR], "€#,##0.00")` for Euro formatting
- Apply conditional formatting: simulated cells → amber background (`#FFF2CC`)
