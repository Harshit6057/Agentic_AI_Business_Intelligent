"""
BizIntel AI — PostgreSQL Data Ingestion Script
Loads all CSV files into the PostgreSQL database.
Handles pivoting, deduplication, type conversion and idempotency.

Usage:
    .venv\Scripts\python.exe scripts\ingest_data.py
    .venv\Scripts\python.exe scripts\ingest_data.py --domain ecommerce
    .venv\Scripts\python.exe scripts\ingest_data.py --domain pharma
    .venv\Scripts\python.exe scripts\ingest_data.py --domain synthetic

Requirements:
    - PostgreSQL running on localhost:5432 (or as configured in .env)
    - Database 'bizintel' already created
    - Schema DDL already applied (run 01_schemas_and_tables.sql first)
    - .env file with POSTGRES_* variables set

Environment variables (from .env):
    POSTGRES_HOST, POSTGRES_PORT, POSTGRES_DB,
    POSTGRES_USER, POSTGRES_PASSWORD
"""

import sys
import os
import argparse
import logging
from pathlib import Path
from datetime import datetime

# ─── Project root on sys.path ──────────────────────────────────────────────
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from dotenv import load_dotenv
load_dotenv(ROOT / ".env")

import pandas as pd
import numpy as np

try:
    from sqlalchemy import create_engine, text
    from sqlalchemy.exc import SQLAlchemyError
    HAS_SQLALCHEMY = True
except ImportError:
    HAS_SQLALCHEMY = False

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)-8s  %(message)s",
    datefmt="%H:%M:%S",
)
log = logging.getLogger("ingest")

ATC_CODES = ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]

RAW_OLIST   = ROOT / "data" / "raw"  / "olist"
RAW_PHARMA  = ROOT / "data" / "raw"  / "pharma"
SYN_OLIST   = ROOT / "data" / "synthetic" / "olist"
SYN_PHARMA  = ROOT / "data" / "synthetic" / "pharma"


# ─── Database connection ───────────────────────────────────────────────────

def get_engine():
    if not HAS_SQLALCHEMY:
        raise RuntimeError("sqlalchemy not installed")
    host     = os.getenv("POSTGRES_HOST",     "localhost")
    port     = os.getenv("POSTGRES_PORT",     "5432")
    db       = os.getenv("POSTGRES_DB",       "bizintel")
    user     = os.getenv("POSTGRES_USER",     "bizintel_app")
    password = os.getenv("POSTGRES_PASSWORD", "")
    url = f"postgresql+psycopg://{user}:{password}@{host}:{port}/{db}"
    return create_engine(url, echo=False)


def test_connection(engine) -> bool:
    try:
        with engine.connect() as conn:
            conn.execute(text("SELECT 1"))
        log.info("Database connection: OK")
        return True
    except Exception as e:
        log.error(f"Database connection failed: {e}")
        return False


# ─── Generic loader ────────────────────────────────────────────────────────

def load_table(engine, df: pd.DataFrame, schema: str, table: str,
               if_exists: str = "append", chunksize: int = 10_000) -> int:
    """
    Load a DataFrame into PostgreSQL.
    Returns row count inserted.
    """
    # Remove any pandas-generated index columns
    df = df.reset_index(drop=True)
    before = _count_rows(engine, schema, table)
    df.to_sql(table, engine, schema=schema, if_exists=if_exists,
              index=False, chunksize=chunksize, method="multi")
    after = _count_rows(engine, schema, table)
    inserted = after - before
    return inserted


def _count_rows(engine, schema: str, table: str) -> int:
    try:
        with engine.connect() as conn:
            result = conn.execute(text(f'SELECT COUNT(*) FROM "{schema}"."{table}"'))
            return result.scalar()
    except Exception:
        return 0


def _table_empty(engine, schema: str, table: str) -> bool:
    return _count_rows(engine, schema, table) == 0


# ─── Olist ingestion ───────────────────────────────────────────────────────

