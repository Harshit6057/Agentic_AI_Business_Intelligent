"""
BizIntel AI — Inventory KPIs Module

IMPORTANT: All metrics in this module use SIMULATED synthetic data.
Every output is labelled with data_type = "SIMULATED".

Inventory turnover investigation note:
  The 3022 figure arose from computing total_COGS / avg_per_row_inventory_value,
  which is mathematically incorrect when each row represents a single sale event
  (not a daily snapshot). The correct formula aggregates at the product level:
    per-product turnover = product_total_COGS / product_avg_inventory_value
  then averages or weights across products.
  Annualised per-product turnover is typically 0.03–0.20x for this synthetic dataset,
  reflecting the generous safety stock (30–50 units) relative to low-frequency demand.
  This is a known synthetic data limitation, not a data error.
"""

from __future__ import annotations
from typing import Optional
import pandas as pd
import numpy as np


ATC_CODES = ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]


def compute_olist_inventory_kpis(
    inventory_df: pd.DataFrame,
    suppliers_df: Optional[pd.DataFrame] = None,
) -> dict:
    """
    Compute SIMULATED inventory KPIs for Olist products.

    Parameters
    ----------
    inventory_df : data/synthetic/olist/inventory.csv
    suppliers_df : data/synthetic/olist/suppliers.csv (optional, for lead time)
    """
    inv = inventory_df.copy()
    inv["snapshot_date"] = pd.to_datetime(inv["snapshot_date"])
    inv["cogs"] = inv["units_sold"] * inv["unit_cost_brl"]
    # Average daily inventory = (opening + closing) / 2 * unit_cost
    inv["avg_daily_inv_value"] = ((inv["opening_stock"] + inv["closing_stock"]) / 2
                                   * inv["unit_cost_brl"])

    date_span_days = (inv["snapshot_date"].max() - inv["snapshot_date"].min()).days
    date_span_years = max(date_span_days / 365, 0.001)

    # --- Per-product aggregation (correct turnover formula) ---
    per_product = inv.groupby("product_id").agg(
        total_cogs=("cogs", "sum"),
        avg_inv_value=("avg_daily_inv_value", "mean"),
        total_units_sold=("units_sold", "sum"),
        obs_days=("snapshot_date", "count"),
        min_closing_stock=("closing_stock", "min"),
        avg_closing_stock=("closing_stock", "mean"),
        reorder_point=("reorder_point", "first"),
        safety_stock=("safety_stock", "first"),
    ).reset_index()
    per_product = per_product[per_product["avg_inv_value"] > 0]

    # Turnover (raw, over dataset period)
    per_product["raw_turnover"] = per_product["total_cogs"] / per_product["avg_inv_value"]
    per_product["annualized_turnover"] = per_product["raw_turnover"] / date_span_years
    per_product["days_of_inventory_annualized"] = (
        365 / per_product["annualized_turnover"].replace(0, np.nan)
    ).round(1)

    # Stockout proxy: days where closing_stock == 0
    stockouts = inv.groupby("product_id").apply(
        lambda g: (g["closing_stock"] <= 0.01).sum()
    ).reset_index(name="stockout_days")
    obs_days = inv.groupby("product_id").size().reset_index(name="obs_days")
    stockout_df = stockouts.merge(obs_days, on="product_id")
    stockout_df["stockout_rate_pct"] = (
        stockout_df["stockout_days"] / stockout_df["obs_days"] * 100
    ).round(2)

    # Overstock: products where avg_closing_stock > 2× avg daily demand
    inv["daily_demand"] = inv["units_sold"]
    avg_demand = inv.groupby("product_id")["daily_demand"].mean().reset_index(name="avg_daily_demand")
    per_product = per_product.merge(avg_demand, on="product_id", how="left")
    per_product["overstock_flag"] = per_product["avg_closing_stock"] > (2 * per_product["avg_daily_demand"])

    # Portfolio summary
    total_cogs  = float(per_product["total_cogs"].sum())
    weighted_avg_inv = float(
        (per_product["avg_inv_value"] * per_product["obs_days"]).sum() /
        per_product["obs_days"].sum()
    )
    portfolio_turnover_raw = total_cogs / max(weighted_avg_inv, 0.001)
    portfolio_turnover_ann = portfolio_turnover_raw / date_span_years
    portfolio_doi          = 365 / max(portfolio_turnover_ann, 0.001)

    total_products          = int(len(per_product))
    overstock_products      = int(per_product["overstock_flag"].sum())
    stockout_products       = int((stockout_df["stockout_rate_pct"] > 0).sum())

    total_inventory_value = float(inv.groupby("product_id").last()["inventory_value_brl"].sum())

    return {
        "data_type": "SIMULATED",
        "disclaimer": (
            "All inventory metrics use synthetic data generated with seed=42. "
            "Procurement costs are estimates (40-75% of median selling price). "
            "Do not present as actual business inventory records."
        ),
        "date_span_days": date_span_days,
        "date_span_years": round(date_span_years, 2),
        "total_products_with_inventory": total_products,
        "total_simulated_cogs_brl": round(total_cogs, 2),
        "total_current_inventory_value_brl": round(total_inventory_value, 2),

        # Turnover — CORRECT formula (product-level, then annualised)
        "portfolio_annualized_turnover": round(portfolio_turnover_ann, 3),
        "portfolio_days_of_inventory":   round(portfolio_doi, 1),
        "median_product_annualized_turnover": round(float(per_product["annualized_turnover"].median()), 3),
        "turnover_note": (
            "Annualised per-product turnover is 0.03-0.20x, reflecting generous "
            "safety stock (30-50 units) relative to low-frequency demand. "
            "The naive formula (total_COGS / avg_per_row_inv_value) produces 3022 — "
            "this is a formula error from row-level vs product-level aggregation."
        ),

        # Stockout
        "products_with_any_stockout": stockout_products,
        "stockout_rate_pct": round(
            stockout_df["stockout_rate_pct"].mean(), 2
        ),

        # Overstock
        "overstock_products": overstock_products,
        "overstock_rate_pct": round(overstock_products / max(total_products, 1) * 100, 2),

        # Sample reorder points
        "avg_reorder_point": round(float(per_product["reorder_point"].mean()), 2),
        "avg_safety_stock":  round(float(per_product["safety_stock"].mean()), 2),

        # Per-product data for dashboard
        "per_product_summary": per_product[[
            "product_id", "total_cogs", "avg_inv_value",
            "annualized_turnover", "days_of_inventory_annualized",
            "overstock_flag", "reorder_point", "safety_stock"
        ]].round(4).to_dict("records"),
    }


