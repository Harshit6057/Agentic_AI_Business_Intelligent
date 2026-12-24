"""
BizIntel AI — Analytics Runner Script
Runs all Phase 2 analytics modules, saves JSON results to data/reports/.
This is the Phase 2 deliverable: verified KPI computation pipeline.

Usage:
    .venv\Scripts\python.exe scripts\run_analytics.py
"""

import sys
import json
import time
from pathlib import Path
from datetime import datetime

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

REPORTS = ROOT / "data" / "reports"
REPORTS.mkdir(parents=True, exist_ok=True)

from analytics.eda.descriptive import (
    load_olist, load_pharma, load_synthetic_olist, load_synthetic_pharma,
    describe_dataframe, correlation_matrix,
)
from analytics.eda.trends import olist_monthly_sales, pharma_monthly_trends
from analytics.eda.cohort import run_cohort_analysis
from analytics.eda.rfm import compute_rfm, rfm_segment_summary
from analytics.eda.abc_analysis import abc_products, abc_categories, abc_summary
from analytics.kpis.sales_kpis import compute_sales_kpis
from analytics.kpis.customer_kpis import compute_customer_kpis
from analytics.kpis.inventory_kpis import compute_olist_inventory_kpis, compute_pharma_inventory_kpis
from analytics.kpis.operations_kpis import compute_operations_kpis
from analytics.kpis.pharma_kpis import compute_pharma_kpis

RESULTS = {}

def section(name: str):
    print(f"\n{'='*55}")
    print(f"  {name}")
    print(f"{'='*55}")

def timed(label: str, fn, *args, **kwargs):
    t = time.time()
    result = fn(*args, **kwargs)
    elapsed = round(time.time() - t, 2)
    print(f"  [{elapsed}s] {label}")
    return result

# ─── Load data ───────────────────────────────────────────────────────────────
section("LOADING DATA")
olist      = timed("Load Olist", load_olist)
pharma     = timed("Load Pharma", load_pharma)
syn_olist  = timed("Load Synthetic Olist", load_synthetic_olist)
syn_pharma = timed("Load Synthetic Pharma", load_synthetic_pharma)

# ─── EDA: Descriptive Stats ──────────────────────────────────────────────────
section("EDA: DESCRIPTIVE STATISTICS")
items_stats = timed("Describe order_items", describe_dataframe, olist["items"])
print(f"  Columns described: {len(items_stats)}")
for s in items_stats:
    print(f"    {s['column']:25s} mean={s.get('mean','N/A'):>10}  median={s.get('median','N/A'):>10}")
RESULTS["descriptive_order_items"] = items_stats

pharma_stats = timed("Describe pharma_daily", describe_dataframe, pharma["daily"])
RESULTS["descriptive_pharma_daily"] = pharma_stats

# ─── Trends ──────────────────────────────────────────────────────────────────
section("OLIST MONTHLY TRENDS")
monthly = timed("Monthly sales trends", olist_monthly_sales, olist["orders"], olist["items"])
print(f"  Months covered: {len(monthly)}")
print(f"  Date range: {monthly['year_month'].iloc[0]} → {monthly['year_month'].iloc[-1]}")
print(f"  Peak GMV month: {monthly.loc[monthly['total_gmv_brl'].idxmax(), 'year_month']} "
      f"(BRL {monthly['total_gmv_brl'].max():,.0f})")
RESULTS["olist_monthly_trends"] = monthly.to_dict("records")

section("PHARMA MONTHLY TRENDS")
pharma_trends = timed("Pharma monthly trends", pharma_monthly_trends,
                       pharma["monthly"], syn_pharma["pricing"])
print(f"  Rows: {len(pharma_trends)}")
print(f"  ATC codes: {pharma_trends['atc_code'].unique().tolist()}")
RESULTS["pharma_monthly_trends"] = pharma_trends.to_dict("records")

# ─── Cohort Analysis ─────────────────────────────────────────────────────────
section("COHORT ANALYSIS")
cohort_result = timed("Cohort analysis", run_cohort_analysis,
                       olist["orders"], olist["customers"])
print(f"  Summary: {cohort_result['summary']}")
if not cohort_result["retention_pct"].empty:
    print(f"\n  Retention % (first 6 months, 6 cohorts):")
    ret = cohort_result["retention_pct"].iloc[:6, :7]
    print("  " + ret.to_string().replace("\n", "\n  "))