def ingest_olist(engine):
    log.info("=== Ingesting Olist E-Commerce Data ===")

    # Customers
    if _table_empty(engine, "ecommerce", "customers"):
        df = pd.read_csv(RAW_OLIST / "olist_customers_dataset.csv", low_memory=False)
        df = df.rename(columns={
            "customer_zip_code_prefix": "zip_code_prefix",
            "customer_city": "city",
            "customer_state": "state",
        })
        n = load_table(engine, df, "ecommerce", "customers")
        log.info(f"  customers: {n:,} rows inserted")
    else:
        log.info("  customers: already loaded, skipping")

    # Sellers
    if _table_empty(engine, "ecommerce", "sellers"):
        df = pd.read_csv(RAW_OLIST / "olist_sellers_dataset.csv", low_memory=False)
        df = df.rename(columns={
            "seller_zip_code_prefix": "zip_code_prefix",
            "seller_city": "city",
            "seller_state": "state",
        })
        n = load_table(engine, df, "ecommerce", "sellers")
        log.info(f"  sellers: {n:,} rows inserted")
    else:
        log.info("  sellers: already loaded, skipping")

    # Products (with English category translation)
    if _table_empty(engine, "ecommerce", "products"):
        products = pd.read_csv(RAW_OLIST / "olist_products_dataset.csv", low_memory=False)
        cat_trans = pd.read_csv(RAW_OLIST / "product_category_name_translation.csv")
        cat_map = dict(zip(cat_trans["product_category_name"],
                           cat_trans["product_category_name_english"]))
        products["product_category_name_en"] = products["product_category_name"].map(cat_map)
        products = products.rename(columns={
            "product_name_lenght":        "product_name_length",
            "product_description_lenght": "product_description_length",
        })
        n = load_table(engine, products, "ecommerce", "products")
        log.info(f"  products: {n:,} rows inserted")
    else:
        log.info("  products: already loaded, skipping")

    # Geolocations (deduplicate)
    if _table_empty(engine, "ecommerce", "geolocations"):
        df = pd.read_csv(RAW_OLIST / "olist_geolocation_dataset.csv", low_memory=False)
        df = df.rename(columns={
            "geolocation_zip_code_prefix": "zip_code_prefix",
            "geolocation_lat":  "lat",
            "geolocation_lng":  "lng",
            "geolocation_city": "city",
            "geolocation_state":"state",
        })
        df = df.drop_duplicates(subset=["zip_code_prefix"], keep="first")
        n = load_table(engine, df, "ecommerce", "geolocations")
        log.info(f"  geolocations: {n:,} rows inserted (deduplicated)")
    else:
        log.info("  geolocations: already loaded, skipping")

    # Orders
    if _table_empty(engine, "ecommerce", "orders"):
        df = pd.read_csv(RAW_OLIST / "olist_orders_dataset.csv", low_memory=False,
                         parse_dates=["order_purchase_timestamp", "order_approved_at",
                                      "order_delivered_carrier_date",
                                      "order_delivered_customer_date",
                                      "order_estimated_delivery_date"])
        n = load_table(engine, df, "ecommerce", "orders")
        log.info(f"  orders: {n:,} rows inserted")
    else:
        log.info("  orders: already loaded, skipping")

    # Order items
    if _table_empty(engine, "ecommerce", "order_items"):
        df = pd.read_csv(RAW_OLIST / "olist_order_items_dataset.csv", low_memory=False)
        n = load_table(engine, df, "ecommerce", "order_items")
        log.info(f"  order_items: {n:,} rows inserted")
    else:
        log.info("  order_items: already loaded, skipping")

    # Payments
    if _table_empty(engine, "ecommerce", "order_payments"):
        df = pd.read_csv(RAW_OLIST / "olist_order_payments_dataset.csv", low_memory=False)
        n = load_table(engine, df, "ecommerce", "order_payments")
        log.info(f"  order_payments: {n:,} rows inserted")
    else:
        log.info("  order_payments: already loaded, skipping")

    # Reviews (deduplicate on review_id)
    if _table_empty(engine, "ecommerce", "order_reviews"):
        df = pd.read_csv(RAW_OLIST / "olist_order_reviews_dataset.csv", low_memory=False)
        before = len(df)
        df = df.drop_duplicates(subset=["review_id"], keep="first")
        after = len(df)
        log.info(f"  Reviews: removed {before - after} duplicate review_ids (Kaggle source issue)")
        n = load_table(engine, df, "ecommerce", "order_reviews")
        log.info(f"  order_reviews: {n:,} rows inserted")
    else:
        log.info("  order_reviews: already loaded, skipping")


# ─── Pharma ingestion ──────────────────────────────────────────────────────

