"""
BizIntel AI — Data Validation Script
Validates raw datasets and synthetic data against schema expectations.

Checks performed:
1.  Dataset loading (all CSV files readable)
2.  Schema validation (expected columns present)
3.  Missing-value report on critical columns
4.  Duplicate record detection on primary keys
5.  Foreign key referential integrity
6.  Data type consistency
7.  Date range sanity checks
8.  Inventory balance equation (closing = opening + receipts - sales - waste)
9.  Synthetic data reproducibility (re-run with seed=42 produces same row counts)
10. Purchase order consistency (actual_delivery >= order_date)
11. Batch expiry consistency (expiry_date > manufacture_date)
12. Workspace separation (no cross-domain joins in synthetic data)
13. Non-negative financial values

Usage:
    .venv\Scripts\python.exe scripts\validate_data.py
"""

import sys
from pathlib import Path
from datetime import date

import pandas as pd
import numpy as np

ROOT        = Path(__file__).resolve().parent.parent
RAW_OLIST   = ROOT / "data" / "raw"  / "olist"
RAW_PHARMA  = ROOT / "data" / "raw"  / "pharma"
SYN_OLIST   = ROOT / "data" / "synthetic" / "olist"
SYN_PHARMA  = ROOT / "data" / "synthetic" / "pharma"

PASS = "[PASS]"
FAIL = "[FAIL]"
WARN = "[WARN]"

results = []


def check(name: str, passed: bool, detail: str = "", warning: bool = False) -> bool:
    status = WARN if warning else (PASS if passed else FAIL)
    results.append({"test": name, "status": status, "detail": detail})
    icon = "  " + status
    print(f"{icon}  {name}")
    if detail:
        print(f"       {detail}")
    return passed


def load(path: Path) -> pd.DataFrame | None:
    try:
        df = pd.read_csv(path, low_memory=False)
        return df
    except Exception as e:
        check(f"Load {path.name}", False, str(e))
        return None


# ─────────────────────────────────────────────────────────────────────────────
# 1. DATASET LOADING
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 1. Dataset Loading ──────────────────────────────────────────")

EXPECTED_RAW = {
    RAW_OLIST / "olist_customers_dataset.csv":           99441,
    RAW_OLIST / "olist_orders_dataset.csv":              99441,
    RAW_OLIST / "olist_order_items_dataset.csv":        112650,
    RAW_OLIST / "olist_order_payments_dataset.csv":     103886,
    RAW_OLIST / "olist_order_reviews_dataset.csv":       99224,
    RAW_OLIST / "olist_products_dataset.csv":            32951,
    RAW_OLIST / "olist_sellers_dataset.csv":              3095,
    RAW_OLIST / "product_category_name_translation.csv":    71,
    RAW_PHARMA / "salesdaily.csv":                        2106,
    RAW_PHARMA / "saleshourly.csv":                      50532,
    RAW_PHARMA / "salesmonthly.csv":                        70,
    RAW_PHARMA / "salesweekly.csv":                        302,
}

dfs = {}
for path, expected_rows in EXPECTED_RAW.items():
    df = load(path)
    if df is not None:
        actual = len(df)
        ok = actual == expected_rows
        dfs[path.stem] = df
        check(f"Load {path.name} ({actual:,} rows)", ok,
              f"expected {expected_rows:,}, got {actual:,}")
    else:
        check(f"Load {path.name}", False, "File not found or unreadable")

EXPECTED_SYN = {
    SYN_OLIST  / "suppliers.csv":              15,
    SYN_OLIST  / "product_costs.csv":        32951,
    SYN_OLIST  / "order_item_discounts.csv": 112650,
    SYN_OLIST  / "inventory.csv":            92587,
    SYN_OLIST  / "inventory_movements.csv":  33189,
    SYN_OLIST  / "purchase_orders.csv":      33189,
    SYN_OLIST  / "purchase_receipts.csv":    33189,
    SYN_OLIST  / "operational_costs.csv":      390,
    SYN_OLIST  / "business_targets.csv":        96,
    SYN_PHARMA / "suppliers.csv":               8,
    SYN_PHARMA / "pharma_product_pricing.csv":  8,
    SYN_PHARMA / "inventory.csv":           16848,
    SYN_PHARMA / "inventory_movements.csv":   801,
    SYN_PHARMA / "purchase_orders.csv":       801,
    SYN_PHARMA / "purchase_receipts.csv":     801,
    SYN_PHARMA / "product_batches.csv":       801,
    SYN_PHARMA / "business_targets.csv":      560,
}

