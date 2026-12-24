"""
BizIntel AI — RFM Customer Segmentation Module
Recency, Frequency, Monetary analysis on Olist customers.
Uses customer_unique_id for true repeat-purchase tracking.
"""

from __future__ import annotations
from datetime import date
import pandas as pd
import numpy as np


SEGMENT_RULES = {
    "Champions":          lambda r, f, m: (r >= 4) & (f >= 4) & (m >= 4),
    "Loyal":              lambda r, f, m: (r >= 3) & (f >= 3),
    "Potential Loyalist": lambda r, f, m: (r >= 4) & (f <= 2),
    "New Customer":       lambda r, f, m: (r == 5) & (f == 1),
    "At Risk":            lambda r, f, m: (r <= 2) & (f >= 3),
    "Cannot Lose":        lambda r, f, m: (r <= 2) & (f >= 4) & (m >= 4),
    "Lost":               lambda r, f, m: (r == 1) & (f <= 2),
}


def compute_rfm(orders: pd.DataFrame,
                payments: pd.DataFrame,
                customers: pd.DataFrame,
                reference_date: date | None = None) -> pd.DataFrame:
    """
    Compute RFM scores for Olist customers.

    Parameters
    ----------
    orders : olist_orders_dataset
    payments : olist_order_payments_dataset
    customers : olist_customers_dataset
    reference_date : anchor date for recency; defaults to max order date + 1 day

    Returns
    -------
    DataFrame with columns:
        customer_unique_id, recency_days, frequency, monetary_brl,
        R, F, M, RFM_score, segment
    """
    # Delivered orders only
    delivered = orders[orders["order_status"] == "delivered"].copy()
    delivered["purchase_date"] = pd.to_datetime(
        delivered["order_purchase_timestamp"], errors="coerce"
    )
    delivered = delivered.dropna(subset=["purchase_date"])

    # Map customer_unique_id
    cust_map = customers.set_index("customer_id")["customer_unique_id"]
    delivered["customer_unique_id"] = delivered["customer_id"].map(cust_map)
    delivered = delivered.dropna(subset=["customer_unique_id"])

    # Payment per order (sum all payment rows per order)
    payment_per_order = (
        payments.groupby("order_id")["payment_value"]
        .sum()
        .reset_index(name="order_value_brl")
    )
    delivered = delivered.merge(payment_per_order, on="order_id", how="left")

    if reference_date is None:
        reference_date = delivered["purchase_date"].max().date()

    ref = pd.Timestamp(reference_date)

    # Aggregate per customer_unique_id
    rfm = delivered.groupby("customer_unique_id").agg(
        last_order_date=("purchase_date", "max"),
        frequency=("order_id", "nunique"),
        monetary_brl=("order_value_brl", "sum"),
    ).reset_index()

    rfm["recency_days"] = (ref - rfm["last_order_date"]).dt.days

    # Quintile scoring (1=worst, 5=best)
    # Recency: lower days = higher score
    rfm["R"] = pd.qcut(rfm["recency_days"].rank(method="first", ascending=True),
                        5, labels=[5, 4, 3, 2, 1]).astype(int)
    rfm["F"] = pd.qcut(rfm["frequency"].rank(method="first"),
                        5, labels=[1, 2, 3, 4, 5]).astype(int)
    rfm["M"] = pd.qcut(rfm["monetary_brl"].rank(method="first"),
                        5, labels=[1, 2, 3, 4, 5]).astype(int)

    rfm["RFM_score"] = rfm["R"].astype(str) + rfm["F"].astype(str) + rfm["M"].astype(str)

    # Assign segment using rules (first match wins)
    rfm["segment"] = "Other"
    for seg_name, rule_fn in SEGMENT_RULES.items():
        mask = rule_fn(rfm["R"], rfm["F"], rfm["M"]) & (rfm["segment"] == "Other")
        rfm.loc[mask, "segment"] = seg_name

    return rfm[[
        "customer_unique_id", "recency_days", "frequency",
        "monetary_brl", "R", "F", "M", "RFM_score", "segment",
        "last_order_date",
    ]].sort_values("monetary_brl", ascending=False).reset_index(drop=True)


def rfm_segment_summary(rfm: pd.DataFrame) -> pd.DataFrame:
    """Aggregate RFM segments: count, avg recency, avg frequency, avg monetary."""
    summary = rfm.groupby("segment").agg(
        customer_count=("customer_unique_id", "count"),
        pct_of_total=("customer_unique_id", lambda x: round(len(x) / len(rfm) * 100, 2)),
        avg_recency_days=("recency_days", lambda x: round(x.mean(), 1)),
        avg_frequency=("frequency", lambda x: round(x.mean(), 2)),
        avg_monetary_brl=("monetary_brl", lambda x: round(x.mean(), 2)),
        total_monetary_brl=("monetary_brl", lambda x: round(x.sum(), 2)),
    ).reset_index()
    return summary.sort_values("total_monetary_brl", ascending=False).reset_index(drop=True)


if __name__ == "__main__":
    from descriptive import load_olist
    olist = load_olist()
    print("Computing RFM scores...")
    rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
    print(f"Total customers scored: {len(rfm):,}")
    print("\nTop 5 by monetary value:")
    print(rfm.head(5)[["customer_unique_id","recency_days","frequency","monetary_brl","segment"]].to_string())
    print("\nSegment summary:")
    print(rfm_segment_summary(rfm).to_string())
