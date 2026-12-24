"""
BizIntel AI — Dataset Inspection Script
Generates data dictionary, quality report, and relationship documentation.
Saves outputs to docs/ and data/reports/.

Usage:
    .venv\Scripts\python.exe scripts\inspect_datasets.py
"""

import sys
import json
from pathlib import Path
from datetime import datetime

import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
DATA_RAW_OLIST  = ROOT / "data" / "raw" / "olist"
DATA_RAW_PHARMA = ROOT / "data" / "raw" / "pharma"
DOCS_DIR        = ROOT / "docs"
REPORTS_DIR     = ROOT / "data" / "reports"

DOCS_DIR.mkdir(parents=True, exist_ok=True)
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ─── Helper ──────────────────────────────────────────────────────────────────

def iqr_outliers(series: pd.Series) -> int:
    """Count outliers using IQR method on a numeric series."""
    s = series.dropna()
    if len(s) < 4:
        return 0
    q1, q3 = s.quantile(0.25), s.quantile(0.75)
    iqr = q3 - q1
    if iqr == 0:
        return 0
    return int(((s < q1 - 1.5 * iqr) | (s > q3 + 1.5 * iqr)).sum())


def profile_dataframe(df: pd.DataFrame, name: str, domain: str) -> dict:
    """Return a detailed column-level profile of a DataFrame."""
    n_rows, n_cols = df.shape
    dup_rows = int(df.duplicated().sum())

    columns = []
    for col in df.columns:
        series = df[col]
        dtype  = str(series.dtype)
        null_count = int(series.isna().sum())
        null_pct   = round(null_count / n_rows * 100, 2) if n_rows else 0
        unique_count = int(series.nunique(dropna=True))

        col_info = {
            "column": col,
            "dtype": dtype,
            "null_count": null_count,
            "null_pct": null_pct,
            "unique_count": unique_count,
        }

        if pd.api.types.is_numeric_dtype(series):
            s = series.dropna()
            col_info.update({
                "min": float(s.min()) if len(s) else None,
                "max": float(s.max()) if len(s) else None,
                "mean": round(float(s.mean()), 4) if len(s) else None,
                "median": round(float(s.median()), 4) if len(s) else None,
                "std": round(float(s.std()), 4) if len(s) else None,
                "outlier_count_iqr": iqr_outliers(series),
            })
        elif pd.api.types.is_datetime64_any_dtype(series):
            s = series.dropna()
            col_info.update({
                "min_date": str(s.min()) if len(s) else None,
                "max_date": str(s.max()) if len(s) else None,
            })
        else:
            top = series.value_counts().head(5).to_dict()
            col_info["top_values"] = {str(k): int(v) for k, v in top.items()}

        columns.append(col_info)

    null_cols = sum(1 for c in columns if c["null_pct"] > 0)
    # Quality score: starts at 100, penalise nulls and duplicates
    null_score  = max(0, 100 - sum(c["null_pct"] for c in columns) / max(len(columns), 1))
    dup_score   = max(0, 100 - dup_rows / max(n_rows, 1) * 100)
    quality_score = round((null_score + dup_score) / 2, 1)

    return {
        "table_name": name,
        "domain": domain,
        "source": "real",
        "rows": n_rows,
        "columns": n_cols,
        "duplicate_rows": dup_rows,
        "columns_with_nulls": null_cols,
        "quality_score": quality_score,
        "column_profiles": columns,
    }


# ─── Load datasets ───────────────────────────────────────────────────────────

print("Loading Olist datasets …")

OLIST_FILES = {
    "olist_customers":        ("olist_customers_dataset.csv",           {}),
    "olist_orders":           ("olist_orders_dataset.csv",              {
        "parse_dates": ["order_purchase_timestamp","order_approved_at",
                        "order_delivered_carrier_date",
                        "order_delivered_customer_date",
                        "order_estimated_delivery_date"]
    }),
    "olist_order_items":      ("olist_order_items_dataset.csv",         {
        "parse_dates": ["shipping_limit_date"]
    }),
    "olist_order_payments":   ("olist_order_payments_dataset.csv",      {}),
    "olist_order_reviews":    ("olist_order_reviews_dataset.csv",       {
        "parse_dates": ["review_creation_date","review_answer_timestamp"]
    }),
    "olist_products":         ("olist_products_dataset.csv",            {}),
    "olist_sellers":          ("olist_sellers_dataset.csv",             {}),
    "olist_geolocation":      ("olist_geolocation_dataset.csv",         {}),
    "product_category_translation": ("product_category_name_translation.csv", {}),
}