RESULTS["cohort_summary"] = cohort_result["summary"]
if not cohort_result["retention_pct"].empty:
    ret_pct = cohort_result["retention_pct"].copy()
    ret_pct.index = ret_pct.index.astype(str)  # Convert Period index to string
    ret_pct.columns = [str(c) for c in ret_pct.columns]
    RESULTS["cohort_retention_pct"] = ret_pct.astype(float).to_dict()

# ─── RFM Analysis ────────────────────────────────────────────────────────────
section("RFM CUSTOMER SEGMENTATION")
rfm = timed("Compute RFM", compute_rfm,
             olist["orders"], olist["payments"], olist["customers"])
print(f"  Total customers scored: {len(rfm):,}")
seg_summary = rfm_segment_summary(rfm)
print(f"\n  Segment Summary:")
for _, row in seg_summary.iterrows():
    print(f"    {row['segment']:<22} count={row['customer_count']:>6,}  "
          f"pct={row['pct_of_total']:>5.1f}%  avg_monetary=BRL {row['avg_monetary_brl']:>8,.2f}")
RESULTS["rfm_segment_summary"] = seg_summary.to_dict("records")

# ─── ABC Analysis ────────────────────────────────────────────────────────────
section("ABC PRODUCT ANALYSIS")
abc = timed("ABC product classification",
             abc_products, olist["items"], olist["orders"],
             olist["products"], olist["cat_trans"])
abc_sum = abc_summary(abc)
print(f"\n  ABC Summary (by product):")
for cls, info in abc_sum.items():
    print(f"    Class {cls}: {info['count']:>5,} products  "
          f"BRL {info['revenue_brl']:>12,.0f}  ({info['revenue_pct']:.1f}% of revenue)")

cat_abc = timed("ABC category classification",
                 abc_categories, olist["items"], olist["orders"],
                 olist["products"], olist["cat_trans"])
print(f"\n  Top 5 Class-A categories:")
for _, row in cat_abc[cat_abc["abc_class"]=="A"].head(5).iterrows():
    print(f"    {row['category_en']:<35} BRL {row['total_gmv_brl']:>10,.0f}  ({row['revenue_pct']:.2f}%)")
RESULTS["abc_product_summary"] = abc_sum
RESULTS["abc_categories_top10"] = cat_abc.head(10).to_dict("records")

# ─── Sales KPIs ──────────────────────────────────────────────────────────────
section("SALES KPIs")
sales_kpis = timed("Sales KPIs (all time)",
                    compute_sales_kpis,
                    olist["orders"], olist["items"], olist["payments"],
                    olist["products"], olist["cat_trans"],
                    costs_df=syn_olist["costs"], discounts_df=syn_olist["discounts"])
print(f"  Total GMV (BRL):         {sales_kpis['total_gmv_brl']:>15,.2f}")
print(f"  Total orders:            {sales_kpis['total_order_count']:>15,}")
print(f"  AOV (BRL):               {sales_kpis['aov_brl']:>15,.2f}")
print(f"  Total payment value (BRL):{sales_kpis['total_payment_value_brl']:>14,.2f}")
sim = sales_kpis["simulated_profitability"]
print(f"  [SIMULATED] Gross profit (BRL):   {sim.get('gross_profit_brl','N/A')}")
print(f"  [SIMULATED] Gross margin (%):     {sim.get('gross_margin_pct','N/A')}")
print(f"  [SIMULATED] Avg discount (%):     {sim.get('avg_discount_pct','N/A')}")
RESULTS["sales_kpis"] = {k: v for k, v in sales_kpis.items()
                           if k not in ("top_categories_by_gmv","payment_type_breakdown","simulated_profitability")}
RESULTS["sales_kpis"]["top_categories_by_gmv"] = sales_kpis["top_categories_by_gmv"]
RESULTS["sales_kpis"]["simulated_profitability"] = {
    k: v for k, v in sim.items() if k not in ("data_type",)
}

# ─── Customer KPIs ───────────────────────────────────────────────────────────
section("CUSTOMER KPIs")
cust_kpis = timed("Customer KPIs",
                   compute_customer_kpis,
                   olist["orders"], olist["payments"], olist["customers"], olist["reviews"])
print(f"  Unique customers:        {cust_kpis['total_unique_customers']:>15,}")
print(f"  Repeat purchase rate:    {cust_kpis['repeat_purchase_rate_pct']:>14.2f}%")
print(f"  Avg CLV (BRL):           {cust_kpis['avg_clv_brl']:>15,.2f}")
print(f"  Churn proxy (%):         {cust_kpis['churn_proxy_pct']:>14.2f}%")
print(f"  Avg review score:        {cust_kpis['avg_review_score']:>15.3f}")
print(f"  NPS proxy:               {cust_kpis['nps_proxy']:>15.2f}")
RESULTS["customer_kpis"] = {k: v for k, v in cust_kpis.items()
                              if k != "review_score_distribution"}