def ingest_pharma(engine):
    log.info("=== Ingesting Pharma Sales Data ===")

    def _pivot_pharma(path: Path, date_col_idx: int = 0,
                       extra_cols: list = None) -> pd.DataFrame:
        """Pivot wide pharma CSV (one col per ATC) to long format."""
        df = pd.read_csv(path, low_memory=False)
        date_col = df.columns[date_col_idx]
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        value_cols = [c for c in ATC_CODES if c in df.columns]
        long = df.melt(id_vars=[date_col] + (extra_cols or []),
                        value_vars=value_cols,
                        var_name="atc_code",
                        value_name="quantity_sold")
        long = long.dropna(subset=["quantity_sold"])
        long["quantity_sold"] = pd.to_numeric(long["quantity_sold"], errors="coerce")
        return long, date_col

    # Daily sales
    if _table_empty(engine, "pharma", "daily_sales"):
        long, date_col = _pivot_pharma(RAW_PHARMA / "salesdaily.csv")
        long = long.rename(columns={date_col: "sale_date"})
        long["sale_date"] = long["sale_date"].dt.date
        long["year"]  = pd.to_datetime(long["sale_date"]).dt.year.astype("Int16")
        long["month"] = pd.to_datetime(long["sale_date"]).dt.month.astype("Int16")
        # Try to get weekday_name from source
        raw = pd.read_csv(RAW_PHARMA / "salesdaily.csv")
        date_raw = raw.columns[0]
        raw[date_raw] = pd.to_datetime(raw[date_raw])
        wday_map = dict(zip(raw[date_raw].dt.date, raw.get("Weekday Name", pd.Series())))
        long["weekday_name"] = long["sale_date"].map(wday_map).fillna(
            pd.to_datetime(long["sale_date"]).dt.day_name()
        )
        n = load_table(engine, long[["sale_date","atc_code","quantity_sold",
                                      "year","month","weekday_name"]],
                        "pharma", "daily_sales")
        log.info(f"  daily_sales: {n:,} rows inserted")
    else:
        log.info("  daily_sales: already loaded, skipping")

    # Monthly sales
    if _table_empty(engine, "pharma", "monthly_sales"):
        long, date_col = _pivot_pharma(RAW_PHARMA / "salesmonthly.csv")
        long = long.rename(columns={date_col: "sale_month"})
        long["sale_month"] = pd.to_datetime(long["sale_month"]).dt.to_period("M").dt.to_timestamp()
        long["sale_month"] = long["sale_month"].dt.date
        n = load_table(engine, long[["sale_month","atc_code","quantity_sold"]],
                        "pharma", "monthly_sales")
        log.info(f"  monthly_sales: {n:,} rows inserted")
    else:
        log.info("  monthly_sales: already loaded, skipping")

    # Weekly sales
    if _table_empty(engine, "pharma", "weekly_sales"):
        long, date_col = _pivot_pharma(RAW_PHARMA / "salesweekly.csv")
        long = long.rename(columns={date_col: "week_start_date"})
        long["week_start_date"] = pd.to_datetime(long["week_start_date"]).dt.date
        n = load_table(engine, long[["week_start_date","atc_code","quantity_sold"]],
                        "pharma", "weekly_sales")
        log.info(f"  weekly_sales: {n:,} rows inserted")
    else:
        log.info("  weekly_sales: already loaded, skipping")

    # Hourly sales
    if _table_empty(engine, "pharma", "hourly_sales"):
        df = pd.read_csv(RAW_PHARMA / "saleshourly.csv", low_memory=False)
        date_col = df.columns[0]
        df[date_col] = pd.to_datetime(df[date_col], errors="coerce")
        long = df.melt(id_vars=[date_col], value_vars=ATC_CODES,
                        var_name="atc_code", value_name="quantity_sold")
        long = long.rename(columns={date_col: "sale_datetime"})
        long = long.dropna(subset=["quantity_sold"])
        long["year"]  = long["sale_datetime"].dt.year.astype("Int16")
        long["month"] = long["sale_datetime"].dt.month.astype("Int16")
        long["hour"]  = long["sale_datetime"].dt.hour.astype("Int16")
        n = load_table(engine, long[["sale_datetime","atc_code","quantity_sold",
                                      "year","month","hour"]],
                        "pharma", "hourly_sales")
        log.info(f"  hourly_sales: {n:,} rows inserted")
    else:
        log.info("  hourly_sales: already loaded, skipping")


# ─── Synthetic data ingestion ──────────────────────────────────────────────

