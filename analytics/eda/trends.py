"""
BizIntel AI — Trend Analysis Module
Monthly/weekly/daily aggregations, MoM, YoY, moving averages.
Works on DataFrames — no DB required.
"""

from __future__ import annotations
from typing import Literal
import pandas as pd
import numpy as np


ATC_CODES = ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]


# ─── Olist Trends ────────────────────────────────────────────────────────────

def olist_monthly_sales(orders: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """
    Monthly GMV (price+freight), order count, AOV — delivered orders only.
    Returns DataFrame indexed by year_month.
    """
    delivered_ids = orders.loc[orders["order_status"] == "delivered", "order_id"]
    delivered_items = items[items["order_id"].isin(delivered_ids)].copy()

    # Attach purchase date
    date_map = orders.set_index("order_id")["order_purchase_timestamp"]
    delivered_items["purchase_date"] = pd.to_datetime(
        delivered_items["order_id"].map(date_map)
    )
    delivered_items["year_month"] = delivered_items["purchase_date"].dt.to_period("M")

    monthly = delivered_items.groupby("year_month").agg(
        gmv_brl=("price", "sum"),
        freight_brl=("freight_value", "sum"),
        item_count=("order_id", "count"),
    ).reset_index()
    monthly["total_gmv_brl"] = monthly["gmv_brl"] + monthly["freight_brl"]

    # Unique order count per month
    order_counts = (
        delivered_items.groupby("year_month")["order_id"]
        .nunique()
        .reset_index(name="order_count")
    )
    monthly = monthly.merge(order_counts, on="year_month")
    monthly["aov_brl"] = (monthly["total_gmv_brl"] / monthly["order_count"]).round(2)

    # MoM growth
    monthly = monthly.sort_values("year_month").reset_index(drop=True)
    monthly["gmv_mom_pct"] = monthly["total_gmv_brl"].pct_change().mul(100).round(2)
    monthly["orders_mom_pct"] = monthly["order_count"].pct_change().mul(100).round(2)

    # YoY growth
    monthly["year"] = monthly["year_month"].dt.year
    monthly["month"] = monthly["year_month"].dt.month
    yoy = monthly[["year", "month", "total_gmv_brl"]].copy()
    yoy["year_prev"] = yoy["year"] - 1
    yoy = yoy.merge(
        yoy[["year", "month", "total_gmv_brl"]].rename(
            columns={"year": "year_prev", "total_gmv_brl": "gmv_prev_year"}
        ),
        on=["year_prev", "month"], how="left"
    )
    monthly["gmv_yoy_pct"] = ((yoy["total_gmv_brl"] - yoy["gmv_prev_year"])
                               / yoy["gmv_prev_year"].replace(0, np.nan) * 100).round(2)

    # 3-month moving average
    monthly["gmv_ma3"] = monthly["total_gmv_brl"].rolling(3, min_periods=1).mean().round(2)

    monthly["year_month"] = monthly["year_month"].astype(str)
    return monthly.drop(columns=["year", "month"])


def olist_category_trends(orders: pd.DataFrame, items: pd.DataFrame,
                           products: pd.DataFrame, cat_trans: pd.DataFrame) -> pd.DataFrame:
    """Monthly GMV by product category (English)."""
    delivered_ids = orders.loc[orders["order_status"] == "delivered", "order_id"]
    delivered_items = items[items["order_id"].isin(delivered_ids)].copy()
    date_map = orders.set_index("order_id")["order_purchase_timestamp"]
    delivered_items["purchase_date"] = pd.to_datetime(
        delivered_items["order_id"].map(date_map)
    )
    delivered_items["year_month"] = delivered_items["purchase_date"].dt.to_period("M")

    cat_map = dict(zip(cat_trans["product_category_name"],
                       cat_trans["product_category_name_english"]))
    p = products[["product_id", "product_category_name"]].copy()
    p["category_en"] = p["product_category_name"].map(cat_map).fillna(p["product_category_name"])

    merged = delivered_items.merge(p[["product_id", "category_en"]], on="product_id", how="left")
    merged["category_en"] = merged["category_en"].fillna("unknown")

    result = merged.groupby(["year_month", "category_en"]).agg(
        gmv_brl=("price", "sum"),
        order_count=("order_id", "nunique"),
    ).reset_index()
    result["year_month"] = result["year_month"].astype(str)
    return result.sort_values(["year_month", "gmv_brl"], ascending=[True, False]).reset_index(drop=True)


# ─── Pharma Trends ───────────────────────────────────────────────────────────

def pharma_monthly_trends(monthly_df: pd.DataFrame, pricing_df: pd.DataFrame) -> pd.DataFrame:
    """
    Monthly sales volume and simulated revenue per ATC code.
    Returns long-format DataFrame.
    """
    df = monthly_df.copy()
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.rename(columns={date_col: "sale_month"})

    long = df.melt(id_vars=["sale_month"], value_vars=ATC_CODES,
                   var_name="atc_code", value_name="quantity_sold")
    long["year_month"] = long["sale_month"].dt.to_period("M").astype(str)
    long["year"] = long["sale_month"].dt.year
    long["month"] = long["sale_month"].dt.month

    price_map = dict(zip(pricing_df["atc_code"], pricing_df["unit_price_eur"]))
    cost_map  = dict(zip(pricing_df["atc_code"], pricing_df["unit_cost_eur"]))
    long["unit_price_eur"] = long["atc_code"].map(price_map)
    long["unit_cost_eur"]  = long["atc_code"].map(cost_map)
    long["simulated_revenue_eur"] = (long["quantity_sold"] * long["unit_price_eur"]).round(4)
    long["simulated_cogs_eur"]    = (long["quantity_sold"] * long["unit_cost_eur"]).round(4)
    long["simulated_gp_eur"]      = (long["simulated_revenue_eur"] - long["simulated_cogs_eur"]).round(4)
    long["data_type"] = "REAL_volume_SIMULATED_revenue"

    # MoM growth per ATC
    long = long.sort_values(["atc_code", "sale_month"]).reset_index(drop=True)
    long["volume_mom_pct"] = long.groupby("atc_code")["quantity_sold"].pct_change().mul(100).round(2)

    return long.drop(columns=["sale_month"])


def pharma_daily_trends(daily_df: pd.DataFrame) -> pd.DataFrame:
    """
    Daily total sales across all ATC codes.
    Returns wide+totals DataFrame.
    """
    df = daily_df.copy()
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.rename(columns={date_col: "sale_date"})
    df["total_units"] = df[ATC_CODES].sum(axis=1)
    df["7d_ma"] = df["total_units"].rolling(7, min_periods=1).mean().round(4)
    df["28d_ma"] = df["total_units"].rolling(28, min_periods=1).mean().round(4)
    return df[["sale_date"] + ATC_CODES + ["total_units", "7d_ma", "28d_ma"]]


if __name__ == "__main__":
    from descriptive import load_olist, load_pharma, load_synthetic_pharma

    print("Computing Olist monthly trends...")
    olist = load_olist()
    monthly = olist_monthly_sales(olist["orders"], olist["items"])
    print(monthly[["year_month", "total_gmv_brl", "order_count", "aov_brl", "gmv_mom_pct"]].to_string())

    print("\nComputing Pharma monthly trends...")
    pharma = load_pharma()
    syn_ph = load_synthetic_pharma()
    ph_trends = pharma_monthly_trends(pharma["monthly"], syn_ph["pricing"])
    summary = ph_trends.groupby("atc_code")["quantity_sold"].sum().sort_values(ascending=False)
    print(summary)