syn_dfs = {}
for path, expected_rows in EXPECTED_SYN.items():
    df = load(path)
    if df is not None:
        actual = len(df)
        ok = actual == expected_rows
        key = path.parent.name + "_" + path.stem
        syn_dfs[key] = df
        check(f"Load synthetic {path.parent.name}/{path.name}", ok,
              f"expected {expected_rows:,}, got {actual:,}")
    else:
        check(f"Load synthetic {path.name}", False, "File not found")


# ─────────────────────────────────────────────────────────────────────────────
# 2. SCHEMA VALIDATION
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 2. Schema Validation ────────────────────────────────────────")

EXPECTED_COLS = {
    "olist_customers_dataset": {"customer_id","customer_unique_id","customer_zip_code_prefix","customer_city","customer_state"},
    "olist_orders_dataset":    {"order_id","customer_id","order_status","order_purchase_timestamp",
                                 "order_approved_at","order_delivered_carrier_date",
                                 "order_delivered_customer_date","order_estimated_delivery_date"},
    "olist_order_items_dataset": {"order_id","order_item_id","product_id","seller_id",
                                   "shipping_limit_date","price","freight_value"},
    "olist_order_payments_dataset": {"order_id","payment_sequential","payment_type",
                                      "payment_installments","payment_value"},
    "olist_order_reviews_dataset": {"review_id","order_id","review_score"},
    "olist_products_dataset": {"product_id","product_category_name"},
    "olist_sellers_dataset":  {"seller_id","seller_zip_code_prefix","seller_city","seller_state"},
    "salesdaily":  {"datum","M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"},
    "salesmonthly":{"datum","M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"},
}

for name, expected in EXPECTED_COLS.items():
    if name in dfs:
        actual = set(dfs[name].columns)
        missing = expected - actual
        ok = len(missing) == 0
        check(f"Schema {name}", ok, f"missing columns: {missing}" if not ok else "all columns present")


# ─────────────────────────────────────────────────────────────────────────────
# 3. MISSING VALUES ON CRITICAL COLUMNS
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 3. Missing Values (Critical Columns) ────────────────────────")

CRITICAL_NULLS = [
    ("olist_customers_dataset", "customer_id"),
    ("olist_customers_dataset", "customer_unique_id"),
    ("olist_orders_dataset",    "order_id"),
    ("olist_orders_dataset",    "customer_id"),
    ("olist_orders_dataset",    "order_purchase_timestamp"),
    ("olist_order_items_dataset", "order_id"),
    ("olist_order_items_dataset", "product_id"),
    ("olist_order_items_dataset", "price"),
    ("olist_order_payments_dataset", "order_id"),
    ("olist_order_payments_dataset", "payment_value"),
    ("salesdaily", "datum"),
]

for table, col in CRITICAL_NULLS:
    if table in dfs:
        nulls = int(dfs[table][col].isna().sum())
        ok    = nulls == 0
        check(f"No nulls in {table}.{col}", ok, f"{nulls} null values found")


# ─────────────────────────────────────────────────────────────────────────────
# 4. DUPLICATE PRIMARY KEYS
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 4. Duplicate Primary Keys ───────────────────────────────────")

PK_CHECKS = [
    ("olist_customers_dataset",        ["customer_id"]),
    ("olist_orders_dataset",           ["order_id"]),
    ("olist_order_items_dataset",      ["order_id","order_item_id"]),
    ("olist_order_payments_dataset",   ["order_id","payment_sequential"]),
    ("olist_order_reviews_dataset",    ["review_id"]),
    ("olist_products_dataset",         ["product_id"]),
    ("olist_sellers_dataset",          ["seller_id"]),
]

for table, pk_cols in PK_CHECKS:
    if table in dfs:
        df       = dfs[table]
        dup_count= int(df.duplicated(subset=pk_cols).sum())
        ok       = dup_count == 0
        check(f"No duplicate PK in {table}", ok, f"{dup_count} duplicate rows on {pk_cols}")


# ─────────────────────────────────────────────────────────────────────────────
# 5. FOREIGN KEY INTEGRITY
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 5. Foreign Key Integrity ────────────────────────────────────")

