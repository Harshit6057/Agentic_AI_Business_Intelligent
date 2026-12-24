"""
BizIntel AI — Synthetic Business Data Generator
Generates realistic supplementary data for both e-commerce and pharma workspaces.

IMPORTANT:
- All synthetic records carry is_synthetic=True
- Results are deterministic: same seed always produces same output
- Synthetic costs/prices must NOT be presented as actual company financials
- Inventory balances enforce: closing = opening + receipts - sales - wastage
- No actual stockouts are invented from observed sales data

Usage:
    .venv\Scripts\python.exe scripts\generate_business_data.py [--root PATH] [--seed 42]
"""

import argparse
import sys
import json
from pathlib import Path
from datetime import date, timedelta

import pandas as pd
import numpy as np

# ─── CLI ─────────────────────────────────────────────────────────────────────

parser = argparse.ArgumentParser(description="BizIntel AI Synthetic Data Generator")
parser.add_argument("--root", type=Path,
                    default=Path(__file__).resolve().parent.parent,
                    help="Project root directory")
parser.add_argument("--seed", type=int, default=42,
                    help="Random seed for reproducibility")
args = parser.parse_args()

ROOT = args.root
SEED = args.seed
rng  = np.random.default_rng(SEED)

RAW_OLIST     = ROOT / "data" / "raw"  / "olist"
RAW_PHARMA    = ROOT / "data" / "raw"  / "pharma"
OUT_OLIST     = ROOT / "data" / "synthetic" / "olist"
OUT_PHARMA    = ROOT / "data" / "synthetic" / "pharma"

OUT_OLIST.mkdir(parents=True, exist_ok=True)
OUT_PHARMA.mkdir(parents=True, exist_ok=True)

MANIFEST = []


def save(df: pd.DataFrame, path: Path, label: str) -> None:
    """Add standard synthetic metadata and save CSV."""
    df = df.copy()
    df["is_synthetic"]     = True
    df["synthetic_seed"]   = SEED
    df["generated_at"]     = str(date.today())
    df.to_csv(path, index=False)
    MANIFEST.append({"file": str(path.relative_to(ROOT)), "rows": len(df), "label": label})
    print(f"  Saved {path.name}: {len(df):,} rows")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 1 — SUPPLIERS (both domains)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[1] Generating suppliers …")

ECOM_SUPPLIER_NAMES = [
    "BrazilTech Supplies Ltda", "São Paulo Wholesale Co", "Rio Merchandise Hub",
    "GadgetMart Brasil", "FashionForward SP", "HomeGoods Nacional",
    "SportsMaster Brasil", "BeautyLine Distribuidora", "TechParts Solutions",
    "MegaShop Logistics", "NordBrasil Trading", "SulPack Importadora",
    "CentroVendas Distribuidora", "Amazonia Traders", "Paulista Commerce Group",
]
PHARMA_SUPPLIER_NAMES = [
    "MedSupply Pharma Dist", "NationalRx Distribuidora", "PharmaBridge Solutions",
    "BioMed Wholesale", "GenericMeds Hub", "HealthLogistics Nacional",
    "PharmaChain Brasil", "RxGlobal Importadora",
]

n_ecom  = len(ECOM_SUPPLIER_NAMES)
n_pharm = len(PHARMA_SUPPLIER_NAMES)

ecom_suppliers = pd.DataFrame({
    "supplier_id":   [f"SUP_EC_{i:03d}" for i in range(1, n_ecom  + 1)],
    "supplier_name": ECOM_SUPPLIER_NAMES,
    "country":       rng.choice(["Brazil","China","USA","Germany","India"], n_ecom),
    "domain":        "ecommerce",
    "avg_lead_days": rng.integers(3, 21, n_ecom),
    "min_lead_days": rng.integers(1,  5, n_ecom),
    "max_lead_days": rng.integers(21, 45, n_ecom),
    "reliability_score": np.round(rng.uniform(0.72, 0.99, n_ecom), 3),
    "payment_terms_days": rng.choice([15, 30, 45, 60], n_ecom),
})

