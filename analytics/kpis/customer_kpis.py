"""
BizIntel AI — Customer KPIs Module (Olist)
All metrics computed from real data unless labelled SIMULATED.
"""

from __future__ import annotations
from typing import Optional
import pandas as pd
import numpy as np


def compute_customer_kpis(
    orders: pd.DataFrame,
    payments: pd.DataFrame,
    customers: pd.DataFrame,
    reviews: pd.DataFrame,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> dict:
    """
    Compute customer KPIs for the given time range.

    Returns dict with REAL and ESTIMATED metrics clearly labelled.
    """
    # --- Setup ---
    delivered = orders[orders["order_status"] == "delivered"].copy()
    delivered["purchase_date"] = pd.to_datetime(
        delivered["order_purchase_timestamp"], errors="coerce"
    )
    delivered = delivered.dropna(subset=["purchase_date"])

    if date_from:
        delivered = delivered[delivered["purchase_date"] >= pd.Timestamp(date_from)]
    if date_to:
        delivered = delivered[delivered["purchase_date"] <= pd.Timestamp(date_to)]

    # Map customer_unique_id
    cust_map = customers.set_index("customer_id")["customer_unique_id"]
    delivered["customer_unique_id"] = delivered["customer_id"].map(cust_map)

    # --- Unique customer counts ---
    total_unique_customers = int(delivered["customer_unique_id"].nunique())
    total_customer_ids     = int(delivered["customer_id"].nunique())

    # Order count per customer_unique_id
    orders_per_customer = delivered.groupby("customer_unique_id")["order_id"].nunique()
    repeat_customers    = int((orders_per_customer > 1).sum())
    new_customers       = int((orders_per_customer == 1).sum())
    repeat_purchase_rate = round(repeat_customers / max(total_unique_customers, 1) * 100, 2)

    # --- Customer Lifetime Value (historical) ---
    payment_per_order = payments.groupby("order_id")["payment_value"].sum()
    delivered["payment_value"] = delivered["order_id"].map(payment_per_order)
    monetary_per_customer = delivered.groupby("customer_unique_id")["payment_value"].sum()
    avg_clv_brl = round(float(monetary_per_customer.mean()), 2)
    median_clv_brl = round(float(monetary_per_customer.median()), 2)
    total_clv_brl  = round(float(monetary_per_customer.sum()), 2)

    # --- Churn proxy ---
    reference_date = delivered["purchase_date"].max()
    last_order = delivered.groupby("customer_unique_id")["purchase_date"].max()
    days_since_last = (reference_date - last_order).dt.days
    churned_proxy  = int((days_since_last > 180).sum())
    churn_rate_pct = round(churned_proxy / max(total_unique_customers, 1) * 100, 2)

    # --- Review / Satisfaction KPIs ---
    delivered_ids = set(delivered["order_id"])
    # Deduplicate reviews (814 known duplicate review_ids)
    rev_dedup = reviews.drop_duplicates(subset=["review_id"])
    rev_filtered = rev_dedup[rev_dedup["order_id"].isin(delivered_ids)]

    avg_review_score = round(float(rev_filtered["review_score"].mean()), 3) if len(rev_filtered) > 0 else None
    pct_5star = round((rev_filtered["review_score"] == 5).sum() / max(len(rev_filtered), 1) * 100, 2)
    pct_1_2star = round(((rev_filtered["review_score"] <= 2).sum()) / max(len(rev_filtered), 1) * 100, 2)
    nps_proxy = round(pct_5star - pct_1_2star, 2)
    review_coverage_pct = round(len(rev_filtered) / max(len(delivered_ids), 1) * 100, 2)
    reviews_with_comment = int(rev_filtered["review_comment_message"].notna().sum())
    comment_rate_pct = round(reviews_with_comment / max(len(rev_filtered), 1) * 100, 2)

    score_dist = rev_filtered["review_score"].value_counts().sort_index().to_dict()

    # --- New vs returning (derived) ---
    new_in_period       = int((orders_per_customer == 1).sum())
    returning_in_period = int((orders_per_customer > 1).sum())

    return {
        "data_type": "REAL",
        "filters": {"date_from": date_from, "date_to": date_to},

        # Customer volume
        "total_unique_customers":  total_unique_customers,
        "total_customer_id_count": total_customer_ids,
        "note_customer_id": (
            "customer_id is order-scoped in Olist — each order has a new customer_id. "
            "Use customer_unique_id for true repeat-purchase metrics."
        ),
        "new_customers_in_period":       new_in_period,
        "returning_customers_in_period": returning_in_period,
        "repeat_purchase_rate_pct":      repeat_purchase_rate,

        # CLV (historical)
        "avg_clv_brl":    avg_clv_brl,
        "median_clv_brl": median_clv_brl,
        "total_lifetime_value_brl": total_clv_brl,
        "clv_data_type": "ESTIMATED — historical average payment per customer",

        # Churn
        "customers_inactive_180d":   churned_proxy,
        "churn_proxy_pct":           churn_rate_pct,
        "churn_note": "Proxy only — no explicit churn events in dataset. 180-day inactivity threshold.",

        # Satisfaction
        "avg_review_score":      avg_review_score,
        "pct_5_star":            pct_5star,
        "pct_1_2_star":          pct_1_2star,
        "nps_proxy":             nps_proxy,
        "nps_note": "NPS proxy = % 5-star minus % 1&2-star. Not a true NPS survey.",
        "review_coverage_pct":   review_coverage_pct,
        "comment_rate_pct":      comment_rate_pct,
        "review_score_distribution": {str(k): int(v) for k, v in score_dist.items()},
    }


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from analytics.eda.descriptive import load_olist
    import json

    olist = load_olist()
    print("Computing Customer KPIs...")
    kpis = compute_customer_kpis(
        olist["orders"], olist["payments"], olist["customers"], olist["reviews"]
    )
    for k, v in kpis.items():
        if k not in ("review_score_distribution",):
            print(f"  {k}: {v}")