FK_CHECKS = [
    ("olist_orders_dataset",         "customer_id",
     "olist_customers_dataset",      "customer_id"),
    ("olist_order_items_dataset",    "order_id",
     "olist_orders_dataset",         "order_id"),
    ("olist_order_items_dataset",    "product_id",
     "olist_products_dataset",       "product_id"),
    ("olist_order_items_dataset",    "seller_id",
     "olist_sellers_dataset",        "seller_id"),
    ("olist_order_payments_dataset", "order_id",
     "olist_orders_dataset",         "order_id"),
    ("olist_order_reviews_dataset",  "order_id",
     "olist_orders_dataset",         "order_id"),
]

for child_tbl, child_col, parent_tbl, parent_col in FK_CHECKS:
    if child_tbl in dfs and parent_tbl in dfs:
        child_vals  = set(dfs[child_tbl][child_col].dropna().unique())
        parent_vals = set(dfs[parent_tbl][parent_col].dropna().unique())
        orphans     = len(child_vals - parent_vals)
        ok          = orphans == 0
        check(f"FK {child_tbl}.{child_col} → {parent_tbl}.{parent_col}", ok,
              f"{orphans} orphan values" if not ok else "0 orphans")


# ─────────────────────────────────────────────────────────────────────────────
# 6. DATA TYPE CONSISTENCY
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 6. Data Type Consistency ────────────────────────────────────")

if "olist_order_items_dataset" in dfs:
    items = dfs["olist_order_items_dataset"]
    ok_price  = pd.to_numeric(items["price"],        errors="coerce").notna().all()
    ok_freight= pd.to_numeric(items["freight_value"],errors="coerce").notna().all()
    check("order_items.price  is numeric",        ok_price)
    check("order_items.freight_value is numeric", ok_freight)
    check("order_items.price >= 0",
          bool((pd.to_numeric(items["price"], errors="coerce") >= 0).all()))
    check("order_items.freight_value >= 0",
          bool((pd.to_numeric(items["freight_value"], errors="coerce") >= 0).all()))

if "olist_order_reviews_dataset" in dfs:
    reviews = dfs["olist_order_reviews_dataset"]
    scores  = pd.to_numeric(reviews["review_score"], errors="coerce").dropna()
    ok_range= bool(((scores >= 1) & (scores <= 5)).all())
    check("review_score in [1,5]", ok_range, f"min={scores.min()}, max={scores.max()}")

if "salesdaily" in dfs:
    daily   = dfs["salesdaily"]
    atc_cols= ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]
    for col in atc_cols:
        if col in daily.columns:
            vals = pd.to_numeric(daily[col], errors="coerce")
            ok   = vals.notna().all() and bool((vals >= 0).all())
            check(f"pharma_daily.{col} is non-negative numeric", ok)


# ─────────────────────────────────────────────────────────────────────────────
# 7. DATE RANGE SANITY
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 7. Date Range Sanity ────────────────────────────────────────")

if "olist_orders_dataset" in dfs:
    orders = dfs["olist_orders_dataset"]
    ts     = pd.to_datetime(orders["order_purchase_timestamp"], errors="coerce")
    min_d, max_d = ts.min().date(), ts.max().date()
    ok_min = min_d >= date(2016, 1, 1)
    ok_max = max_d <= date(2019, 1, 1)
    check("olist orders date range 2016–2018", ok_min and ok_max,
          f"actual range: {min_d} → {max_d}")

if "salesdaily" in dfs:
    daily = dfs["salesdaily"]
    dates = pd.to_datetime(daily["datum"], errors="coerce")
    min_d, max_d = dates.min().date(), dates.max().date()
    ok_min = min_d >= date(2013, 1, 1)
    ok_max = max_d <= date(2020, 1, 1)
    check("pharma daily date range 2014–2019", ok_min and ok_max,
          f"actual range: {min_d} → {max_d}")


# ─────────────────────────────────────────────────────────────────────────────
# 8. INVENTORY BALANCE EQUATION
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 8. Inventory Balance Equation ───────────────────────────────")

BALANCE_CHECKS = [
    {
        "path": SYN_OLIST / "inventory.csv",
        "open": "opening_stock", "rcpt": "receipts",
        "sold": "units_sold",    "waste": "simulated_waste",
        "label": "Olist inventory balance",
    },
    {
        "path": SYN_PHARMA / "inventory.csv",
        "open": "opening_stock", "rcpt": "receipts",
        "sold": "observed_sales","waste": "simulated_expiry_waste",
        "label": "Pharma inventory balance",
    },
]