pharma_suppliers = pd.DataFrame({
    "supplier_id":   [f"SUP_PH_{i:03d}" for i in range(1, n_pharm + 1)],
    "supplier_name": PHARMA_SUPPLIER_NAMES,
    "country":       rng.choice(["Brazil","India","Germany","USA"], n_pharm),
    "domain":        "pharma",
    "avg_lead_days": rng.integers(5, 15, n_pharm),
    "min_lead_days": rng.integers(2,  5, n_pharm),
    "max_lead_days": rng.integers(15, 30, n_pharm),
    "reliability_score": np.round(rng.uniform(0.80, 0.99, n_pharm), 3),
    "payment_terms_days": rng.choice([30, 45, 60], n_pharm),
})

save(ecom_suppliers,  OUT_OLIST  / "suppliers.csv",  "ecommerce suppliers")
save(pharma_suppliers, OUT_PHARMA / "suppliers.csv", "pharma suppliers")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 2 — PRODUCT COSTS (Olist)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[2] Generating Olist product costs …")

products_df  = pd.read_csv(RAW_OLIST / "olist_products_dataset.csv", low_memory=False)
items_df     = pd.read_csv(RAW_OLIST / "olist_order_items_dataset.csv", low_memory=False)
cat_trans_df = pd.read_csv(RAW_OLIST / "product_category_name_translation.csv")

cat_map = dict(zip(cat_trans_df["product_category_name"],
                   cat_trans_df["product_category_name_english"]))

products_df["category_en"] = products_df["product_category_name"].map(cat_map)

# Cost ratio by category: luxury/electronics lower margin (cost closer to price)
CATEGORY_COST_RATIO = {
    "computers_accessories":    (0.55, 0.70),
    "electronics":              (0.55, 0.72),
    "telephony":                (0.52, 0.68),
    "watches_gifts":            (0.40, 0.60),
    "cool_stuff":               (0.42, 0.62),
    "health_beauty":            (0.38, 0.55),
    "perfumery":                (0.35, 0.52),
    "toys":                     (0.40, 0.58),
    "sports_leisure":           (0.45, 0.63),
    "furniture_decor":          (0.50, 0.68),
    "home_appliances":          (0.52, 0.70),
    "garden_tools":             (0.45, 0.62),
    "construction_tools_lights":(0.50, 0.68),
    "auto":                     (0.48, 0.65),
    "books_general":            (0.30, 0.48),
    "food_drink":               (0.35, 0.55),
    "fashion_bags_accessories": (0.38, 0.55),
    "fashion_shoes":            (0.40, 0.58),
    "fashion_male_clothing":    (0.38, 0.56),
    "fashion_female_clothing":  (0.38, 0.56),
    "musical_instruments":      (0.48, 0.65),
    "pet_shop":                 (0.42, 0.60),
    "office_furniture":         (0.52, 0.70),
    "stationery":               (0.35, 0.52),
    "arts_and_craftmanship":    (0.38, 0.56),
}
DEFAULT_RATIO = (0.45, 0.65)

# Compute median price per product
med_price = items_df.groupby("product_id")["price"].median()
products_df["median_price"] = products_df["product_id"].map(med_price)

product_costs_rows = []
for _, row in products_df.iterrows():
    pid      = row["product_id"]
    cat_en   = row.get("category_en", "")
    med_p    = row["median_price"] if pd.notna(row["median_price"]) else rng.uniform(20, 150)
    lo, hi   = CATEGORY_COST_RATIO.get(str(cat_en), DEFAULT_RATIO)
    ratio    = float(rng.uniform(lo, hi))
    unit_cost = round(float(med_p * ratio), 2)
    supplier = rng.choice(ecom_suppliers["supplier_id"].values)
    product_costs_rows.append({
        "product_id":     pid,
        "unit_cost_brl":  unit_cost,
        "cost_ratio":     round(ratio, 4),
        "supplier_id":    supplier,
        "effective_from": "2016-01-01",
        "currency":       "BRL",
        "note":           "SIMULATED_COST — not actual company data",
    })

product_costs_df = pd.DataFrame(product_costs_rows)
save(product_costs_df, OUT_OLIST / "product_costs.csv", "olist product costs (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 3 — ORDER ITEM DISCOUNTS (Olist)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[3] Generating Olist order item discounts …")

