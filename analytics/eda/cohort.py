"""
BizIntel AI — Cohort Analysis Module
Customer cohort retention matrix using customer_unique_id.
"""

from __future__ import annotations
import pandas as pd
import numpy as np


def build_cohort_matrix(orders: pd.DataFrame, max_cohort_months: int = 12) -> dict:
    """
    Build a customer retention cohort matrix.

    Uses customer_unique_id (not customer_id) for repeat-purchase analysis.
    Only considers 'delivered' orders.

    Returns:
        {
            "matrix": pd.DataFrame (cohort_month × months_since_first),
            "retention_pct": pd.DataFrame (percentages),
            "summary": dict of key stats,
        }
    """
    # Filter to delivered orders only
    delivered = orders[orders["order_status"] == "delivered"].copy()
    delivered["purchase_date"] = pd.to_datetime(
        delivered["order_purchase_timestamp"], errors="coerce"
    )
    delivered = delivered.dropna(subset=["purchase_date"])

    # Merge customer_unique_id from customers data
    # NOTE: orders only has customer_id. We need customer_unique_id from customers table.
    # If not available, use customer_id as approximation (each order gets new customer_id,
    # so this underestimates retention — documented limitation)

    if "customer_unique_id" not in delivered.columns:
        # Use customer_id as fallback — each order has a unique customer_id in Olist
        # This means retention will be 0 (every customer appears as new) — document this
        return {
            "matrix": pd.DataFrame(),
            "retention_pct": pd.DataFrame(),
            "summary": {
                "note": "customer_unique_id not available in orders table. "
                        "Must join customers table to compute true retention.",
                "workaround": "Merge orders with customers on customer_id to get customer_unique_id",
            },
        }

    delivered["cohort_month"] = delivered["purchase_date"].dt.to_period("M")
    delivered["order_month"]  = delivered["purchase_date"].dt.to_period("M")

    # First purchase month per customer
    first_order = (
        delivered.groupby("customer_unique_id")["cohort_month"]
        .min()
        .reset_index(name="first_month")
    )
    delivered = delivered.merge(first_order, on="customer_unique_id")

    delivered["months_since_first"] = (
        (delivered["order_month"] - delivered["first_month"])
        .apply(lambda x: x.n if hasattr(x, "n") else int(x))
    )
    delivered = delivered[delivered["months_since_first"] <= max_cohort_months]

    matrix = (
        delivered.groupby(["first_month", "months_since_first"])["customer_unique_id"]
        .nunique()
        .unstack(fill_value=0)
    )

    # Compute cohort sizes (month 0)
    cohort_sizes = matrix[0] if 0 in matrix.columns else pd.Series(dtype=int)
    retention_pct = matrix.divide(cohort_sizes, axis=0).mul(100).round(2)

    # Summary stats
    n_cohorts       = len(matrix)
    avg_m1_retention = float(retention_pct.get(1, pd.Series()).mean()) if 1 in retention_pct.columns else 0.0
    avg_m3_retention = float(retention_pct.get(3, pd.Series()).mean()) if 3 in retention_pct.columns else 0.0
    avg_m6_retention = float(retention_pct.get(6, pd.Series()).mean()) if 6 in retention_pct.columns else 0.0

    return {
        "matrix": matrix,
        "retention_pct": retention_pct,
        "summary": {
            "n_cohorts": n_cohorts,
            "total_customers": int(first_order["customer_unique_id"].nunique()),
            "avg_month1_retention_pct": round(avg_m1_retention, 2),
            "avg_month3_retention_pct": round(avg_m3_retention, 2),
            "avg_month6_retention_pct": round(avg_m6_retention, 2),
        },
    }


def run_cohort_analysis(orders: pd.DataFrame,
                         customers: pd.DataFrame) -> dict:
    """
    Full cohort analysis: merge customers to get customer_unique_id, then build matrix.
    """
    # Join customer_unique_id onto orders
    cust_map = customers.set_index("customer_id")["customer_unique_id"]
    orders_with_uid = orders.copy()
    orders_with_uid["customer_unique_id"] = orders_with_uid["customer_id"].map(cust_map)
    return build_cohort_matrix(orders_with_uid)


if __name__ == "__main__":
    from descriptive import load_olist
    olist = load_olist()
    print("Running cohort analysis...")
    result = run_cohort_analysis(olist["orders"], olist["customers"])
    print(f"Summary: {result['summary']}")
    if not result["retention_pct"].empty:
        print("\nRetention % matrix (first 6 months, first 6 cohorts):")
        print(result["retention_pct"].iloc[:6, :7].to_string())
