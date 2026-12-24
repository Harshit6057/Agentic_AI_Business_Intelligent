"""
BizIntel AI — Operations KPIs Module (Olist)
Delivery performance, supplier performance (simulated).
"""

from __future__ import annotations
from typing import Optional
import pandas as pd
import numpy as np


def compute_operations_kpis(
    orders: pd.DataFrame,
    items: pd.DataFrame,
    suppliers_df: Optional[pd.DataFrame] = None,
    po_df: Optional[pd.DataFrame] = None,
    date_from: Optional[str] = None,
    date_to: Optional[str] = None,
) -> dict:
    """
    Compute operations and fulfillment KPIs.
    Real data: delivery performance, cancellation rate, fulfillment time.
    Simulated: supplier lead time, PO on-time rate.
    """
    df = orders.copy()
    df["purchase_date"] = pd.to_datetime(df["order_purchase_timestamp"], errors="coerce")
    if date_from:
        df = df[df["purchase_date"] >= pd.Timestamp(date_from)]
    if date_to:
        df = df[df["purchase_date"] <= pd.Timestamp(date_to)]

    total_orders    = int(len(df))
    delivered_df    = df[df["order_status"] == "delivered"].copy()
    canceled_df     = df[df["order_status"] == "canceled"]
    total_delivered = int(len(delivered_df))
    total_canceled  = int(len(canceled_df))

    cancellation_rate_pct = round(total_canceled / max(total_orders, 1) * 100, 2)
    delivery_rate_pct     = round(total_delivered / max(total_orders, 1) * 100, 2)

    # --- On-time delivery ---
    delivered_df["estimated_dt"] = pd.to_datetime(
        delivered_df["order_estimated_delivery_date"], errors="coerce"
    )
    delivered_df["actual_dt"] = pd.to_datetime(
        delivered_df["order_delivered_customer_date"], errors="coerce"
    )
    delivered_valid = delivered_df.dropna(subset=["estimated_dt", "actual_dt"]).copy()
    on_time = (delivered_valid["actual_dt"] <= delivered_valid["estimated_dt"]).sum()
    on_time_rate_pct = round(int(on_time) / max(len(delivered_valid), 1) * 100, 2)
    late_deliveries  = int(len(delivered_valid) - on_time)

    # Average delivery delay (for late orders only)
    delivered_valid = delivered_valid.copy()
    delivered_valid["delay_days"] = (
        delivered_valid["actual_dt"] - delivered_valid["estimated_dt"]
    ).dt.days
    late_df = delivered_valid[delivered_valid["delay_days"] > 0]
    avg_delay_days = round(float(late_df["delay_days"].mean()), 2) if len(late_df) > 0 else 0.0
    max_delay_days = int(late_df["delay_days"].max()) if len(late_df) > 0 else 0

    # Overall actual delivery time (purchase → delivered)
    delivered_df["actual_dt2"] = pd.to_datetime(
        delivered_df["order_delivered_customer_date"], errors="coerce"
    )
    delivered_df["total_delivery_days"] = (
        delivered_df["actual_dt2"] - delivered_df["purchase_date"]
    ).dt.days
    avg_delivery_days = round(float(delivered_df["total_delivery_days"].dropna().mean()), 2)

    # Fulfillment time: approval → carrier pickup
    delivered_df["approved_dt"] = pd.to_datetime(delivered_df["order_approved_at"], errors="coerce")
    delivered_df["carrier_dt"]  = pd.to_datetime(delivered_df["order_delivered_carrier_date"], errors="coerce")
    delivered_df["fulfillment_hours"] = (
        (delivered_df["carrier_dt"] - delivered_df["approved_dt"]).dt.total_seconds() / 3600
    )
    avg_fulfillment_hours = round(float(delivered_df["fulfillment_hours"].dropna().mean()), 2)

    # Order status breakdown
    status_dist = df["order_status"].value_counts().to_dict()

    # --- Simulated Supplier KPIs ---
    supplier_kpis = {}
    if po_df is not None and suppliers_df is not None:
        po = po_df.copy()
        po["order_date"]    = pd.to_datetime(po["order_date"],       errors="coerce")
        po["expected_del"]  = pd.to_datetime(po["expected_delivery"],errors="coerce")
        po["actual_del"]    = pd.to_datetime(po["actual_delivery"],  errors="coerce")
        po["lead_time_actual"] = (po["actual_del"] - po["order_date"]).dt.days
        po["on_time_flag"]    = (po["actual_del"] <= po["expected_del"])

        total_pos = int(len(po))
        on_time_pos = int(po["on_time_flag"].sum())
        supplier_on_time_pct = round(on_time_pos / max(total_pos, 1) * 100, 2)
        avg_lead_time        = round(float(po["lead_time_actual"].mean()), 2)

        per_supplier = po.merge(
            suppliers_df[["supplier_id","supplier_name"]], on="supplier_id", how="left"
        ).groupby("supplier_name").agg(
            total_pos=("po_id", "count"),
            on_time_pos=("on_time_flag", "sum"),
            avg_lead_days=("lead_time_actual", "mean"),
        ).reset_index()
        per_supplier["on_time_rate_pct"] = (
            per_supplier["on_time_pos"] / per_supplier["total_pos"] * 100
        ).round(2)
        per_supplier["avg_lead_days"] = per_supplier["avg_lead_days"].round(2)

        supplier_kpis = {
            "data_type": "SIMULATED",
            "total_purchase_orders": total_pos,
            "supplier_on_time_pct": supplier_on_time_pct,
            "avg_lead_time_days": avg_lead_time,
            "per_supplier": per_supplier[
                ["supplier_name","total_pos","on_time_rate_pct","avg_lead_days"]
            ].to_dict("records"),
        }
    else:
        supplier_kpis = {
            "data_type": "SIMULATED",
            "status": "unavailable",
            "reason": "purchase_orders or suppliers data not provided",
        }

    return {
        "data_type": "REAL",
        "filters": {"date_from": date_from, "date_to": date_to},

        # Order volume
        "total_orders": total_orders,
        "total_delivered": total_delivered,
        "total_canceled": total_canceled,
        "cancellation_rate_pct": cancellation_rate_pct,
        "delivery_rate_pct": delivery_rate_pct,
        "order_status_distribution": {str(k): int(v) for k, v in status_dist.items()},

        # Delivery performance
        "on_time_delivery_rate_pct": on_time_rate_pct,
        "late_deliveries": late_deliveries,
        "avg_delay_days_late_only": avg_delay_days,
        "max_delay_days": max_delay_days,
        "avg_total_delivery_days": avg_delivery_days,
        "avg_fulfillment_hours": avg_fulfillment_hours,

        # Supplier (simulated)
        "supplier_performance": supplier_kpis,
    }


if __name__ == "__main__":
    import sys
    from pathlib import Path
    sys.path.insert(0, str(Path(__file__).resolve().parent.parent.parent))
    from analytics.eda.descriptive import load_olist, load_synthetic_olist
    import json

    olist = load_olist()
    syn   = load_synthetic_olist()

    print("Computing Operations KPIs...")
    kpis = compute_operations_kpis(
        olist["orders"], olist["items"],
        suppliers_df=syn["suppliers"], po_df=syn["po"],
    )
    for k, v in kpis.items():
        if k not in ("supplier_performance", "order_status_distribution"):
            print(f"  {k}: {v}")
    print("\nSupplier performance (top 5):")
    sp = kpis["supplier_performance"]
    for k, v in sp.items():
        if k != "per_supplier":
            print(f"  {k}: {v}")