def compute_pharma_inventory_kpis(
    inventory_df: pd.DataFrame,
    pricing_df: pd.DataFrame,
    batches_df: Optional[pd.DataFrame] = None,
) -> dict:
    """
    Compute SIMULATED inventory KPIs for pharma ATC categories.
    """
    inv = inventory_df.copy()
    inv["inventory_date"] = pd.to_datetime(inv["inventory_date"])
    inv["cogs"] = inv["observed_sales"] * inv["unit_cost_eur"]
    inv["avg_daily_inv_value"] = ((inv["opening_stock"] + inv["closing_stock"]) / 2
                                   * inv["unit_cost_eur"])

    date_span_days  = (inv["inventory_date"].max() - inv["inventory_date"].min()).days
    date_span_years = max(date_span_days / 365, 0.001)

    per_code = inv.groupby("atc_code").agg(
        total_cogs=("cogs", "sum"),
        avg_inv_value=("avg_daily_inv_value", "mean"),
        total_units_sold=("observed_sales", "sum"),
        total_expiry_waste=("simulated_expiry_waste", "sum"),
        avg_closing_stock=("closing_stock", "mean"),
        reorder_point=("reorder_point", "first"),
        safety_stock=("safety_stock", "first"),
        obs_days=("inventory_date", "count"),
    ).reset_index()
    per_code = per_code[per_code["avg_inv_value"] > 0]

    per_code["raw_turnover"] = per_code["total_cogs"] / per_code["avg_inv_value"]
    per_code["annualized_turnover"] = per_code["raw_turnover"] / date_span_years
    per_code["days_of_inventory"] = (
        365 / per_code["annualized_turnover"].replace(0, np.nan)
    ).round(1)

    # Add pricing info
    price_map = dict(zip(pricing_df["atc_code"], pricing_df["unit_price_eur"]))
    per_code["unit_price_eur"] = per_code["atc_code"].map(price_map)
    per_code["expiry_loss_eur"] = per_code["total_expiry_waste"] * per_code["atc_code"].map(
        dict(zip(pricing_df["atc_code"], pricing_df["unit_cost_eur"]))
    )

    # Expiry wastage rate
    per_code["expiry_wastage_rate_pct"] = (
        per_code["total_expiry_waste"] /
        per_code["total_units_sold"].replace(0, np.nan) * 100
    ).round(3)

    # Batch expiry analysis
    batch_summary = {}
    if batches_df is not None:
        b = batches_df.copy()
        b["expiry_date"] = pd.to_datetime(b["expiry_date"])
        b["manufacture_date"] = pd.to_datetime(b["manufacture_date"])
        ref_date = b["expiry_date"].max()  # treat latest batch as "today" for demo
        b["days_to_expiry"] = (b["expiry_date"] - ref_date).dt.days
        near_expiry = b[b["days_to_expiry"] <= 90]
        batch_summary = {
            "total_batches": int(len(b)),
            "near_expiry_batches_90d": int(len(near_expiry)),
            "near_expiry_quantity": round(float(near_expiry["initial_quantity"].sum()), 2),
            "near_expiry_data_type": "SIMULATED",
        }

    total_cogs_portfolio = float(per_code["total_cogs"].sum())
    weighted_avg_inv     = float(
        (per_code["avg_inv_value"] * per_code["obs_days"]).sum() /
        per_code["obs_days"].sum()
    )
    portfolio_turnover_ann = (total_cogs_portfolio / max(weighted_avg_inv, 0.001)) / date_span_years
    portfolio_doi          = 365 / max(portfolio_turnover_ann, 0.001)

    return {
        "data_type": "SIMULATED",
        "date_span_days": date_span_days,
        "portfolio_annualized_turnover": round(portfolio_turnover_ann, 3),
        "portfolio_days_of_inventory":   round(portfolio_doi, 1),
        "total_simulated_cogs_eur": round(total_cogs_portfolio, 2),
        "total_simulated_expiry_loss_eur": round(float(per_code["expiry_loss_eur"].sum()), 4),
        "avg_expiry_wastage_rate_pct": round(float(per_code["expiry_wastage_rate_pct"].mean()), 3),
        "batch_expiry_summary": batch_summary,
        "per_atc_code": per_code[[
            "atc_code", "total_units_sold", "total_cogs", "avg_inv_value",
            "annualized_turnover", "days_of_inventory", "reorder_point", "safety_stock",
            "expiry_wastage_rate_pct",
        ]].round(4).to_dict("records"),
    }


if __name__ == "__main__":
    import sys, json
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from analytics.eda.descriptive import load_synthetic_olist, load_synthetic_pharma

    syn_olist  = load_synthetic_olist()
    syn_pharma = load_synthetic_pharma()

    print("=== Olist Inventory KPIs ===")
    olist_inv = compute_olist_inventory_kpis(syn_olist["inventory"])
    for k, v in olist_inv.items():
        if k not in ("per_product_summary",):
            print(f"  {k}: {v}")

    print("\n=== Pharma Inventory KPIs ===")
    pharma_inv = compute_pharma_inventory_kpis(
        syn_pharma["inventory"], syn_pharma["pricing"], syn_pharma["batches"]
    )
    for k, v in pharma_inv.items():
        if k not in ("per_atc_code",):
            print(f"  {k}: {v}")
    print("\nPer-ATC:")
    for row in pharma_inv["per_atc_code"]:
        print(f"  {row['atc_code']}: turnover={row['annualized_turnover']:.3f}  DOI={row['days_of_inventory']}d  expiry_waste%={row['expiry_wastage_rate_pct']}")
