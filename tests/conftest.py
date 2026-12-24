"""
BizIntel AI — Test Configuration
Shared fixtures for all Phase 1 tests.
"""

import pytest
from pathlib import Path
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent

@pytest.fixture(scope="session")
def root():
    return ROOT

@pytest.fixture(scope="session")
def raw_olist():
    return ROOT / "data" / "raw" / "olist"

@pytest.fixture(scope="session")
def raw_pharma():
    return ROOT / "data" / "raw" / "pharma"

@pytest.fixture(scope="session")
def syn_olist():
    return ROOT / "data" / "synthetic" / "olist"

@pytest.fixture(scope="session")
def syn_pharma():
    return ROOT / "data" / "synthetic" / "pharma"

@pytest.fixture(scope="session")
def olist_orders(raw_olist):
    return pd.read_csv(raw_olist / "olist_orders_dataset.csv", low_memory=False)

@pytest.fixture(scope="session")
def olist_items(raw_olist):
    return pd.read_csv(raw_olist / "olist_order_items_dataset.csv", low_memory=False)

@pytest.fixture(scope="session")
def olist_customers(raw_olist):
    return pd.read_csv(raw_olist / "olist_customers_dataset.csv", low_memory=False)

@pytest.fixture(scope="session")
def olist_products(raw_olist):
    return pd.read_csv(raw_olist / "olist_products_dataset.csv", low_memory=False)

@pytest.fixture(scope="session")
def olist_payments(raw_olist):
    return pd.read_csv(raw_olist / "olist_order_payments_dataset.csv", low_memory=False)

@pytest.fixture(scope="session")
def olist_reviews(raw_olist):
    return pd.read_csv(raw_olist / "olist_order_reviews_dataset.csv", low_memory=False)

@pytest.fixture(scope="session")
def pharma_daily(raw_pharma):
    return pd.read_csv(raw_pharma / "salesdaily.csv", low_memory=False)

@pytest.fixture(scope="session")
def pharma_monthly(raw_pharma):
    return pd.read_csv(raw_pharma / "salesmonthly.csv", low_memory=False)

@pytest.fixture(scope="session")
def syn_ec_inventory(syn_olist):
    return pd.read_csv(syn_olist / "inventory.csv", low_memory=False)

@pytest.fixture(scope="session")
def syn_ph_inventory(syn_pharma):
    return pd.read_csv(syn_pharma / "inventory.csv", low_memory=False)

@pytest.fixture(scope="session")
def syn_ec_costs(syn_olist):
    return pd.read_csv(syn_olist / "product_costs.csv", low_memory=False)

@pytest.fixture(scope="session")
def syn_batches(syn_pharma):
    return pd.read_csv(syn_pharma / "product_batches.csv", low_memory=False)
