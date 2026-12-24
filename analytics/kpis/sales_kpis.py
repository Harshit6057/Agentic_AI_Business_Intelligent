"""
BizIntel AI — Sales KPIs Module (Olist E-Commerce)

REAL data metrics:
  - GMV (price + freight), order count, AOV, delivery-based metrics

SIMULATED metrics (requires synthetic cost/discount data):
  - Gross profit, gross margin, discount impact
  All simulated metrics are explicitly labelled.
"""

from __future__ import annotations
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent


def compute_sales_kpis(
    orders: pd.DataFrame,
    items: pd.DataFrame,
    payments: pd.DataFrame,
    products: pd.DataFrame,
    cat_trans: pd.DataFrame,
    costs_df: Optional[pd.DataFrame] = None,
    discounts_df: Optional[pd.DataFrame] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
    category_en: Optional[str] = None,
    state: Optional[str] = None,
) -> dict:
    """
    Compute all available Sales KPIs for the given filters.
    Returns a dict of KPI name → value or {"status": "unavailable", "reason": ...}
    """
    # --- Filter delivered orders ---
    delivered = orders[orders["order_status"] == "delivered"].copy()
    delivered["purchase_date"] = pd.to_datetime(
        delivered["order_purchase_timestamp"], errors="coerce"
    )
    delivered = delivered.dropna(subset=["purchase_date"])

    if date_from:
        delivered = delivered[delivered["purchase_date"] >= pd.Timestamp(date_from)]
    if date_to:
        delivered = delivered[delivered["purchase_date"] <= pd.Timestamp(date_to)]

    # State filter (via sellers or customers — not in delivered directly)
    # We filter via order_items + products below if category specified

    delivered_ids = set(delivered["order_id"])
    del_items = items[items["order_id"].isin(delivered_ids)].copy()

    # Category filter
    if category_en:
        cat_map = dict(zip(cat_trans["product_category_name"],
                           cat_trans["product_category_name_english"]))
        p = products[["product_id", "product_category_name"]].copy()
        p["category_en"] = p["product_category_name"].map(cat_map).fillna(p["product_category_name"])
        filtered_pids = p.loc[p["category_en"] == category_en, "product_id"]
        del_items = del_items[del_items["product_id"].isin(filtered_pids)]
        delivered_ids = set(del_items["order_id"].unique())
        delivered = delivered[delivered["order_id"].isin(delivered_ids)]

    # --- REAL KPIs ---
    total_gmv_brl       = round(float(del_items["price"].sum() + del_items["freight_value"].sum()), 2)
    item_gmv_brl        = round(float(del_items["price"].sum()), 2)
    freight_total_brl   = round(float(del_items["freight_value"].sum()), 2)
    total_order_count   = int(delivered["order_id"].nunique())
    total_item_count    = int(len(del_items))
    aov_brl             = round(total_gmv_brl / max(total_order_count, 1), 2)
    avg_items_per_order = round(total_item_count / max(total_order_count, 1), 2)

    # Payment total (from payments table — customer-paid, includes installments)
    payment_per_order = payments[payments["order_id"].isin(delivered_ids)].groupby("order_id")["payment_value"].sum()
    total_payment_value = round(float(payment_per_order.sum()), 2)

    # Payment type breakdown
    payment_types = (
        payments[payments["order_id"].isin(delivered_ids)]
        .groupby("payment_type")["payment_value"].sum()
        .sort_values(ascending=False).round(2).to_dict()
    )

    # Top 10 categories by GMV
    cat_map2 = dict(zip(cat_trans["product_category_name"],
                        cat_trans["product_category_name_english"]))
    p2 = products[["product_id","product_category_name"]].copy()
    p2["category_en"] = p2["product_category_name"].map(cat_map2).fillna(p2["product_category_name"])
    items_with_cat = del_items.merge(p2[["product_id","category_en"]], on="product_id", how="left")
    items_with_cat["category_en"] = items_with_cat["category_en"].fillna("unknown")
    cat_gmv = (items_with_cat.groupby("category_en")["price"]
               .sum().sort_values(ascending=False).head(10).round(2).to_dict())

    # --- SIMULATED KPIs ---
    simulated = {}
    if costs_df is not None:
        cost_map = dict(zip(costs_df["product_id"], costs_df["unit_cost_brl"]))
        del_items_sim = del_items.copy()
        del_items_sim["unit_cost_brl"] = del_items_sim["product_id"].map(cost_map)
        del_items_sim = del_items_sim.dropna(subset=["unit_cost_brl"])

        if discounts_df is not None:
            disc_map = discounts_df.set_index(["order_id","order_item_id"])["discount_pct"].to_dict()
            del_items_sim["discount_pct"] = del_items_sim.apply(
                lambda r: disc_map.get((r["order_id"], r["order_item_id"]), 0.0), axis=1
            )
            del_items_sim["net_price"] = del_items_sim["price"] * (1 - del_items_sim["discount_pct"] / 100)
            discount_total_brl = round(float((del_items_sim["price"] - del_items_sim["net_price"]).sum()), 2)
            avg_discount_pct   = round(float(del_items_sim["discount_pct"].mean()), 2)
        else:
            del_items_sim["net_price"] = del_items_sim["price"]
            discount_total_brl = {"status": "unavailable", "reason": "discounts_df not provided"}
            avg_discount_pct   = {"status": "unavailable", "reason": "discounts_df not provided"}

        cogs_brl         = round(float(del_items_sim["unit_cost_brl"].sum()), 2)
        net_revenue_brl  = round(float(del_items_sim["net_price"].sum()), 2)
        gross_profit_brl = round(net_revenue_brl - cogs_brl, 2)
        gross_margin_pct = round(gross_profit_brl / max(net_revenue_brl, 1) * 100, 2) if net_revenue_brl > 0 else 0.0
        cost_coverage    = len(del_items_sim) / max(len(del_items), 1) * 100

        simulated = {
            "cogs_brl":          cogs_brl,
            "net_revenue_brl":   net_revenue_brl,
            "gross_profit_brl":  gross_profit_brl,
            "gross_margin_pct":  gross_margin_pct,
            "discount_total_brl":discount_total_brl,
            "avg_discount_pct":  avg_discount_pct,
            "cost_coverage_pct": round(cost_coverage, 1),
            "data_type":         "SIMULATED — synthetic cost and discount data",
        }
    else:
        simulated = {
            "gross_profit_brl": {"status": "unavailable", "reason": "costs_df not provided"},
            "gross_margin_pct": {"status": "unavailable", "reason": "costs_df not provided"},
        }

    return {
        "data_type":          "REAL",
        "filters_applied":    {
            "date_from": date_from, "date_to": date_to,
            "category": category_en, "state": state,
        },
        "total_gmv_brl":      total_gmv_brl,
        "item_gmv_brl":       item_gmv_brl,
        "freight_total_brl":  freight_total_brl,
        "total_payment_value_brl": total_payment_value,
        "total_order_count":  total_order_count,
        "total_item_count":   total_item_count,
        "aov_brl":            aov_brl,
        "avg_items_per_order": avg_items_per_order,
        "payment_type_breakdown": payment_types,
        "top_categories_by_gmv":  cat_gmv,
        "simulated_profitability": simulated,
    }


def compute_mom_yoy(orders: pd.DataFrame, items: pd.DataFrame) -> pd.DataFrame:
    """Return monthly GMV with MoM and YoY growth columns."""
    from analytics.eda.trends import olist_monthly_sales
    return olist_monthly_sales(orders, items)


if __name__ == "__main__":
    import sys, json
    sys.path.insert(0, str(ROOT))
    from analytics.eda.descriptive import load_olist, load_synthetic_olist

    olist = load_olist()
    syn   = load_synthetic_olist()

    print("Computing Sales KPIs (all time, all categories)...")
    kpis = compute_sales_kpis(
        olist["orders"], olist["items"], olist["payments"],
        olist["products"], olist["cat_trans"],
        costs_df=syn["costs"], discounts_df=syn["discounts"],
    )
    for k, v in kpis.items():
        if k not in ("simulated_profitability", "payment_type_breakdown", "top_categories_by_gmv"):
            print(f"  {k}: {v}")
    print("\nSimulated profitability:")
    for k, v in kpis["simulated_profitability"].items():
        print(f"  {k}: {v}")
    print("\nTop categories:")
    for cat, rev in list(kpis["top_categories_by_gmv"].items())[:5]:
        print(f"  {cat}: BRL {rev:,.2f}")
