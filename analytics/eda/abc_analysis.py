"""
BizIntel AI — ABC Analysis Module
Classifies products by cumulative revenue contribution.
A = top 80%, B = 80-95%, C = 95-100%
"""

from __future__ import annotations
import pandas as pd
import numpy as np


def abc_products(items: pd.DataFrame,
                  orders: pd.DataFrame,
                  products: pd.DataFrame,
                  cat_trans: pd.DataFrame) -> pd.DataFrame:
    """
    ABC classification of Olist products by GMV (price only, not freight).

    Parameters
    ----------
    items      : olist_order_items_dataset
    orders     : olist_orders_dataset (to filter delivered)
    products   : olist_products_dataset
    cat_trans  : product_category_name_translation

    Returns
    -------
    DataFrame sorted by gmv desc with abc_class column
    """
    delivered_ids = orders.loc[orders["order_status"] == "delivered", "order_id"]
    del_items = items[items["order_id"].isin(delivered_ids)].copy()

    # Revenue per product
    product_rev = del_items.groupby("product_id").agg(
        total_gmv_brl=("price", "sum"),
        order_count=("order_id", "nunique"),
        total_units=("order_item_id", "count"),
    ).reset_index()

    cat_map = dict(zip(cat_trans["product_category_name"],
                       cat_trans["product_category_name_english"]))
    p = products[["product_id", "product_category_name"]].copy()
    p["category_en"] = p["product_category_name"].map(cat_map).fillna(p["product_category_name"])

    product_rev = product_rev.merge(p[["product_id", "category_en"]], on="product_id", how="left")
    product_rev["category_en"] = product_rev["category_en"].fillna("unknown")

    # Sort by revenue descending
    product_rev = product_rev.sort_values("total_gmv_brl", ascending=False).reset_index(drop=True)
    total_rev = product_rev["total_gmv_brl"].sum()
    product_rev["revenue_pct"]    = (product_rev["total_gmv_brl"] / total_rev * 100).round(4)
    product_rev["cumulative_pct"] = product_rev["revenue_pct"].cumsum().round(4)

    # Classify
    product_rev["abc_class"] = "C"
    product_rev.loc[product_rev["cumulative_pct"] <= 95, "abc_class"] = "B"
    product_rev.loc[product_rev["cumulative_pct"] <= 80, "abc_class"] = "A"

    return product_rev


def abc_categories(items: pd.DataFrame,
                    orders: pd.DataFrame,
                    products: pd.DataFrame,
                    cat_trans: pd.DataFrame) -> pd.DataFrame:
    """ABC analysis at category level."""
    delivered_ids = orders.loc[orders["order_status"] == "delivered", "order_id"]
    del_items = items[items["order_id"].isin(delivered_ids)].copy()

    cat_map = dict(zip(cat_trans["product_category_name"],
                       cat_trans["product_category_name_english"]))
    p = products[["product_id", "product_category_name"]].copy()
    p["category_en"] = p["product_category_name"].map(cat_map).fillna(p["product_category_name"])

    merged = del_items.merge(p[["product_id", "category_en"]], on="product_id", how="left")
    merged["category_en"] = merged["category_en"].fillna("unknown")

    cat_rev = merged.groupby("category_en").agg(
        total_gmv_brl=("price", "sum"),
        product_count=("product_id", "nunique"),
        order_count=("order_id", "nunique"),
    ).reset_index().sort_values("total_gmv_brl", ascending=False).reset_index(drop=True)

    total = cat_rev["total_gmv_brl"].sum()
    cat_rev["revenue_pct"]    = (cat_rev["total_gmv_brl"] / total * 100).round(4)
    cat_rev["cumulative_pct"] = cat_rev["revenue_pct"].cumsum().round(4)
    cat_rev["abc_class"] = "C"
    cat_rev.loc[cat_rev["cumulative_pct"] <= 95, "abc_class"] = "B"
    cat_rev.loc[cat_rev["cumulative_pct"] <= 80, "abc_class"] = "A"

    return cat_rev


def abc_summary(abc_df: pd.DataFrame) -> dict:
    """Return count and revenue share per ABC class."""
    total_rev = abc_df["total_gmv_brl"].sum()
    result = {}
    for cls in ["A", "B", "C"]:
        sub = abc_df[abc_df["abc_class"] == cls]
        result[cls] = {
            "count": int(len(sub)),
            "revenue_brl": round(float(sub["total_gmv_brl"].sum()), 2),
            "revenue_pct": round(float(sub["total_gmv_brl"].sum() / total_rev * 100), 2),
        }
    return result


if __name__ == "__main__":
    from descriptive import load_olist
    olist = load_olist()
    print("Running ABC product analysis...")
    abc = abc_products(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
    print(f"\nTotal products analysed: {len(abc):,}")
    print("\nABC summary:")
    import json
    print(json.dumps(abc_summary(abc), indent=2))
    print("\nTop 10 Class-A products:")
    print(abc[abc["abc_class"]=="A"].head(10)[
        ["product_id","category_en","total_gmv_brl","revenue_pct","cumulative_pct","abc_class"]
    ].to_string())
    print("\nCategory ABC:")
    cat_abc = abc_categories(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
    print(cat_abc[["category_en","total_gmv_brl","revenue_pct","cumulative_pct","abc_class"]].head(20).to_string())
