"""
BizIntel AI — Descriptive Statistics Module
Pandas-based EDA for both ecommerce and pharma workspaces.
No database required — works directly on loaded DataFrames.
"""

from __future__ import annotations
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent


def load_olist() -> dict[str, pd.DataFrame]:
    """Load all raw Olist CSVs into a dict."""
    raw = ROOT / "data" / "raw" / "olist"
    return {
        "customers":  pd.read_csv(raw / "olist_customers_dataset.csv",          low_memory=False),
        "orders":     pd.read_csv(raw / "olist_orders_dataset.csv",             low_memory=False,
                                   parse_dates=["order_purchase_timestamp",
                                                "order_approved_at",
                                                "order_delivered_carrier_date",
                                                "order_delivered_customer_date",
                                                "order_estimated_delivery_date"]),
        "items":      pd.read_csv(raw / "olist_order_items_dataset.csv",        low_memory=False),
        "payments":   pd.read_csv(raw / "olist_order_payments_dataset.csv",     low_memory=False),
        "reviews":    pd.read_csv(raw / "olist_order_reviews_dataset.csv",      low_memory=False),
        "products":   pd.read_csv(raw / "olist_products_dataset.csv",           low_memory=False),
        "sellers":    pd.read_csv(raw / "olist_sellers_dataset.csv",            low_memory=False),
        "cat_trans":  pd.read_csv(raw / "product_category_name_translation.csv", low_memory=False),
    }


def load_pharma() -> dict[str, pd.DataFrame]:
    """Load all raw Pharma CSVs."""
    raw = ROOT / "data" / "raw" / "pharma"
    return {
        "daily":   pd.read_csv(raw / "salesdaily.csv",   low_memory=False),
        "hourly":  pd.read_csv(raw / "saleshourly.csv",  low_memory=False),
        "monthly": pd.read_csv(raw / "salesmonthly.csv", low_memory=False),
        "weekly":  pd.read_csv(raw / "salesweekly.csv",  low_memory=False),
    }


def load_synthetic_olist() -> dict[str, pd.DataFrame]:
    syn = ROOT / "data" / "synthetic" / "olist"
    return {
        "costs":     pd.read_csv(syn / "product_costs.csv",       low_memory=False),
        "discounts": pd.read_csv(syn / "order_item_discounts.csv", low_memory=False),
        "inventory": pd.read_csv(syn / "inventory.csv",           low_memory=False),
        "suppliers": pd.read_csv(syn / "suppliers.csv",           low_memory=False),
        "po":        pd.read_csv(syn / "purchase_orders.csv",     low_memory=False),
    }


def load_synthetic_pharma() -> dict[str, pd.DataFrame]:
    syn = ROOT / "data" / "synthetic" / "pharma"
    return {
        "pricing":   pd.read_csv(syn / "pharma_product_pricing.csv", low_memory=False),
        "inventory": pd.read_csv(syn / "inventory.csv",             low_memory=False),
        "batches":   pd.read_csv(syn / "product_batches.csv",       low_memory=False),
        "suppliers": pd.read_csv(syn / "suppliers.csv",             low_memory=False),
        "po":        pd.read_csv(syn / "purchase_orders.csv",       low_memory=False),
    }


# ─── Descriptive Statistics ──────────────────────────────────────────────────

def describe_series(series: pd.Series, name: str = None) -> dict:
    """Return full descriptive stats for a numeric series."""
    s = pd.to_numeric(series, errors="coerce").dropna()
    if len(s) == 0:
        return {"column": name or series.name, "error": "no numeric values"}
    return {
        "column":  name or series.name,
        "count":   int(len(s)),
        "mean":    round(float(s.mean()),    4),
        "median":  round(float(s.median()),  4),
        "std":     round(float(s.std()),     4),
        "min":     round(float(s.min()),     4),
        "p25":     round(float(s.quantile(0.25)), 4),
        "p75":     round(float(s.quantile(0.75)), 4),
        "p90":     round(float(s.quantile(0.90)), 4),
        "p95":     round(float(s.quantile(0.95)), 4),
        "max":     round(float(s.max()),     4),
        "null_count": int(series.isna().sum()),
        "outliers_iqr": int(_iqr_outliers(s)),
    }


def _iqr_outliers(s: pd.Series) -> int:
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    if iqr == 0:
        return 0
    return int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())


def describe_dataframe(df: pd.DataFrame) -> list[dict]:
    """Describe all numeric columns in a DataFrame."""
    results = []
    for col in df.select_dtypes(include=[np.number]).columns:
        results.append(describe_series(df[col], col))
    return results


def correlation_matrix(df: pd.DataFrame, method: str = "pearson") -> pd.DataFrame:
    """Return correlation matrix for numeric columns."""
    numeric = df.select_dtypes(include=[np.number])
    return numeric.corr(method=method).round(4)


if __name__ == "__main__":
    import json
    print("Loading Olist data...")
    olist = load_olist()
    items = olist["items"]
    print("Order items descriptive stats:")
    stats = describe_dataframe(items)
    for s in stats:
        print(f"  {s['column']:30s} mean={s['mean']:>12.2f}  median={s['median']:>12.2f}  std={s['std']:>10.2f}")