for bc in BALANCE_CHECKS:
    path = bc["path"]
    if path.exists():
        df       = pd.read_csv(path, low_memory=False)
        expected = df[bc["open"]] + df[bc["rcpt"]] - df[bc["sold"]] - df[bc["waste"]]
        ok       = np.allclose(expected.values, df["closing_stock"].values, atol=0.01)
        no_neg   = bool((df["closing_stock"] >= -0.01).all())
        check(f"{bc['label']}: closing = opening + receipts - sales - waste", ok,
              f"{len(df):,} rows checked")
        check(f"{bc['label']}: no negative closing stock", no_neg)


# ─────────────────────────────────────────────────────────────────────────────
# 9. SYNTHETIC DATA REPRODUCIBILITY
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 9. Synthetic Data Reproducibility ───────────────────────────")

import subprocess, json

result = subprocess.run(
    [str(ROOT / ".venv" / "Scripts" / "python.exe"),
     str(ROOT / "scripts" / "generate_business_data.py"),
     "--root", str(ROOT), "--seed", "42"],
    capture_output=True, text=True
)
manifest_path = ROOT / "data" / "reports" / "synthetic_data_manifest.json"
if manifest_path.exists():
    with open(manifest_path) as f:
        manifest = json.load(f)
    # Use full relative path as key to avoid collisions between olist/pharma same-named files
    row_counts = {e["file"].replace("\\", "/"): e["rows"] for e in manifest["files"]}
    for path, expected_rows in EXPECTED_SYN.items():
        # Build the same relative key the generator uses
        rel_key = str(path.relative_to(ROOT)).replace("\\", "/")
        actual  = row_counts.get(rel_key, None)
        if actual is not None:
            ok = actual == expected_rows
            check(f"Reproducibility: {path.parent.name}/{path.name}", ok,
                  f"expected {expected_rows:,}, re-run produced {actual:,}")
        else:
            check(f"Reproducibility: {path.parent.name}/{path.name}", False,
                  f"not found in manifest (key={rel_key})")
else:
    check("Synthetic data reproducibility", False, "manifest not found after re-run")


# ─────────────────────────────────────────────────────────────────────────────
# 10. PURCHASE ORDER CONSISTENCY
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 10. Purchase Order Consistency ──────────────────────────────")

for domain, path in [("olist", SYN_OLIST / "purchase_orders.csv"),
                      ("pharma", SYN_PHARMA / "purchase_orders.csv")]:
    if path.exists():
        po = pd.read_csv(path, low_memory=False)
        order_dates  = pd.to_datetime(po["order_date"],        errors="coerce")
        actual_dates = pd.to_datetime(po["actual_delivery"],   errors="coerce")
        ok = bool((actual_dates >= order_dates).all())
        check(f"{domain} PO: actual_delivery >= order_date", ok,
              f"{len(po):,} POs checked")


# ─────────────────────────────────────────────────────────────────────────────
# 11. BATCH EXPIRY CONSISTENCY
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 11. Batch Expiry Consistency ────────────────────────────────")

batch_path = SYN_PHARMA / "product_batches.csv"
if batch_path.exists():
    batches = pd.read_csv(batch_path, low_memory=False)
    mfg = pd.to_datetime(batches["manufacture_date"], errors="coerce")
    exp = pd.to_datetime(batches["expiry_date"],       errors="coerce")
    ok  = bool((exp > mfg).all())
    check("Pharma batches: expiry_date > manufacture_date", ok,
          f"{len(batches):,} batches checked")
    shelf_days = (exp - mfg).dt.days
    ok_shelf   = bool(((shelf_days >= 180) & (shelf_days <= 730)).all())
    check("Pharma batches: shelf life 180–730 days", ok_shelf,
          f"min={shelf_days.min()} days, max={shelf_days.max()} days")


# ─────────────────────────────────────────────────────────────────────────────
# 12. WORKSPACE SEPARATION
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 12. Workspace Separation ────────────────────────────────────")