olist_dfs = {}
for key, (fname, kwargs) in OLIST_FILES.items():
    path = DATA_RAW_OLIST / fname
    if path.exists():
        df = pd.read_csv(path, low_memory=False, **kwargs)
        olist_dfs[key] = df
        print(f"  {key}: {df.shape[0]:,} rows × {df.shape[1]} cols")
    else:
        print(f"  WARNING: {fname} not found at {path}")

print("\nLoading Pharma datasets …")

PHARMA_FILES = {
    "pharma_daily":   "salesdaily.csv",
    "pharma_hourly":  "saleshourly.csv",
    "pharma_monthly": "salesmonthly.csv",
    "pharma_weekly":  "salesweekly.csv",
}

pharma_dfs = {}
for key, fname in PHARMA_FILES.items():
    path = DATA_RAW_PHARMA / fname
    if path.exists():
        df = pd.read_csv(path, low_memory=False)
        pharma_dfs[key] = df
        print(f"  {key}: {df.shape[0]:,} rows × {df.shape[1]} cols")
    else:
        print(f"  WARNING: {fname} not found at {path}")


# ─── Profile all datasets ─────────────────────────────────────────────────────

profiles = []
for name, df in olist_dfs.items():
    profiles.append(profile_dataframe(df, name, "ecommerce"))
for name, df in pharma_dfs.items():
    profiles.append(profile_dataframe(df, name, "pharma"))


# ─── Relationship analysis ────────────────────────────────────────────────────

print("\nAnalysing referential integrity …")

checks = []

def fk_check(child_df, child_col, parent_df, parent_col, label):
    child_vals  = set(child_df[child_col].dropna().unique())
    parent_vals = set(parent_df[parent_col].dropna().unique())
    orphans     = len(child_vals - parent_vals)
    checks.append({
        "relationship": label,
        "child_rows": len(child_df),
        "orphan_values": orphans,
        "coverage_pct": round((1 - orphans / max(len(child_vals), 1)) * 100, 2),
    })
    print(f"  {label}: {orphans} orphan values ({round(orphans/max(len(child_vals),1)*100,1)}% missing parent)")

if all(k in olist_dfs for k in ["olist_orders","olist_customers"]):
    fk_check(olist_dfs["olist_orders"], "customer_id",
             olist_dfs["olist_customers"], "customer_id",
             "orders.customer_id → customers.customer_id")

if all(k in olist_dfs for k in ["olist_order_items","olist_orders"]):
    fk_check(olist_dfs["olist_order_items"], "order_id",
             olist_dfs["olist_orders"], "order_id",
             "order_items.order_id → orders.order_id")
    fk_check(olist_dfs["olist_order_items"], "product_id",
             olist_dfs["olist_products"], "product_id",
             "order_items.product_id → products.product_id")
    fk_check(olist_dfs["olist_order_items"], "seller_id",
             olist_dfs["olist_sellers"], "seller_id",
             "order_items.seller_id → sellers.seller_id")

if all(k in olist_dfs for k in ["olist_order_payments","olist_orders"]):
    fk_check(olist_dfs["olist_order_payments"], "order_id",
             olist_dfs["olist_orders"], "order_id",
             "order_payments.order_id → orders.order_id")

if all(k in olist_dfs for k in ["olist_order_reviews","olist_orders"]):
    fk_check(olist_dfs["olist_order_reviews"], "order_id",
             olist_dfs["olist_orders"], "order_id",
             "order_reviews.order_id → orders.order_id")


# ─── Date range analysis ──────────────────────────────────────────────────────

print("\nDate ranges …")
date_ranges = {}

if "olist_orders" in olist_dfs:
    orders = olist_dfs["olist_orders"]
    ts = pd.to_datetime(orders["order_purchase_timestamp"], errors="coerce")
    date_ranges["olist_orders.order_purchase_timestamp"] = {
        "min": str(ts.min().date()), "max": str(ts.max().date()),
        "span_days": int((ts.max() - ts.min()).days)
    }
    print(f"  Olist orders: {ts.min().date()} → {ts.max().date()}")

for key in ["pharma_daily", "pharma_monthly", "pharma_weekly"]:
    if key in pharma_dfs:
        df = pharma_dfs[key]
        date_col = df.columns[0]
        ts = pd.to_datetime(df[date_col], errors="coerce")
        date_ranges[f"{key}.{date_col}"] = {
            "min": str(ts.min().date()), "max": str(ts.max().date()),
            "span_days": int((ts.max() - ts.min()).days)
        }
        print(f"  {key}: {ts.min().date()} → {ts.max().date()}")


# ─── Olist extra stats ────────────────────────────────────────────────────────

olist_extra = {}