# ─── Inventory KPIs ──────────────────────────────────────────────────────────
section("INVENTORY KPIs (SIMULATED)")
inv_kpis = timed("Olist inventory KPIs",
                  compute_olist_inventory_kpis,
                  syn_olist["inventory"], syn_olist["suppliers"])
print(f"  [SIMULATED] Portfolio annualized turnover: {inv_kpis['portfolio_annualized_turnover']}")
print(f"  [SIMULATED] Portfolio Days of Inventory:  {inv_kpis['portfolio_days_of_inventory']} days")
print(f"  [SIMULATED] Median product turnover:      {inv_kpis['median_product_annualized_turnover']}")
print(f"  [SIMULATED] Total inventory value (BRL):  {inv_kpis['total_current_inventory_value_brl']:,.2f}")
print(f"  Overstock products:  {inv_kpis['overstock_products']:,}")
RESULTS["olist_inventory_kpis"] = {k: v for k, v in inv_kpis.items() if k != "per_product_summary"}

ph_inv_kpis = timed("Pharma inventory KPIs",
                     compute_pharma_inventory_kpis,
                     syn_pharma["inventory"], syn_pharma["pricing"], syn_pharma["batches"])
print(f"  [SIMULATED] Pharma portfolio turnover: {ph_inv_kpis['portfolio_annualized_turnover']}")
print(f"  [SIMULATED] Pharma Days of Inventory:  {ph_inv_kpis['portfolio_days_of_inventory']}")
RESULTS["pharma_inventory_kpis"] = {k: v for k, v in ph_inv_kpis.items() if k != "per_atc_code"}

# ─── Operations KPIs ─────────────────────────────────────────────────────────
section("OPERATIONS KPIs")
ops_kpis = timed("Operations KPIs",
                  compute_operations_kpis,
                  olist["orders"], olist["items"],
                  suppliers_df=syn_olist["suppliers"], po_df=syn_olist["po"])
print(f"  Total orders:            {ops_kpis['total_orders']:>15,}")
print(f"  On-time delivery rate:   {ops_kpis['on_time_delivery_rate_pct']:>14.2f}%")
print(f"  Avg delivery days:       {ops_kpis['avg_total_delivery_days']:>15.2f}")
print(f"  Cancellation rate:       {ops_kpis['cancellation_rate_pct']:>14.2f}%")
print(f"  [SIMULATED] Supplier OTD:{ops_kpis['supplier_performance'].get('supplier_on_time_pct','N/A')}")
RESULTS["operations_kpis"] = {k: v for k, v in ops_kpis.items()
                                if k not in ("supplier_performance","order_status_distribution")}
RESULTS["operations_kpis"]["supplier_on_time_pct"] = (
    ops_kpis["supplier_performance"].get("supplier_on_time_pct","N/A")
)

# ─── Pharma KPIs ─────────────────────────────────────────────────────────────
section("PHARMA KPIs")
ph_kpis = timed("Pharma KPIs",
                 compute_pharma_kpis,
                 pharma["daily"], pharma["monthly"], pricing_df=syn_pharma["pricing"])
print(f"  Total units sold (all):  {ph_kpis['total_all_units_sold']:>15,.2f}")
print(f"  Best category:           {ph_kpis['best_volume_category']}")
print(f"  Best demand month:       {ph_kpis['best_demand_month']}")
print(f"  Best demand weekday:     {ph_kpis['best_demand_weekday']}")
sf = ph_kpis["simulated_financials"]
print(f"  [SIMULATED] Revenue (EUR):     {sf.get('total_simulated_revenue_eur','N/A')}")
print(f"  [SIMULATED] Gross margin (%):  {sf.get('total_simulated_gross_margin_pct','N/A')}")
RESULTS["pharma_kpis"] = {k: v for k, v in ph_kpis.items()
                           if k not in ("volume_by_atc_code","simulated_financials")}
RESULTS["pharma_kpis"]["simulated_financials_totals"] = {
    k: v for k, v in sf.items() if k != "per_atc_code"
}

# ─── Save results ─────────────────────────────────────────────────────────────
section("SAVING RESULTS")
out_path = REPORTS / "phase2_analytics_results.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump({"generated_at": datetime.now().isoformat(), "results": RESULTS},
              f, indent=2, default=str)
print(f"  Saved → {out_path}")

print("\n" + "="*55)
print("  Phase 2 Analytics: ALL MODULES COMPLETED")
print("="*55)