if (SYN_OLIST / "suppliers.csv").exists() and (SYN_PHARMA / "suppliers.csv").exists():
    ec_supp  = pd.read_csv(SYN_OLIST  / "suppliers.csv")["supplier_id"].tolist()
    ph_supp  = pd.read_csv(SYN_PHARMA / "suppliers.csv")["supplier_id"].tolist()
    overlap  = set(ec_supp) & set(ph_supp)
    ok       = len(overlap) == 0
    check("No supplier_id overlap between ecommerce and pharma", ok,
          f"overlap: {overlap}" if not ok else "clean separation")

if (SYN_OLIST / "purchase_orders.csv").exists():
    ec_po   = pd.read_csv(SYN_OLIST / "purchase_orders.csv")
    all_ec  = (ec_po["domain"] == "ecommerce").all()
    check("Olist purchase orders domain = 'ecommerce'", bool(all_ec))

if (SYN_PHARMA / "purchase_orders.csv").exists():
    ph_po   = pd.read_csv(SYN_PHARMA / "purchase_orders.csv")
    all_ph  = (ph_po["domain"] == "pharma").all()
    check("Pharma purchase orders domain = 'pharma'", bool(all_ph))


# ─────────────────────────────────────────────────────────────────────────────
# 13. NON-NEGATIVE FINANCIAL VALUES
# ─────────────────────────────────────────────────────────────────────────────

print("\n── 13. Non-Negative Financial Values ───────────────────────────")

FIN_CHECKS = [
    (SYN_OLIST / "product_costs.csv",          "unit_cost_brl"),
    (SYN_OLIST / "purchase_orders.csv",         "total_cost_brl"),
    (SYN_PHARMA / "pharma_product_pricing.csv", "unit_cost_eur"),
    (SYN_PHARMA / "pharma_product_pricing.csv", "unit_price_eur"),
    (SYN_PHARMA / "inventory.csv",              "inventory_value_eur"),
]

for path, col in FIN_CHECKS:
    if path.exists():
        df  = pd.read_csv(path, low_memory=False)
        if col in df.columns:
            vals = pd.to_numeric(df[col], errors="coerce").dropna()
            ok   = bool((vals >= 0).all())
            check(f"{path.parent.name}/{path.name}: {col} >= 0", ok,
                  f"min value = {vals.min():.4f}")

if (SYN_PHARMA / "pharma_product_pricing.csv").exists():
    pricing = pd.read_csv(SYN_PHARMA / "pharma_product_pricing.csv")
    ok = bool((pricing["unit_price_eur"] > pricing["unit_cost_eur"]).all())
    check("Pharma pricing: unit_price > unit_cost (margin > 0)", ok)


# ─────────────────────────────────────────────────────────────────────────────
# SUMMARY
# ─────────────────────────────────────────────────────────────────────────────

print("\n" + "="*60)
print("VALIDATION SUMMARY")
print("="*60)

passed = sum(1 for r in results if r["status"] == PASS)
failed = sum(1 for r in results if r["status"] == FAIL)
warned = sum(1 for r in results if r["status"] == WARN)
total  = len(results)

print(f"\n  Total checks : {total}")
print(f"  Passed       : {passed}")
print(f"  Failed       : {failed}")
print(f"  Warnings     : {warned}")

if failed > 0:
    print("\n  FAILED TESTS:")
    for r in results:
        if r["status"] == FAIL:
            print(f"    ✗ {r['test']}")
            if r["detail"]:
                print(f"      {r['detail']}")

report_lines = ["# BizIntel AI — Data Validation Report\n"]
report_lines.append(f"**Run date:** {date.today()}\n")
report_lines.append(f"| Status | Count |\n|--------|-------|\n"
                    f"| Pass | {passed} |\n| Fail | {failed} |\n| Warn | {warned} |\n")
report_lines.append("\n## Detailed Results\n")
report_lines.append("| # | Test | Status | Detail |")
report_lines.append("|---|------|--------|--------|")
for i, r in enumerate(results, 1):
    report_lines.append(f"| {i} | {r['test']} | {r['status']} | {r['detail']} |")

report_path = ROOT / "data" / "reports" / "validation_report.md"
report_path.write_text("\n".join(report_lines), encoding="utf-8")
print(f"\n  Full report → {report_path}")

exit_code = 1 if failed > 0 else 0
print(f"\n{'All validation checks passed.' if exit_code == 0 else 'Some checks failed — review report.'}")
sys.exit(exit_code)