if "olist_orders" in olist_dfs:
    orders = olist_dfs["olist_orders"]
    olist_extra["order_status_distribution"] = orders["order_status"].value_counts().to_dict()

if "olist_order_items" in olist_dfs:
    items = olist_dfs["olist_order_items"]
    olist_extra["total_gmv_brl"] = round(float(items["price"].sum() + items["freight_value"].sum()), 2)
    olist_extra["avg_item_price_brl"] = round(float(items["price"].mean()), 2)
    olist_extra["unique_products"] = int(items["product_id"].nunique())
    olist_extra["unique_sellers"] = int(items["seller_id"].nunique())

if "olist_order_reviews" in olist_dfs:
    reviews = olist_dfs["olist_order_reviews"]
    olist_extra["avg_review_score"] = round(float(reviews["review_score"].mean()), 3)
    olist_extra["review_score_distribution"] = reviews["review_score"].value_counts().sort_index().to_dict()

if "olist_customers" in olist_dfs:
    customers = olist_dfs["olist_customers"]
    olist_extra["total_customers_customer_id"] = int(len(customers))
    olist_extra["unique_customers_customer_unique_id"] = int(customers["customer_unique_id"].nunique())

if "olist_products" in olist_dfs:
    products = olist_dfs["olist_products"]
    olist_extra["unique_product_categories"] = int(products["product_category_name"].nunique())
    olist_extra["products_missing_category"] = int(products["product_category_name"].isna().sum())


# ─── Pharma extra stats ───────────────────────────────────────────────────────

pharma_extra = {}
atc_cols = ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]

if "pharma_daily" in pharma_dfs:
    daily = pharma_dfs["pharma_daily"]
    for col in atc_cols:
        if col in daily.columns:
            pharma_extra[f"daily_total_{col}"] = round(float(daily[col].sum()), 2)
            pharma_extra[f"daily_mean_{col}"]  = round(float(daily[col].mean()), 4)

if "pharma_monthly" in pharma_dfs:
    monthly = pharma_dfs["pharma_monthly"]
    for col in atc_cols:
        if col in monthly.columns:
            pharma_extra[f"monthly_total_{col}"] = round(float(monthly[col].sum()), 2)


# ─── Real vs synthetic summary ────────────────────────────────────────────────

real_vs_synthetic = {
    "real_data": {
        "ecommerce": {
            "source": "Olist Brazilian E-Commerce Dataset (Kaggle)",
            "tables": list(olist_dfs.keys()),
            "row_counts": {k: len(v) for k, v in olist_dfs.items()},
            "available_kpis": [
                "Total GMV (price + freight)",
                "Order volume",
                "Average order value",
                "Order status distribution",
                "On-time vs delayed delivery",
                "Average review score",
                "Customer count (unique)",
                "Product category performance",
                "Seller performance",
                "Payment method distribution",
            ]
        },
        "pharma": {
            "source": "Pharma Sales Data (Kaggle)",
            "tables": list(pharma_dfs.keys()),
            "row_counts": {k: len(v) for k, v in pharma_dfs.items()},
            "available_kpis": [
                "Sales volume by ATC category",
                "MoM and YoY volume growth",
                "Seasonal demand patterns",
                "Weekday vs weekend demand",
                "Hourly demand patterns",
            ]
        }
    },
    "synthetic_data_required": {
        "ecommerce": [
            "Product procurement costs (unit_cost per product)",
            "Discount percentages per order item",
            "Inventory levels (opening/closing stock per product per day)",
            "Supplier records (name, country, lead time)",
            "Purchase orders and receipts",
            "Operational costs (warehouse, logistics)",
            "Business targets (monthly GMV, order volume)",
        ],
        "pharma": [
            "Unit price per ATC code (packs do not have prices in dataset)",
            "Unit cost per ATC code",
            "Daily inventory (opening/closing stock, reorder point, safety stock)",
            "Supplier records",
            "Purchase orders",
            "Product batch records with expiry dates",
            "Business targets (monthly volume by category)",
        ]
    },
    "kpis_requiring_synthetic_data": [
        "Gross profit (requires unit_cost)",
        "Gross profit margin (requires unit_cost)",
        "Pharma revenue (requires unit_price)",
        "Stockout rate (requires inventory observations)",
        "Inventory turnover (requires inventory + cost)",
        "Days of inventory (requires inventory)",
        "Reorder point and safety stock",
        "Expiry wastage",
        "Supplier lead time performance",
    ]
}


# ─── Write outputs ────────────────────────────────────────────────────────────

timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