def ingest_synthetic(engine):
    log.info("=== Ingesting Synthetic Data ===")

    def _load_syn(path: Path, schema: str, table: str,
                  col_rename: dict = None, drop_cols: list = None):
        if not _table_empty(engine, schema, table):
            log.info(f"  {table}: already loaded, skipping")
            return
        df = pd.read_csv(path, low_memory=False)
        if col_rename:
            df = df.rename(columns=col_rename)
        if drop_cols:
            df = df.drop(columns=[c for c in drop_cols if c in df.columns])
        n = load_table(engine, df, schema, table)
        log.info(f"  {table}: {n:,} rows inserted")

    # Suppliers (both domains)
    if _table_empty(engine, "synthetic", "suppliers"):
        olist_s  = pd.read_csv(SYN_OLIST  / "suppliers.csv", low_memory=False)
        pharma_s = pd.read_csv(SYN_PHARMA / "suppliers.csv", low_memory=False)
        all_s = pd.concat([olist_s, pharma_s], ignore_index=True)
        n = load_table(engine, all_s, "synthetic", "suppliers")
        log.info(f"  suppliers: {n:,} rows inserted (olist+pharma)")
    else:
        log.info("  suppliers: already loaded, skipping")

    _load_syn(SYN_OLIST / "product_costs.csv", "synthetic", "product_costs",
              col_rename={"unit_cost_brl": "unit_cost_brl"})
    _load_syn(SYN_OLIST / "order_item_discounts.csv", "synthetic", "order_item_discounts")

    _load_syn(SYN_OLIST / "inventory.csv", "synthetic", "inventory_snapshots",
              col_rename={"simulated_waste": "simulated_waste"})

    # Purchase orders: both domains
    if _table_empty(engine, "synthetic", "purchase_orders"):
        ec_po  = pd.read_csv(SYN_OLIST  / "purchase_orders.csv", low_memory=False)
        ph_po  = pd.read_csv(SYN_PHARMA / "purchase_orders.csv", low_memory=False)
        # Harmonize columns
        ec_po = ec_po.rename(columns={"unit_cost_brl": "unit_cost", "total_cost_brl": "total_cost"})
        ph_po = ph_po.rename(columns={"unit_cost_eur": "unit_cost", "total_cost_eur": "total_cost",
                                       "atc_code": "product_id"})
        all_po = pd.concat([ec_po, ph_po], ignore_index=True)
        n = load_table(engine, all_po, "synthetic", "purchase_orders")
        log.info(f"  purchase_orders: {n:,} rows inserted")
    else:
        log.info("  purchase_orders: already loaded, skipping")

    _load_syn(SYN_PHARMA / "pharma_product_pricing.csv",
              "synthetic", "pharma_product_pricing")
    _load_syn(SYN_PHARMA / "inventory.csv", "synthetic", "pharma_inventory")
    _load_syn(SYN_PHARMA / "product_batches.csv", "synthetic", "pharma_batches")

    # Business targets
    if _table_empty(engine, "synthetic", "business_targets"):
        ec_t  = pd.read_csv(SYN_OLIST  / "business_targets.csv", low_memory=False)
        ph_t  = pd.read_csv(SYN_PHARMA / "business_targets.csv", low_memory=False)
        all_t = pd.concat([ec_t, ph_t], ignore_index=True)
        n = load_table(engine, all_t, "synthetic", "business_targets")
        log.info(f"  business_targets: {n:,} rows inserted")
    else:
        log.info("  business_targets: already loaded, skipping")

    _load_syn(SYN_OLIST / "operational_costs.csv", "synthetic", "operational_costs")


# ─── Main ──────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="BizIntel AI — Data Ingestion")
    parser.add_argument("--domain", choices=["ecommerce","pharma","synthetic","all"],
                        default="all", help="Which domain to ingest")
    parser.add_argument("--check-only", action="store_true",
                        help="Only test DB connection and report table row counts")
    args = parser.parse_args()

    if not HAS_SQLALCHEMY:
        log.error("sqlalchemy not installed. Install with: pip install sqlalchemy psycopg[binary]")
        sys.exit(1)

    try:
        engine = get_engine()
    except Exception as e:
        log.error(f"Could not create engine: {e}")
        sys.exit(1)

    if not test_connection(engine):
        log.error("Cannot connect to PostgreSQL. Check .env configuration.")
        log.error("If PostgreSQL is not installed, see docs/deployment_guide.md")
        sys.exit(1)

    if args.check_only:
        schemas = {
            "ecommerce": ["customers","orders","order_items","order_payments","order_reviews","products","sellers"],
            "pharma":    ["drug_categories","daily_sales","monthly_sales","weekly_sales","hourly_sales"],
            "synthetic": ["suppliers","product_costs","inventory_snapshots","purchase_orders",
                          "pharma_inventory","pharma_batches","pharma_product_pricing"],
        }
        for schema, tables in schemas.items():
            for table in tables:
                n = _count_rows(engine, schema, table)
                log.info(f"  {schema}.{table}: {n:,} rows")
        return

    start = datetime.now()
    if args.domain in ("ecommerce", "all"):
        ingest_olist(engine)
    if args.domain in ("pharma", "all"):
        ingest_pharma(engine)
    if args.domain in ("synthetic", "all"):
        ingest_synthetic(engine)

    elapsed = (datetime.now() - start).total_seconds()
    log.info(f"=== Ingestion complete in {elapsed:.1f}s ===")


if __name__ == "__main__":
    main()
