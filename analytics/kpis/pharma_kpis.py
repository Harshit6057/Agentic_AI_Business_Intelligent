"""
BizIntel AI — Pharmaceutical KPIs Module
Real data: sales volumes by ATC code, MoM/YoY growth.
Simulated: revenue, gross profit, inventory KPIs.
"""

from __future__ import annotations
from typing import Optional
import pandas as pd
import numpy as np

ATC_CODES = ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]
ATC_NAMES = {
    "M01AB": "Anti-inflammatory Acetic Acid (Diclofenac)",
    "M01AE": "Anti-inflammatory Propionic Acid (Ibuprofen)",
    "N02BA": "Salicylic Acid Derivatives (Aspirin)",
    "N02BE": "Anilides (Paracetamol)",
    "N05B":  "Anxiolytics (Diazepam)",
    "N05C":  "Hypnotics and Sedatives",
    "R03":   "Drugs for Obstructive Airway Diseases",
    "R06":   "Antihistamines (Cetirizine)",
}


def compute_pharma_kpis(
    daily_df: pd.DataFrame,
    monthly_df: pd.DataFrame,
    pricing_df: Optional[pd.DataFrame] = None,
    inventory_df: Optional[pd.DataFrame] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> dict:
    """
    Compute all available Pharma KPIs.

    Returns dict with REAL volume metrics and SIMULATED revenue metrics clearly labelled.
    """
    # --- Setup daily ---
    daily = daily_df.copy()
    date_col = daily.columns[0]
    daily[date_col] = pd.to_datetime(daily[date_col])
    daily = daily.rename(columns={date_col: "sale_date"})
    if date_from:
        daily = daily[daily["sale_date"] >= pd.Timestamp(date_from)]
    if date_to:
        daily = daily[daily["sale_date"] <= pd.Timestamp(date_to)]

    # --- Setup monthly ---
    monthly = monthly_df.copy()
    m_date_col = monthly.columns[0]
    monthly[m_date_col] = pd.to_datetime(monthly[m_date_col])
    monthly = monthly.rename(columns={m_date_col: "sale_month"})

    # --- REAL KPIs: volumes ---
    total_volume_by_atc = {}
    for code in ATC_CODES:
        if code in daily.columns:
            total_volume_by_atc[code] = {
                "atc_name": ATC_NAMES.get(code, code),
                "total_units_sold": round(float(daily[code].sum()), 4),
                "avg_daily_units": round(float(daily[code].mean()), 4),
                "max_daily_units": round(float(daily[code].max()), 4),
                "data_type": "REAL",
            }

    # Rank by total volume
    ranked = sorted(total_volume_by_atc.items(),
                    key=lambda x: x[1]["total_units_sold"], reverse=True)
    best_category  = ranked[0][0] if ranked else None
    worst_category = ranked[-1][0] if ranked else None

    # Total across all categories
    total_all_units = round(sum(v["total_units_sold"] for v in total_volume_by_atc.values()), 4)

    # Monthly MoM growth (from monthly table)
    monthly_long = monthly.melt(
        id_vars=["sale_month"], value_vars=ATC_CODES, var_name="atc_code", value_name="quantity"
    ).sort_values(["atc_code", "sale_month"])
    monthly_long["mom_pct"] = monthly_long.groupby("atc_code")["quantity"].pct_change().mul(100).round(2)
    latest_month = monthly_long["sale_month"].max()
    latest = monthly_long[monthly_long["sale_month"] == latest_month]
    mom_growth = dict(zip(latest["atc_code"], latest["mom_pct"]))

    # YoY growth
    monthly_long["year"] = monthly_long["sale_month"].dt.year
    monthly_long["month"]= monthly_long["sale_month"].dt.month
    yoy = monthly_long.merge(
        monthly_long[["atc_code","year","month","quantity"]].rename(
            columns={"year": "prev_year","quantity":"prev_qty"}
        ),
        left_on=["atc_code","year","month"], right_on=["atc_code","prev_year","month"],
        how="left"
    )
    # Shift year by 1
    yoy_shift = monthly_long.copy()
    yoy_shift["year_target"] = yoy_shift["year"] + 1
    yoy_merged = monthly_long.merge(
        yoy_shift[["atc_code","year_target","month","quantity"]].rename(
            columns={"year_target":"year","quantity":"prev_year_qty"}
        ), on=["atc_code","year","month"], how="left"
    )
    yoy_merged["yoy_pct"] = (
        (yoy_merged["quantity"] - yoy_merged["prev_year_qty"]) /
        yoy_merged["prev_year_qty"].replace(0, np.nan) * 100
    ).round(2)
    latest_yoy = yoy_merged[yoy_merged["sale_month"] == latest_month]
    yoy_growth = dict(zip(latest_yoy["atc_code"], latest_yoy["yoy_pct"]))

    # --- SIMULATED KPIs: revenue and gross profit ---
    simulated_kpis = {}
    if pricing_df is not None:
        price_map = dict(zip(pricing_df["atc_code"], pricing_df["unit_price_eur"]))
        cost_map  = dict(zip(pricing_df["atc_code"], pricing_df["unit_cost_eur"]))
        total_rev_eur  = 0.0
        total_cogs_eur = 0.0
        per_atc_sim = {}
        for code in ATC_CODES:
            if code in total_volume_by_atc:
                vol   = total_volume_by_atc[code]["total_units_sold"]
                price = price_map.get(code, 0)
                cost  = cost_map.get(code, 0)
                rev   = round(vol * price, 2)
                cogs  = round(vol * cost, 2)
                gp    = round(rev - cogs, 2)
                gm    = round(gp / max(rev, 0.001) * 100, 2)
                per_atc_sim[code] = {
                    "simulated_revenue_eur": rev,
                    "simulated_cogs_eur": cogs,
                    "simulated_gross_profit_eur": gp,
                    "simulated_gross_margin_pct": gm,
                }
                total_rev_eur  += rev
                total_cogs_eur += cogs
        total_gp_eur = round(total_rev_eur - total_cogs_eur, 2)
        total_gm_pct = round(total_gp_eur / max(total_rev_eur, 0.001) * 100, 2)
        simulated_kpis = {
            "data_type": "SIMULATED",
            "total_simulated_revenue_eur": round(total_rev_eur, 2),
            "total_simulated_cogs_eur": round(total_cogs_eur, 2),
            "total_simulated_gross_profit_eur": total_gp_eur,
            "total_simulated_gross_margin_pct": total_gm_pct,
            "per_atc_code": per_atc_sim,
        }
    else:
        simulated_kpis = {
            "status": "unavailable",
            "reason": "pricing_df not provided",
        }

    # Seasonality: best and worst month of year
    daily["month"] = daily["sale_date"].dt.month
    monthly_avg = daily.groupby("month")[ATC_CODES].mean().mean(axis=1)
    best_month  = int(monthly_avg.idxmax())
    worst_month = int(monthly_avg.idxmin())
    weekday_avg = daily.copy()
    if "Weekday Name" in daily.columns:
        weekday_avg = daily.groupby("Weekday Name")[ATC_CODES].mean().mean(axis=1)
        best_weekday  = str(weekday_avg.idxmax())
        worst_weekday = str(weekday_avg.idxmin())
    else:
        daily["weekday"] = daily["sale_date"].dt.day_name()
        weekday_avg2 = daily.groupby("weekday")[ATC_CODES].mean().mean(axis=1)
        best_weekday  = str(weekday_avg2.idxmax())
        worst_weekday = str(weekday_avg2.idxmin())

    return {
        "data_type_volume": "REAL",
        "filters": {"date_from": date_from, "date_to": date_to},
        "total_all_units_sold": total_all_units,
        "best_volume_category": best_category,
        "worst_volume_category": worst_category,
        "best_demand_month": best_month,
        "worst_demand_month": worst_month,
        "best_demand_weekday": best_weekday,
        "worst_demand_weekday": worst_weekday,
        "volume_by_atc_code": total_volume_by_atc,
        "mom_growth_latest": mom_growth,
        "yoy_growth_latest": yoy_growth,
        "simulated_financials": simulated_kpis,
    }


if __name__ == "__main__":
    import sys, json
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from analytics.eda.descriptive import load_pharma, load_synthetic_pharma

    pharma = load_pharma()
    syn    = load_synthetic_pharma()
    print("Computing Pharma KPIs...")
    kpis = compute_pharma_kpis(
        pharma["daily"], pharma["monthly"], pricing_df=syn["pricing"]
    )
    print(f"Total units sold: {kpis['total_all_units_sold']:,.2f}")
    print(f"Best category: {kpis['best_volume_category']}")
    print(f"Best demand month: {kpis['best_demand_month']}")
    print(f"Best weekday: {kpis['best_demand_weekday']}")
    print(f"\nSimulated totals:")
    sf = kpis["simulated_financials"]
    for k,v in sf.items():
        if k != "per_atc_code":
            print(f"  {k}: {v}")
    print("\nVolume by ATC:")
    for code, info in sorted(kpis["volume_by_atc_code"].items(),
                              key=lambda x: -x[1]["total_units_sold"]):
        print(f"  {code}: {info['total_units_sold']:>10,.2f} units  avg/day={info['avg_daily_units']:.2f}")
