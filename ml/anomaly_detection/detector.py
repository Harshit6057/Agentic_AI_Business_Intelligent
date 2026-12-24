"""
BizIntel AI — Anomaly Detection Module
Detects unusual patterns in sales, costs, inventory, and supplier data.

Methods:
  1. Z-Score on rolling mean (threshold ±2.5σ) — fast, interpretable
  2. Isolation Forest (contamination=0.05) — catches non-Gaussian anomalies
  3. Combined: flagged by either method

All detected anomalies are labelled "investigation candidate" — not confirmed errors.
No causal claims are made.

Usage:
    python ml/anomaly_detection/detector.py
"""

from __future__ import annotations
import json
import sys
from pathlib import Path
from datetime import datetime

import numpy as np
import pandas as pd
import joblib

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

ARTIFACTS = ROOT / "ml" / "artifacts"
ARTIFACTS.mkdir(parents=True, exist_ok=True)

from sklearn.ensemble import IsolationForest
from sklearn.preprocessing import StandardScaler


# ─── Z-Score detector ─────────────────────────────────────────────────────────

def zscore_anomalies(series: pd.Series,
                      window: int = 14,
                      threshold: float = 2.5) -> pd.Series:
    """
    Returns boolean mask: True where value deviates > threshold σ
    from the rolling mean (computed on past window, not including current point).
    """
    rolling_mean = series.shift(1).rolling(window, min_periods=max(1, window // 2)).mean()
    rolling_std  = series.shift(1).rolling(window, min_periods=max(1, window // 2)).std().fillna(1e-9)
    z_scores     = (series - rolling_mean).abs() / rolling_std
    return z_scores, z_scores > threshold


def isolation_forest_anomalies(X: np.ndarray,
                                 contamination: float = 0.05,
                                 random_state: int = 42) -> tuple[np.ndarray, np.ndarray]:
    """
    Returns (scores, is_anomaly).
    scores: raw anomaly scores (lower = more anomalous).
    is_anomaly: boolean mask.
    """
    # Replace NaN/inf with column medians before fitting
    X = np.where(np.isfinite(X), X, 0.0)
    model = IsolationForest(contamination=contamination,
                             random_state=random_state, n_jobs=-1)
    preds   = model.fit_predict(X)       # -1 = anomaly, 1 = normal
    scores  = model.score_samples(X)     # lower = more anomalous
    is_anom = preds == -1
    return scores, is_anom, model


# ─── Pharma daily sales anomalies ─────────────────────────────────────────────

def detect_pharma_sales_anomalies() -> dict:
    """Detect unusual daily demand patterns per ATC code."""
    daily_path = ROOT / "data" / "raw" / "pharma" / "salesdaily.csv"
    df = pd.read_csv(daily_path, low_memory=False)
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.rename(columns={date_col: "date"}).sort_values("date").reset_index(drop=True)

    ATC_CODES = ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]
    results   = {}

    for code in ATC_CODES:
        if code not in df.columns:
            continue
        series = df[code].astype(float)
        z_scores, z_anomaly = zscore_anomalies(series)

        # Multivariate IF on [value, z_score, day_of_week]
        dow = pd.to_datetime(df["date"]).dt.dayofweek.values
        X = np.column_stack([
            series.values,
            z_scores.fillna(0).values,
            dow,
        ])
        if_scores, if_anomaly, _ = isolation_forest_anomalies(X, contamination=0.05)

        combined = z_anomaly | if_anomaly
        anomaly_rows = df[combined].copy()
        anomaly_rows["z_score"]    = z_scores[combined].round(3).values
        anomaly_rows["if_score"]   = if_scores[combined].round(4)
        anomaly_rows["z_flagged"]  = z_anomaly[combined].values
        anomaly_rows["if_flagged"] = if_anomaly[combined]
        anomaly_rows["value"]      = series[combined].values

        n_anomalies = int(combined.sum())
        results[code] = {
            "total_days":   len(df),
            "n_anomalies":  n_anomalies,
            "anomaly_rate": round(n_anomalies / len(df) * 100, 2),
            "anomalies": anomaly_rows[
                ["date","value","z_score","if_score","z_flagged","if_flagged"]
            ].to_dict("records"),
        }
        # Convert dates to strings
        for row in results[code]["anomalies"]:
            row["date"] = str(row["date"])[:10]

    # Overall: total sales anomalies
    df["total"] = df[ATC_CODES].sum(axis=1)
    z_tot, z_tot_flag = zscore_anomalies(df["total"])
    X_tot = np.column_stack([df["total"].values, z_tot.fillna(0).values,
                               df["date"].dt.dayofweek.values])
    if_scores_tot, if_tot_flag, _ = isolation_forest_anomalies(X_tot)
    combined_tot = z_tot_flag | if_tot_flag
    results["total_sales"] = {
        "total_days":  len(df),
        "n_anomalies": int(combined_tot.sum()),
        "anomaly_rate": round(combined_tot.sum() / len(df) * 100, 2),
    }

    return results


# ─── Olist daily GMV anomalies ────────────────────────────────────────────────

def detect_ecommerce_sales_anomalies() -> dict:
    """Detect unusual daily GMV and order count patterns."""
    from ml.forecasting.features import load_olist_daily_sales
    daily = load_olist_daily_sales()

    results = {}
    for col in ["gmv_brl", "order_count"]:
        series = daily[col].astype(float)
        z_scores, z_flag = zscore_anomalies(series)

        dow = pd.to_datetime(daily["date"]).dt.dayofweek.values
        X = np.column_stack([series.values, z_scores.fillna(0).values, dow])
        if_scores, if_flag, _ = isolation_forest_anomalies(X, contamination=0.05)

        combined = z_flag | if_flag
        anom_df = daily[combined][["date", col]].copy()
        anom_df["z_score"]    = z_scores[combined].round(3).values
        anom_df["if_score"]   = if_scores[combined].round(4)
        anom_df["z_flagged"]  = z_flag[combined].values
        anom_df["if_flagged"] = if_flag[combined]

        results[col] = {
            "total_days":  len(daily),
            "n_anomalies": int(combined.sum()),
            "anomaly_rate": round(combined.sum() / len(daily) * 100, 2),
            "anomalies": anom_df.to_dict("records"),
        }
        for row in results[col]["anomalies"]:
            row["date"] = str(row["date"])[:10]

    return results


# ─── Synthetic inventory anomalies ────────────────────────────────────────────

def detect_inventory_anomalies(domain: str = "olist") -> dict:
    """
    Detect simulated inventory discrepancies.
    Balance check: flag rows where |closing - (opening+receipts-sold-waste)| > 0.1
    Also flag products where avg closing stock is unusually high (overstock).
    Data is SIMULATED.
    """
    if domain == "olist":
        inv_path = ROOT / "data" / "synthetic" / "olist" / "inventory.csv"
        open_col, rcpt_col, sold_col, waste_col = \
            "opening_stock","receipts","units_sold","simulated_waste"
    else:
        inv_path = ROOT / "data" / "synthetic" / "pharma" / "inventory.csv"
        open_col, rcpt_col, sold_col, waste_col = \
            "opening_stock","receipts","observed_sales","simulated_expiry_waste"

    if not inv_path.exists():
        return {"error": f"Inventory file not found: {inv_path}"}

    inv = pd.read_csv(inv_path, low_memory=False)
    inv["balance_error"] = (
        inv[open_col] + inv[rcpt_col] - inv[sold_col] - inv[waste_col] - inv["closing_stock"]
    ).abs()
    balance_violations = inv[inv["balance_error"] > 0.1]

    # Overstock: products with avg_closing > 3× avg_daily_sold
    if "product_id" in inv.columns:
        group_col = "product_id"
    else:
        group_col = "atc_code"
    agg = inv.groupby(group_col).agg(
        avg_close=("closing_stock","mean"),
        avg_sold=(sold_col,"mean"),
    ).reset_index()
    agg["overstock_ratio"] = agg["avg_close"] / (agg["avg_sold"].replace(0, np.nan))
    overstocked = agg[agg["overstock_ratio"] > 5]

    # Negative stock
    neg_stock = inv[inv["closing_stock"] < -0.01]

    return {
        "domain":               domain,
        "data_type":            "SIMULATED",
        "total_rows":           int(len(inv)),
        "balance_violations":   int(len(balance_violations)),
        "negative_stock_rows":  int(len(neg_stock)),
        "overstock_products":   int(len(overstocked)),
        "overstock_sample": overstocked.head(5).to_dict("records"),
        "note": "SIMULATED inventory data. Anomalies are investigation candidates, not confirmed errors.",
    }


# ─── Supplier performance anomalies ───────────────────────────────────────────

def detect_supplier_anomalies(domain: str = "olist") -> dict:
    """
    Identify suppliers with unusual on-time rates or lead times.
    Data is SIMULATED.
    """
    if domain == "olist":
        po_path  = ROOT / "data" / "synthetic" / "olist"  / "purchase_orders.csv"
        sup_path = ROOT / "data" / "synthetic" / "olist"  / "suppliers.csv"
    else:
        po_path  = ROOT / "data" / "synthetic" / "pharma" / "purchase_orders.csv"
        sup_path = ROOT / "data" / "synthetic" / "pharma" / "suppliers.csv"

    if not po_path.exists():
        return {"error": "Purchase orders file not found"}

    po   = pd.read_csv(po_path,  low_memory=False)
    supp = pd.read_csv(sup_path, low_memory=False)

    po["order_date"]    = pd.to_datetime(po["order_date"],       errors="coerce")
    po["actual_del"]    = pd.to_datetime(po["actual_delivery"],  errors="coerce")
    po["expected_del"]  = pd.to_datetime(po["expected_delivery"],errors="coerce")
    po["lead_actual"]   = (po["actual_del"] - po["order_date"]).dt.days
    po["on_time"]       = po["actual_del"] <= po["expected_del"]

    per_sup = po.groupby("supplier_id").agg(
        total_pos=("po_id","count"),
        on_time_pct=("on_time",lambda x: round(x.mean()*100, 2)),
        avg_lead=("lead_actual","mean"),
    ).reset_index()
    per_sup = per_sup.merge(supp[["supplier_id","supplier_name","reliability_score"]],
                              on="supplier_id", how="left")

    # Flag suppliers below 80% OTD or lead time > 1.5× median
    median_lead = per_sup["avg_lead"].median()
    per_sup["low_otd_flag"]   = per_sup["on_time_pct"] < 80
    per_sup["high_lead_flag"] = per_sup["avg_lead"]    > median_lead * 1.5
    anomalous = per_sup[per_sup["low_otd_flag"] | per_sup["high_lead_flag"]]

    return {
        "domain":    domain,
        "data_type": "SIMULATED",
        "total_suppliers":    int(len(per_sup)),
        "anomalous_suppliers": int(len(anomalous)),
        "anomaly_note": "Flagged = on_time_pct < 80% OR avg_lead > 1.5× median. SIMULATED data.",
        "per_supplier": per_sup.to_dict("records"),
        "anomalous":    anomalous.to_dict("records"),
    }


# ─── Runner ───────────────────────────────────────────────────────────────────

def run_all_anomaly_detection() -> dict:
    """Run all anomaly detectors and save combined results."""
    print("Running anomaly detection...")
    results = {
        "pharma_sales":       detect_pharma_sales_anomalies(),
        "ecommerce_sales":    detect_ecommerce_sales_anomalies(),
        "olist_inventory":    detect_inventory_anomalies("olist"),
        "pharma_inventory":   detect_inventory_anomalies("pharma"),
        "olist_suppliers":    detect_supplier_anomalies("olist"),
        "pharma_suppliers":   detect_supplier_anomalies("pharma"),
        "generated_at":       str(datetime.now().date()),
        "disclaimer":         "All flagged records are investigation candidates only. No causal claims made.",
    }

    # Print summary
    print("\nANOMALY DETECTION SUMMARY")
    print("-" * 50)
    for key in ["pharma_sales", "ecommerce_sales"]:
        r = results[key]
        if isinstance(r, dict) and "error" not in r:
            total_anom = sum(v.get("n_anomalies",0) for v in r.values()
                              if isinstance(v, dict))
            print(f"  {key:<25} total anomalies={total_anom}")

    for key in ["olist_inventory", "pharma_inventory"]:
        r = results[key]
        if isinstance(r, dict) and "error" not in r:
            print(f"  {key:<25} balance_violations={r['balance_violations']}  "
                  f"overstock_products={r['overstock_products']}")

    for key in ["olist_suppliers", "pharma_suppliers"]:
        r = results[key]
        if isinstance(r, dict) and "error" not in r:
            print(f"  {key:<25} anomalous_suppliers={r['anomalous_suppliers']}"
                  f"/{r['total_suppliers']}")

    # Save
    ts   = datetime.now().strftime("%Y%m%d")
    path = ARTIFACTS / f"anomaly_detection_{ts}.json"
    with open(path, "w") as f:
        # Remove large per-day anomaly lists for the top-level summary file
        slim = {}
        for k, v in results.items():
            if isinstance(v, dict) and "anomalies" not in k:
                slim_v = {}
                for kk, vv in v.items():
                    if kk == "anomalies":
                        slim_v["n_anomalies_detail"] = len(vv) if isinstance(vv, list) else vv
                    else:
                        slim_v[kk] = vv
                slim[k] = slim_v
            else:
                slim[k] = v
        json.dump(slim, f, indent=2, default=str)
    print(f"\nResults saved → {path.name}")
    return results


def get_anomaly_summary(domain: str = "pharma") -> dict:
    """Load and return most recent anomaly detection results for a domain."""
    files = sorted(ARTIFACTS.glob("anomaly_detection_*.json"))
    if not files:
        return {"error": "No anomaly detection results. Run detector.py first."}
    with open(files[-1]) as f:
        data = json.load(f)
    # Return relevant subset
    out = {}
    for key, val in data.items():
        if domain in key or key in ("generated_at","disclaimer"):
            out[key] = val
    return out


if __name__ == "__main__":
    run_all_anomaly_detection()