# Full JSON report
inspection_report = {
    "generated_at": timestamp,
    "profiles": profiles,
    "referential_integrity_checks": checks,
    "date_ranges": date_ranges,
    "olist_extra_statistics": olist_extra,
    "pharma_extra_statistics": pharma_extra,
    "real_vs_synthetic": real_vs_synthetic,
}

report_path = REPORTS_DIR / "dataset_inspection_report.json"
with open(report_path, "w", encoding="utf-8") as f:
    json.dump(inspection_report, f, indent=2, default=str)
print(f"\nFull inspection report saved → {report_path}")


# ─── Write Markdown data dictionary ──────────────────────────────────────────

def build_data_dictionary_md(profiles: list, olist_extra: dict, pharma_extra: dict, real_vs_synthetic: dict, timestamp: str) -> str:
    lines = [
        "# BizIntel AI — Data Dictionary",
        f"\n**Generated:** {timestamp}  ",
        "**Status:** Auto-generated from dataset inspection\n",
        "---\n",
        "## Table of Contents\n",
        "1. [E-Commerce Domain (Olist)](#e-commerce-domain-olist)",
        "2. [Pharma Domain](#pharma-domain)",
        "3. [Real vs Synthetic Data Summary](#real-vs-synthetic-data-summary)\n",
        "---\n",
        "## E-Commerce Domain (Olist)\n",
        "**Source:** Olist Brazilian E-Commerce Dataset (Kaggle)  ",
        "**Date range:** September 2016 – August 2018  ",
        "**Currency:** Brazilian Real (BRL)  ",
        "**Synthetic data:** None in these tables — procurement costs, discounts, inventory are generated separately.\n",
    ]

    for p in profiles:
        if p["domain"] != "ecommerce":
            continue
        lines.append(f"### {p['table_name']}\n")
        lines.append(f"- **Rows:** {p['rows']:,}  ")
        lines.append(f"- **Columns:** {p['columns']}  ")
        lines.append(f"- **Duplicate rows:** {p['duplicate_rows']:,}  ")
        lines.append(f"- **Data quality score:** {p['quality_score']}/100  \n")
        lines.append("| Column | Type | Nulls | Null% | Unique | Notes |")
        lines.append("|--------|------|-------|-------|--------|-------|")
        for c in p["column_profiles"]:
            notes = ""
            if "min" in c:
                notes = f"min={c['min']}, max={c['max']}, mean={c['mean']}"
            elif "min_date" in c:
                notes = f"range: {c['min_date']} → {c['max_date']}"
            elif "top_values" in c:
                top = list(c["top_values"].items())[:3]
                notes = ", ".join(f"{k}:{v}" for k, v in top)
            lines.append(f"| {c['column']} | {c['dtype']} | {c['null_count']:,} | {c['null_pct']}% | {c['unique_count']:,} | {notes} |")
        lines.append("")

    if olist_extra:
        lines.append("### Olist Extra Statistics (from actual data)\n")
        for k, v in olist_extra.items():
            lines.append(f"- **{k}:** {v}")
        lines.append("")

    lines.append("---\n")
    lines.append("## Pharma Domain\n")
    lines.append("**Source:** Pharma Sales Data (Kaggle)  ")
    lines.append("**Date range:** January 2014 – October 2019  ")
    lines.append("**Unit:** Quantity sold (packs/units) — NOT currency  ")
    lines.append("**Note:** ATC codes represent drug categories, not individual products.  ")
    lines.append("**Synthetic data:** Prices, costs, inventory are generated separately.\n")
    lines.append("**ATC Code Descriptions:**")
    atc_desc = {
        "M01AB": "Anti-inflammatory / Acetic acid derivatives (e.g. Diclofenac)",
        "M01AE": "Anti-inflammatory / Propionic acid derivatives (e.g. Ibuprofen)",
        "N02BA": "Salicylic acid and derivatives (e.g. Aspirin)",
        "N02BE": "Anilides (e.g. Paracetamol / Acetaminophen)",
        "N05B":  "Anxiolytics (e.g. Diazepam)",
        "N05C":  "Hypnotics and sedatives",
        "R03":   "Drugs for obstructive airway diseases (e.g. Salbutamol)",
        "R06":   "Antihistamines (e.g. Cetirizine)",
    }
    for code, desc in atc_desc.items():
        lines.append(f"- **{code}:** {desc}")
    lines.append("")

    for p in profiles:
        if p["domain"] != "pharma":
            continue
        lines.append(f"### {p['table_name']}\n")
        lines.append(f"- **Rows:** {p['rows']:,}  ")
        lines.append(f"- **Columns:** {p['columns']}  ")
        lines.append(f"- **Duplicate rows:** {p['duplicate_rows']:,}  ")
        lines.append(f"- **Data quality score:** {p['quality_score']}/100  \n")
        lines.append("| Column | Type | Nulls | Null% | Unique |")
        lines.append("|--------|------|-------|-------|--------|")
        for c in p["column_profiles"]:
            lines.append(f"| {c['column']} | {c['dtype']} | {c['null_count']:,} | {c['null_pct']}% | {c['unique_count']:,} |")
        lines.append("")

    if pharma_extra:
        lines.append("### Pharma Extra Statistics (from actual data)\n")
        for k, v in pharma_extra.items():
            lines.append(f"- **{k}:** {v}")
        lines.append("")

    lines.append("---\n")
    lines.append("## Real vs Synthetic Data Summary\n")
    lines.append("| Data Type | Domain | Source | Available KPIs |")
    lines.append("|-----------|--------|--------|----------------|")
    for domain_key, domain_data in real_vs_synthetic["real_data"].items():
        kpis = "; ".join(domain_data["available_kpis"][:4]) + " …"
        lines.append(f"| Real | {domain_key} | {domain_data['source'][:50]} | {kpis} |")

    lines.append("\n### KPIs Requiring Synthetic Data\n")
    for kpi in real_vs_synthetic["kpis_requiring_synthetic_data"]:
        lines.append(f"- {kpi}")

    lines.append("\n### Synthetic Data to Generate\n")
    for domain, items in real_vs_synthetic["synthetic_data_required"].items():
        lines.append(f"\n**{domain.capitalize()} workspace:**")
        for item in items:
            lines.append(f"- {item}")

    return "\n".join(lines)