orders_df = pd.read_csv(RAW_OLIST / "olist_orders_dataset.csv", low_memory=False,
                         parse_dates=["order_purchase_timestamp"])
items_with_orders = items_df.merge(
    orders_df[["order_id", "order_purchase_timestamp"]], on="order_id", how="left"
)

discount_rows = []
for _, row in items_with_orders.iterrows():
    # ~70% of items have 0% discount; rest up to 25%
    r = float(rng.random())
    if r < 0.70:
        disc = 0.0
    elif r < 0.85:
        disc = round(float(rng.uniform(1, 5)), 2)
    elif r < 0.95:
        disc = round(float(rng.uniform(5, 15)), 2)
    else:
        disc = round(float(rng.uniform(15, 25)), 2)
    discount_rows.append({
        "order_id":      row["order_id"],
        "order_item_id": row["order_item_id"],
        "product_id":    row["product_id"],
        "discount_pct":  disc,
        "discount_brl":  round(float(row["price"]) * disc / 100, 2),
        "note":          "SIMULATED_DISCOUNT",
    })

discounts_df = pd.DataFrame(discount_rows)
save(discounts_df, OUT_OLIST / "order_item_discounts.csv", "olist order item discounts (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 4 — INVENTORY (Olist) + INVENTORY MOVEMENTS
# ─────────────────────────────────────────────────────────────────────────────

print("\n[4] Generating Olist inventory snapshots and movements …")

# Use only delivered orders for realistic sales aggregation
delivered_orders = orders_df[orders_df["order_status"] == "delivered"]["order_id"]
delivered_items  = items_df[items_df["order_id"].isin(delivered_orders)].copy()
delivered_items["sale_date"] = delivered_items["order_id"].map(
    orders_df.set_index("order_id")["order_purchase_timestamp"]
).dt.normalize()

# Daily sold quantity per product
daily_sales = (
    delivered_items.groupby(["product_id", "sale_date"])["order_item_id"]
    .count()
    .reset_index()
    .rename(columns={"order_item_id": "units_sold"})
)

# Generate monthly inventory snapshots at product × month level
inventory_rows      = []
movement_rows       = []
pc_map = dict(zip(product_costs_df["product_id"], product_costs_df["unit_cost_brl"]))
supplier_map = dict(zip(product_costs_df["product_id"], product_costs_df["supplier_id"]))

for pid, grp in daily_sales.groupby("product_id"):
    grp = grp.sort_values("sale_date")
    # Set initial stock = ~3× max daily sale to avoid negatives
    max_daily   = float(grp["units_sold"].max())
    stock       = float(rng.integers(int(max_daily * 2), int(max_daily * 5) + 2))
    unit_cost   = float(pc_map.get(pid, 50.0))
    supplier_id = supplier_map.get(pid, ecom_suppliers["supplier_id"].iloc[0])
    lead_days   = int(ecom_suppliers.loc[ecom_suppliers["supplier_id"]==supplier_id, "avg_lead_days"].iloc[0]
                      if supplier_id in ecom_suppliers["supplier_id"].values else 10)

    for _, row in grp.iterrows():
        sold    = float(row["units_sold"])
        opening = stock
        # Reorder if stock falls below reorder point (lead_days × avg_daily + safety)
        avg_daily = float(grp["units_sold"].mean())
        reorder_pt = round(avg_daily * lead_days + avg_daily * 7, 2)
        safety_st  = round(avg_daily * 7, 2)

        # Receive stock if at or below reorder point
        receipt = 0.0
        if opening <= reorder_pt:
            receipt = round(max(avg_daily * (lead_days + 14), sold * 1.5) + float(rng.uniform(0, avg_daily * 3)), 2)

        waste   = 0.0  # e-commerce: no expiry waste
        closing = max(0.0, opening + receipt - sold - waste)

        inventory_rows.append({
            "product_id":     pid,
            "snapshot_date":  str(row["sale_date"].date()),
            "opening_stock":  round(opening, 2),
            "receipts":       round(receipt, 2),
            "units_sold":     round(sold, 2),
            "simulated_waste":round(waste, 2),
            "closing_stock":  round(closing, 2),
            "reorder_point":  round(reorder_pt, 2),
            "safety_stock":   round(safety_st, 2),
            "unit_cost_brl":  unit_cost,
            "inventory_value_brl": round(closing * unit_cost, 2),
            "note":           "SIMULATED_INVENTORY",
        })

        if receipt > 0:
            movement_rows.append({
                "movement_id":   f"{pid}_{row['sale_date'].date()}_IN",
                "product_id":    pid,
                "movement_date": str(row["sale_date"].date()),
                "movement_type": "receipt",
                "quantity":      round(receipt, 2),
                "unit_cost_brl": unit_cost,
                "total_cost_brl":round(receipt * unit_cost, 2),
                "supplier_id":   supplier_id,
                "reference":     "SIMULATED_PO",
            })

        stock = closing

inventory_df = pd.DataFrame(inventory_rows)
movements_df = pd.DataFrame(movement_rows)

# Verify inventory balance constraint
balance_check = np.allclose(
    inventory_df["opening_stock"] + inventory_df["receipts"] - inventory_df["units_sold"] - inventory_df["simulated_waste"],
    inventory_df["closing_stock"],
    atol=0.01
)
assert balance_check, "FAIL: Olist inventory balance equation violated!"
assert (inventory_df["closing_stock"] >= -0.01).all(), "FAIL: Negative closing stock found!"
print(f"  Inventory balance check: PASSED ({len(inventory_df):,} rows)")

save(inventory_df,  OUT_OLIST / "inventory.csv",           "olist inventory (simulated)")
save(movements_df,  OUT_OLIST / "inventory_movements.csv", "olist inventory movements (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 5 — PURCHASE ORDERS (Olist)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[5] Generating Olist purchase orders …")

po_rows = []
po_counter = 1
for row in movement_rows:
    supp_id  = row["supplier_id"]
    lead     = int(ecom_suppliers.loc[ecom_suppliers["supplier_id"]==supp_id, "avg_lead_days"].iloc[0]
                   if supp_id in ecom_suppliers["supplier_id"].values else 10)
    deliv_date = pd.to_datetime(row["movement_date"])
    order_date = deliv_date - timedelta(days=lead)
    # ~90% delivered on time; 10% late by 1–5 days
    delay      = int(rng.choice([0]*9 + [rng.integers(1,6)]))
    actual_del = deliv_date + timedelta(days=delay)
    status     = "delivered" if actual_del <= deliv_date + timedelta(days=2) else "delivered_late"

    po_rows.append({
        "po_id":             f"PO_EC_{po_counter:06d}",
        "product_id":        row["product_id"],
        "supplier_id":       supp_id,
        "domain":            "ecommerce",
        "order_date":        str(order_date.date()),
        "expected_delivery": str(deliv_date.date()),
        "actual_delivery":   str(actual_del.date()),
        "quantity":          round(row["quantity"], 2),
        "unit_cost_brl":     row["unit_cost_brl"],
        "total_cost_brl":    row["total_cost_brl"],
        "status":            status,
        "note":              "SIMULATED_PO",
    })
    po_counter += 1

po_df = pd.DataFrame(po_rows)
save(po_df, OUT_OLIST / "purchase_orders.csv", "olist purchase orders (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 6 — OPERATIONAL COSTS (Olist)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[6] Generating Olist operational costs …")

STATES = ["SP","RJ","MG","RS","PR","SC","BA","PE","CE","DF","GO","ES","MT","MS","PA"]
start_date = date(2016, 9, 1)
end_date   = date(2018, 10, 1)

op_cost_rows = []
current = start_date
while current <= end_date:
    for state in STATES:
        op_cost_rows.append({
            "cost_month":          str(current),
            "state":               state,
            "warehouse_rent_brl":  round(float(rng.uniform(8000, 25000)), 2),
            "warehouse_utilities": round(float(rng.uniform(1200, 4000)), 2),
            "logistics_staff_brl": round(float(rng.uniform(5000, 15000)), 2),
            "packaging_brl":       round(float(rng.uniform(800, 2500)), 2),
            "other_opex_brl":      round(float(rng.uniform(500, 1500)), 2),
            "note":                "SIMULATED_OPEX",
        })
    # Advance by ~1 month
    if current.month == 12:
        current = date(current.year + 1, 1, 1)
    else:
        current = date(current.year, current.month + 1, 1)

op_costs_df = pd.DataFrame(op_cost_rows)
save(op_costs_df, OUT_OLIST / "operational_costs.csv", "olist operational costs (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 7 — BUSINESS TARGETS (Olist)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[7] Generating Olist business targets …")

actual_monthly = None
if orders_df is not None:
    orders_df["ym"] = pd.to_datetime(orders_df["order_purchase_timestamp"]).dt.to_period("M")
    monthly_vol = orders_df[orders_df["order_status"]=="delivered"].groupby("ym").size()
    items_merged = delivered_items.copy()
    items_merged["ym"] = items_merged["sale_date"].dt.to_period("M")
    monthly_gmv = items_merged.groupby("ym")["price"].sum()

target_rows = []
for year in [2017, 2018]:
    for month in range(1, 13):
        try:
            period    = pd.Period(f"{year}-{month:02d}", freq="M")
            base_gmv  = float(monthly_gmv.get(period, 500000))
            base_vol  = float(monthly_vol.get(period, 5000))
        except Exception:
            base_gmv  = 500000
            base_vol  = 5000
        growth = float(rng.uniform(0.03, 0.08))

        for metric, baseline in [("monthly_gmv_brl", base_gmv), ("order_volume", base_vol),
                                   ("avg_review_score", 4.1), ("on_time_delivery_pct", 92.0)]:
            if metric in ("avg_review_score", "on_time_delivery_pct"):
                target_val = round(baseline + float(rng.uniform(-0.1, 0.2)), 2)
            else:
                target_val = round(baseline * (1 + growth), 2)
            target_rows.append({
                "domain":        "ecommerce",
                "target_year":   year,
                "target_month":  month,
                "metric_name":   metric,
                "target_value":  target_val,
                "note":          "SIMULATED_TARGET",
            })

targets_ec_df = pd.DataFrame(target_rows)
save(targets_ec_df, OUT_OLIST / "business_targets.csv", "olist business targets (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 8 — PHARMA PRODUCT PRICING
# ─────────────────────────────────────────────────────────────────────────────

print("\n[8] Generating pharma product pricing …")

ATC_CODES = ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]
ATC_NAMES = {
    "M01AB": "Anti-inflammatory Acetic Acid Derivatives (e.g. Diclofenac)",
    "M01AE": "Anti-inflammatory Propionic Acid Derivatives (e.g. Ibuprofen)",
    "N02BA": "Salicylic Acid Derivatives (e.g. Aspirin)",
    "N02BE": "Anilides (e.g. Paracetamol)",
    "N05B":  "Anxiolytics (e.g. Diazepam)",
    "N05C":  "Hypnotics and Sedatives",
    "R03":   "Drugs for Obstructive Airway Diseases",
    "R06":   "Antihistamines (e.g. Cetirizine)",
}
# Realistic unit costs and prices for demonstration (in EUR, fictional pharmacy)
ATC_COST_PRICE = {
    "M01AB": (0.80, 1.60),
    "M01AE": (0.60, 1.20),
    "N02BA": (0.25, 0.60),
    "N02BE": (0.30, 0.65),
    "N05B":  (0.70, 1.80),
    "N05C":  (0.65, 1.70),
    "R03":   (1.20, 2.80),
    "R06":   (0.50, 1.10),
}

pricing_rows = []
for code in ATC_CODES:
    cost, price = ATC_COST_PRICE[code]
    cost_j  = round(cost  + float(rng.uniform(-0.05, 0.05)), 3)
    price_j = round(price + float(rng.uniform(-0.05, 0.10)), 3)
    pricing_rows.append({
        "atc_code":           code,
        "atc_name":           ATC_NAMES[code],
        "unit_cost_eur":      max(0.01, cost_j),
        "unit_price_eur":     max(cost_j + 0.10, price_j),
        "gross_margin_pct":   round((price_j - cost_j) / max(price_j, 0.01) * 100, 2),
        "currency":           "EUR",
        "note":               "SIMULATED_PRICE — not actual market price",
    })

pricing_df = pd.DataFrame(pricing_rows)
save(pricing_df, OUT_PHARMA / "pharma_product_pricing.csv", "pharma product pricing (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 9 — PHARMA INVENTORY (daily) + MOVEMENTS
# ─────────────────────────────────────────────────────────────────────────────

print("\n[9] Generating pharma daily inventory …")

daily_df = pd.read_csv(RAW_PHARMA / "salesdaily.csv", low_memory=False)
daily_df[daily_df.columns[0]] = pd.to_datetime(daily_df[daily_df.columns[0]])
daily_df = daily_df.rename(columns={daily_df.columns[0]: "sale_date"})

pharma_inv_rows   = []
pharma_move_rows  = []
pharma_po_rows    = []
po_ph_counter     = 1
price_map = dict(zip(pricing_df["atc_code"], pricing_df["unit_cost_eur"]))
pharma_supp_ids   = pharma_suppliers["supplier_id"].values

for code in ATC_CODES:
    if code not in daily_df.columns:
        continue
    series     = daily_df[["sale_date", code]].copy()
    series     = series.sort_values("sale_date")
    avg_daily  = float(series[code].mean())
    std_daily  = float(series[code].std())
    lead_days  = 10
    reorder_pt = round(avg_daily * lead_days + avg_daily * 7, 4)
    safety_st  = round(avg_daily * 7, 4)
    # Initial stock = 3 weeks supply
    stock      = round(avg_daily * 21, 4)
    unit_cost  = float(price_map.get(code, 0.50))
    supplier_id= str(rng.choice(pharma_supp_ids))
    supp_lead  = int(pharma_suppliers.loc[pharma_suppliers["supplier_id"]==supplier_id, "avg_lead_days"].iloc[0]
                     if supplier_id in pharma_suppliers["supplier_id"].values else 10)

    for _, row in series.iterrows():
        sold    = float(row[code])
        opening = stock
        waste   = round(opening * 0.005, 4)   # 0.5% daily expiry waste for pharma

        receipt = 0.0
        if opening <= reorder_pt:
            receipt = round(avg_daily * (supp_lead + 14) + float(rng.uniform(0, avg_daily * 3)), 4)

        closing = max(0.0, opening + receipt - sold - waste)

        pharma_inv_rows.append({
            "atc_code":           code,
            "inventory_date":     str(row["sale_date"].date()),
            "opening_stock":      round(opening, 4),
            "receipts":           round(receipt, 4),
            "observed_sales":     round(sold, 4),
            "simulated_expiry_waste": round(waste, 4),
            "closing_stock":      round(closing, 4),
            "reorder_point":      round(reorder_pt, 4),
            "safety_stock":       round(safety_st, 4),
            "unit_cost_eur":      unit_cost,
            "inventory_value_eur":round(closing * unit_cost, 4),
            "note":               "SIMULATED_INVENTORY",
        })

        if receipt > 0:
            deliv_date = row["sale_date"]
            order_date = deliv_date - timedelta(days=supp_lead)
            delay      = int(rng.choice([0]*9 + [rng.integers(1, 4)]))
            actual_del = deliv_date + timedelta(days=delay)

            pharma_move_rows.append({
                "movement_id":   f"{code}_{row['sale_date'].date()}_IN",
                "atc_code":      code,
                "movement_date": str(row["sale_date"].date()),
                "movement_type": "receipt",
                "quantity":      round(receipt, 4),
                "unit_cost_eur": unit_cost,
                "total_cost_eur":round(receipt * unit_cost, 4),
                "supplier_id":   supplier_id,
                "note":          "SIMULATED",
            })

            pharma_po_rows.append({
                "po_id":             f"PO_PH_{po_ph_counter:06d}",
                "atc_code":          code,
                "supplier_id":       supplier_id,
                "domain":            "pharma",
                "order_date":        str(order_date.date()),
                "expected_delivery": str(deliv_date.date()),
                "actual_delivery":   str(actual_del.date()),
                "quantity":          round(receipt, 4),
                "unit_cost_eur":     unit_cost,
                "total_cost_eur":    round(receipt * unit_cost, 4),
                "status":            "delivered" if delay == 0 else "delivered_late",
                "note":              "SIMULATED_PO",
            })
            po_ph_counter += 1

        stock = closing

pharma_inv_df  = pd.DataFrame(pharma_inv_rows)
pharma_move_df = pd.DataFrame(pharma_move_rows)
pharma_po_df   = pd.DataFrame(pharma_po_rows)

# Verify pharma inventory balance
balance_ok = np.allclose(
    pharma_inv_df["opening_stock"] + pharma_inv_df["receipts"]
    - pharma_inv_df["observed_sales"] - pharma_inv_df["simulated_expiry_waste"],
    pharma_inv_df["closing_stock"],
    atol=0.01
)
assert balance_ok, "FAIL: Pharma inventory balance equation violated!"
assert (pharma_inv_df["closing_stock"] >= -0.01).all(), "FAIL: Negative pharma closing stock!"
print(f"  Pharma inventory balance check: PASSED ({len(pharma_inv_df):,} rows)")

save(pharma_inv_df,   OUT_PHARMA / "inventory.csv",           "pharma inventory (simulated)")
save(pharma_move_df,  OUT_PHARMA / "inventory_movements.csv", "pharma inventory movements (simulated)")
save(pharma_po_df,    OUT_PHARMA / "purchase_orders.csv",     "pharma purchase orders (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 10 — PHARMA PRODUCT BATCHES + EXPIRY RECORDS
# ─────────────────────────────────────────────────────────────────────────────

print("\n[10] Generating pharma product batches …")

batch_rows  = []
expiry_rows = []
batch_id    = 1

for code in ATC_CODES:
    code_inv = pharma_inv_df[pharma_inv_df["atc_code"] == code]
    # Create batches for every receipt event (12–18 month shelf life for pharma)
    receipts_code = pharma_move_df[(pharma_move_df["atc_code"]==code) & (pharma_move_df["movement_type"]=="receipt")]
    for _, receipt_row in receipts_code.iterrows():
        mfg_date    = pd.to_datetime(receipt_row["movement_date"]) - timedelta(days=int(rng.integers(30, 90)))
        shelf_days  = int(rng.integers(365, 547))   # 12–18 months
        expiry_date = mfg_date + timedelta(days=shelf_days)
        qty         = float(receipt_row["quantity"])

        batch_rows.append({
            "batch_id":       f"BATCH_{batch_id:06d}",
            "atc_code":       code,
            "batch_number":   f"BN{code}{batch_id:05d}",
            "receipt_date":   receipt_row["movement_date"],
            "manufacture_date": str(mfg_date.date()),
            "expiry_date":    str(expiry_date.date()),
            "initial_quantity": round(qty, 4),
            "note":           "SIMULATED_BATCH",
        })

        # Flag batches expiring within 60 days of receipt (edge case for expiry risk demo)
        days_to_expiry = (expiry_date - pd.to_datetime(receipt_row["movement_date"])).days
        if days_to_expiry < 180:
            expiry_rows.append({
                "batch_id":        f"BATCH_{batch_id:06d}",
                "atc_code":        code,
                "expiry_date":     str(expiry_date.date()),
                "quantity_at_risk": round(qty * 0.15, 4),
                "value_at_risk_eur": round(qty * 0.15 * float(price_map.get(code, 0.5)), 4),
                "days_to_expiry":  days_to_expiry,
                "risk_level":      "HIGH" if days_to_expiry < 60 else "MEDIUM",
                "note":            "SIMULATED_EXPIRY_RISK",
            })
        batch_id += 1

batches_df = pd.DataFrame(batch_rows)
expiry_df  = pd.DataFrame(expiry_rows)

save(batches_df, OUT_PHARMA / "product_batches.csv",  "pharma product batches (simulated)")
save(expiry_df,  OUT_PHARMA / "expiry_records.csv",   "pharma expiry records (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 11 — PHARMA BUSINESS TARGETS
# ─────────────────────────────────────────────────────────────────────────────

print("\n[11] Generating pharma business targets …")

pharma_monthly_df = pd.read_csv(RAW_PHARMA / "salesmonthly.csv", low_memory=False)
pharma_monthly_df[pharma_monthly_df.columns[0]] = pd.to_datetime(pharma_monthly_df[pharma_monthly_df.columns[0]])
pharma_monthly_df = pharma_monthly_df.rename(columns={pharma_monthly_df.columns[0]: "sale_month"})

pharma_target_rows = []
for _, row in pharma_monthly_df.iterrows():
    year  = row["sale_month"].year
    month = row["sale_month"].month
    for code in ATC_CODES:
        if code in row:
            actual_val = float(row[code])
            growth     = float(rng.uniform(0.02, 0.07))
            pharma_target_rows.append({
                "domain":       "pharma",
                "target_year":  year,
                "target_month": month,
                "atc_code":     code,
                "metric_name":  "monthly_volume_units",
                "target_value": round(actual_val * (1 + growth), 4),
                "note":         "SIMULATED_TARGET",
            })

pharma_targets_df = pd.DataFrame(pharma_target_rows)
save(pharma_targets_df, OUT_PHARMA / "business_targets.csv", "pharma business targets (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# SECTION 12 — PURCHASE RECEIPTS (Olist + Pharma)
# ─────────────────────────────────────────────────────────────────────────────

print("\n[12] Generating purchase receipts …")

# Receipts match purchase orders with actual delivery dates
ec_receipts_rows = []
for _, row in po_df.iterrows():
    ec_receipts_rows.append({
        "receipt_id":       row["po_id"].replace("PO_", "REC_"),
        "po_id":            row["po_id"],
        "product_id":       row["product_id"],
        "supplier_id":      row["supplier_id"],
        "receipt_date":     row["actual_delivery"],
        "quantity_ordered": row["quantity"],
        "quantity_received":round(float(row["quantity"]) * float(rng.uniform(0.95, 1.00)), 2),
        "unit_cost_brl":    row["unit_cost_brl"],
        "total_cost_brl":   row["total_cost_brl"],
        "note":             "SIMULATED_RECEIPT",
    })

ec_receipts_df = pd.DataFrame(ec_receipts_rows)
save(ec_receipts_df, OUT_OLIST / "purchase_receipts.csv", "olist purchase receipts (simulated)")

ph_receipts_rows = []
for _, row in pharma_po_df.iterrows():
    ph_receipts_rows.append({
        "receipt_id":       row["po_id"].replace("PO_", "REC_"),
        "po_id":            row["po_id"],
        "atc_code":         row["atc_code"],
        "supplier_id":      row["supplier_id"],
        "receipt_date":     row["actual_delivery"],
        "quantity_ordered": row["quantity"],
        "quantity_received":round(float(row["quantity"]) * float(rng.uniform(0.96, 1.00)), 4),
        "unit_cost_eur":    row["unit_cost_eur"],
        "total_cost_eur":   row["total_cost_eur"],
        "note":             "SIMULATED_RECEIPT",
    })

ph_receipts_df = pd.DataFrame(ph_receipts_rows)
save(ph_receipts_df, OUT_PHARMA / "purchase_receipts.csv", "pharma purchase receipts (simulated)")


# ─────────────────────────────────────────────────────────────────────────────
# MANIFEST
# ─────────────────────────────────────────────────────────────────────────────

manifest_path = ROOT / "data" / "reports" / "synthetic_data_manifest.json"
manifest_path.parent.mkdir(parents=True, exist_ok=True)
with open(manifest_path, "w", encoding="utf-8") as f:
    json.dump({"seed": SEED, "generated_at": str(date.today()), "files": MANIFEST}, f, indent=2)

print(f"\nManifest saved → {manifest_path}")

print("\n" + "="*60)
print("SYNTHETIC DATA GENERATION SUMMARY")
print("="*60)
total_rows = 0
for entry in MANIFEST:
    print(f"  {entry['file']:<65} {entry['rows']:>8,} rows")
    total_rows += entry["rows"]
print(f"\n  Total synthetic rows generated: {total_rows:,}")
print(f"  Seed: {SEED} (deterministic)")
print("\nAll balance constraints verified. Done.")