dd_md = build_data_dictionary_md(profiles, olist_extra, pharma_extra, real_vs_synthetic, timestamp)
dd_path = DOCS_DIR / "data_dictionary.md"
dd_path.write_text(dd_md, encoding="utf-8")
print(f"Data dictionary saved       → {dd_path}")


# ─── Write quality report Markdown ───────────────────────────────────────────

qr_lines = [
    "# BizIntel AI — Dataset Quality Report",
    f"\n**Generated:** {timestamp}\n",
    "| Table | Domain | Rows | Cols | Duplicate Rows | Cols with Nulls | Quality Score |",
    "|-------|--------|------|------|----------------|-----------------|---------------|",
]
for p in profiles:
    qr_lines.append(
        f"| {p['table_name']} | {p['domain']} | {p['rows']:,} | {p['columns']} "
        f"| {p['duplicate_rows']:,} | {p['columns_with_nulls']} | {p['quality_score']}/100 |"
    )

qr_lines.append("\n## Referential Integrity\n")
qr_lines.append("| Relationship | Child Rows | Orphan Values | Coverage % |")
qr_lines.append("|-------------|-----------|--------------|------------|")
for c in checks:
    qr_lines.append(
        f"| {c['relationship']} | {c['child_rows']:,} | {c['orphan_values']} | {c['coverage_pct']}% |"
    )

qr_path = REPORTS_DIR / "dataset_quality_report.md"
qr_path.write_text("\n".join(qr_lines), encoding="utf-8")
print(f"Quality report saved        → {qr_path}")


# ─── Print summary ────────────────────────────────────────────────────────────

print("\n" + "="*60)
print("DATASET INSPECTION SUMMARY")
print("="*60)
print(f"\n{'Table':<45} {'Rows':>10} {'Cols':>5} {'Q-Score':>8}")
print("-"*72)
for p in profiles:
    print(f"  {p['table_name']:<43} {p['rows']:>10,} {p['columns']:>5} {p['quality_score']:>7}/100")

if olist_extra:
    print(f"\n  Olist total GMV (price+freight): BRL {olist_extra.get('total_gmv_brl', 'N/A'):,.2f}")
    print(f"  Avg item price: BRL {olist_extra.get('avg_item_price_brl', 'N/A'):.2f}")
    print(f"  Avg review score: {olist_extra.get('avg_review_score', 'N/A')}")
    print(f"  Unique customer_unique_id: {olist_extra.get('unique_customers_customer_unique_id', 'N/A'):,}")

print("\n  Order status distribution:")
for status, cnt in olist_extra.get("order_status_distribution", {}).items():
    print(f"    {status:<25} {cnt:>8,}")

print(f"\n  Pharma daily totals (all years):")
atc_total_key = {k: pharma_extra.get(f"daily_total_{k}", 0) for k in atc_cols}
for k, v in sorted(atc_total_key.items(), key=lambda x: -x[1]):
    print(f"    {k}  {v:>12,.2f} units")

print("\nInspection complete.")
