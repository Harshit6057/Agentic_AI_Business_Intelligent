"""
BizIntel AI — Phase 1 Data Engineering Tests
Tests all data engineering deliverables:
- Dataset loading
- Schema validation
- Data quality
- Foreign key integrity
- Synthetic data correctness
- Inventory balance equations
- Reproducibility
- Workspace separation
"""

import json
from pathlib import Path
from datetime import date

import pandas as pd
import numpy as np
import pytest

ROOT = Path(__file__).resolve().parent.parent


# ─────────────────────────────────────────────────────────────────────────────
# T1: Dataset Loading — correct row counts
# ─────────────────────────────────────────────────────────────────────────────

class TestDatasetLoading:
    """All raw and synthetic CSV files load with correct row counts."""

    RAW_OLIST  = ROOT / "data" / "raw" / "olist"
    RAW_PHARMA = ROOT / "data" / "raw" / "pharma"
    SYN_OLIST  = ROOT / "data" / "synthetic" / "olist"
    SYN_PHARMA = ROOT / "data" / "synthetic" / "pharma"

    def test_olist_customers_rows(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_customers_dataset.csv", low_memory=False)
        assert len(df) == 99441, f"Expected 99441, got {len(df)}"

    def test_olist_orders_rows(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_orders_dataset.csv", low_memory=False)
        assert len(df) == 99441

    def test_olist_order_items_rows(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_items_dataset.csv", low_memory=False)
        assert len(df) == 112650

    def test_olist_order_payments_rows(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_payments_dataset.csv", low_memory=False)
        assert len(df) == 103886

    def test_olist_products_rows(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_products_dataset.csv", low_memory=False)
        assert len(df) == 32951

    def test_olist_sellers_rows(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_sellers_dataset.csv", low_memory=False)
        assert len(df) == 3095

    def test_pharma_daily_rows(self):
        df = pd.read_csv(self.RAW_PHARMA / "salesdaily.csv", low_memory=False)
        assert len(df) == 2106

    def test_pharma_monthly_rows(self):
        df = pd.read_csv(self.RAW_PHARMA / "salesmonthly.csv", low_memory=False)
        assert len(df) == 70

    def test_synthetic_olist_inventory_rows(self):
        df = pd.read_csv(self.SYN_OLIST / "inventory.csv", low_memory=False)
        assert len(df) == 92587

    def test_synthetic_pharma_inventory_rows(self):
        df = pd.read_csv(self.SYN_PHARMA / "inventory.csv", low_memory=False)
        assert len(df) == 16848

    def test_synthetic_product_costs_rows(self):
        df = pd.read_csv(self.SYN_OLIST / "product_costs.csv", low_memory=False)
        assert len(df) == 32951

    def test_synthetic_suppliers_olist_rows(self):
        df = pd.read_csv(self.SYN_OLIST / "suppliers.csv", low_memory=False)
        assert len(df) == 15

    def test_synthetic_suppliers_pharma_rows(self):
        df = pd.read_csv(self.SYN_PHARMA / "suppliers.csv", low_memory=False)
        assert len(df) == 8

    def test_synthetic_pricing_rows(self):
        df = pd.read_csv(self.SYN_PHARMA / "pharma_product_pricing.csv", low_memory=False)
        assert len(df) == 8   # One row per ATC code


# ─────────────────────────────────────────────────────────────────────────────
# T2: Schema Validation — expected columns present
# ─────────────────────────────────────────────────────────────────────────────

class TestSchemaValidation:

    RAW_OLIST  = ROOT / "data" / "raw" / "olist"
    RAW_PHARMA = ROOT / "data" / "raw" / "pharma"

    def test_customers_schema(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_customers_dataset.csv", low_memory=False)
        expected = {"customer_id","customer_unique_id","customer_zip_code_prefix","customer_city","customer_state"}
        assert expected.issubset(set(df.columns)), f"Missing: {expected - set(df.columns)}"

    def test_orders_schema(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_orders_dataset.csv", low_memory=False)
        expected = {"order_id","customer_id","order_status","order_purchase_timestamp",
                    "order_approved_at","order_delivered_carrier_date",
                    "order_delivered_customer_date","order_estimated_delivery_date"}
        assert expected.issubset(set(df.columns))

    def test_order_items_schema(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_items_dataset.csv", low_memory=False)
        expected = {"order_id","order_item_id","product_id","seller_id","shipping_limit_date","price","freight_value"}
        assert expected.issubset(set(df.columns))

    def test_pharma_daily_schema(self):
        df = pd.read_csv(self.RAW_PHARMA / "salesdaily.csv", low_memory=False)
        expected = {"datum","M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"}
        assert expected.issubset(set(df.columns))

    def test_pharma_all_atc_codes_present(self):
        df = pd.read_csv(self.RAW_PHARMA / "salesdaily.csv", low_memory=False)
        for code in ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]:
            assert code in df.columns, f"Missing ATC column: {code}"


# ─────────────────────────────────────────────────────────────────────────────
# T3: Duplicate Detection
# ─────────────────────────────────────────────────────────────────────────────

class TestDuplicateDetection:

    RAW_OLIST = ROOT / "data" / "raw" / "olist"

    def test_customers_no_duplicate_pk(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_customers_dataset.csv", low_memory=False)
        assert df.duplicated(subset=["customer_id"]).sum() == 0

    def test_orders_no_duplicate_pk(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_orders_dataset.csv", low_memory=False)
        assert df.duplicated(subset=["order_id"]).sum() == 0

    def test_order_items_no_duplicate_pk(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_items_dataset.csv", low_memory=False)
        assert df.duplicated(subset=["order_id","order_item_id"]).sum() == 0

    def test_payments_no_duplicate_pk(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_payments_dataset.csv", low_memory=False)
        assert df.duplicated(subset=["order_id","payment_sequential"]).sum() == 0

    def test_products_no_duplicate_pk(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_products_dataset.csv", low_memory=False)
        assert df.duplicated(subset=["product_id"]).sum() == 0

    def test_sellers_no_duplicate_pk(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_sellers_dataset.csv", low_memory=False)
        assert df.duplicated(subset=["seller_id"]).sum() == 0

    def test_reviews_known_duplicate_documented(self):
        """
        The Olist order_reviews dataset has 814 duplicate review_id values.
        This is a known upstream data quality issue in the Kaggle source.
        The test verifies the documented count (not zero) so we know we're
        looking at the same dataset version.
        """
        df = pd.read_csv(self.RAW_OLIST / "olist_order_reviews_dataset.csv", low_memory=False)
        dup_count = int(df.duplicated(subset=["review_id"]).sum())
        assert dup_count == 814, (
            f"Expected 814 duplicate review_ids (known Kaggle data issue), got {dup_count}. "
            "If 0, the dataset has been deduplicated already. "
            "If different, the dataset version has changed."
        )


# ─────────────────────────────────────────────────────────────────────────────
# T4: Foreign Key Relationships
# ─────────────────────────────────────────────────────────────────────────────

class TestForeignKeyRelationships:

    RAW_OLIST = ROOT / "data" / "raw" / "olist"

    def _load(self, name):
        return pd.read_csv(self.RAW_OLIST / name, low_memory=False)

    def test_orders_customers_fk(self):
        orders    = self._load("olist_orders_dataset.csv")
        customers = self._load("olist_customers_dataset.csv")
        orphans = set(orders["customer_id"]) - set(customers["customer_id"])
        assert len(orphans) == 0, f"{len(orphans)} order customer_ids not in customers"

    def test_items_orders_fk(self):
        items  = self._load("olist_order_items_dataset.csv")
        orders = self._load("olist_orders_dataset.csv")
        orphans = set(items["order_id"]) - set(orders["order_id"])
        assert len(orphans) == 0

    def test_items_products_fk(self):
        items    = self._load("olist_order_items_dataset.csv")
        products = self._load("olist_products_dataset.csv")
        orphans  = set(items["product_id"]) - set(products["product_id"])
        assert len(orphans) == 0

    def test_items_sellers_fk(self):
        items   = self._load("olist_order_items_dataset.csv")
        sellers = self._load("olist_sellers_dataset.csv")
        orphans = set(items["seller_id"]) - set(sellers["seller_id"])
        assert len(orphans) == 0

    def test_payments_orders_fk(self):
        payments = self._load("olist_order_payments_dataset.csv")
        orders   = self._load("olist_orders_dataset.csv")
        orphans  = set(payments["order_id"]) - set(orders["order_id"])
        assert len(orphans) == 0

    def test_reviews_orders_fk(self):
        reviews = self._load("olist_order_reviews_dataset.csv")
        orders  = self._load("olist_orders_dataset.csv")
        orphans = set(reviews["order_id"]) - set(orders["order_id"])
        assert len(orphans) == 0


# ─────────────────────────────────────────────────────────────────────────────
# T5: Inventory Balance Equations
# ─────────────────────────────────────────────────────────────────────────────

class TestInventoryBalance:

    SYN_OLIST  = ROOT / "data" / "synthetic" / "olist"
    SYN_PHARMA = ROOT / "data" / "synthetic" / "pharma"

    def test_olist_inventory_balance(self):
        df = pd.read_csv(self.SYN_OLIST / "inventory.csv", low_memory=False)
        expected = df["opening_stock"] + df["receipts"] - df["units_sold"] - df["simulated_waste"]
        assert np.allclose(expected.values, df["closing_stock"].values, atol=0.01), \
            "Olist inventory balance violated: closing != opening + receipts - sold - waste"

    def test_olist_no_negative_stock(self):
        df = pd.read_csv(self.SYN_OLIST / "inventory.csv", low_memory=False)
        assert (df["closing_stock"] >= -0.01).all(), \
            f"Negative closing stock found: min={df['closing_stock'].min()}"

    def test_pharma_inventory_balance(self):
        df = pd.read_csv(self.SYN_PHARMA / "inventory.csv", low_memory=False)
        expected = df["opening_stock"] + df["receipts"] - df["observed_sales"] - df["simulated_expiry_waste"]
        assert np.allclose(expected.values, df["closing_stock"].values, atol=0.01), \
            "Pharma inventory balance violated"

    def test_pharma_no_negative_stock(self):
        df = pd.read_csv(self.SYN_PHARMA / "inventory.csv", low_memory=False)
        assert (df["closing_stock"] >= -0.01).all()

    def test_olist_inventory_value_non_negative(self):
        df = pd.read_csv(self.SYN_OLIST / "inventory.csv", low_memory=False)
        assert (pd.to_numeric(df["inventory_value_brl"], errors="coerce") >= 0).all()

    def test_pharma_inventory_value_non_negative(self):
        df = pd.read_csv(self.SYN_PHARMA / "inventory.csv", low_memory=False)
        assert (pd.to_numeric(df["inventory_value_eur"], errors="coerce") >= 0).all()


# ─────────────────────────────────────────────────────────────────────────────
# T6: Synthetic Data Reproducibility
# ─────────────────────────────────────────────────────────────────────────────

class TestSyntheticReproducibility:
    """Verify that the manifest reflects exactly what was generated with seed=42."""

    MANIFEST = ROOT / "data" / "reports" / "synthetic_data_manifest.json"

    def test_manifest_exists(self):
        assert self.MANIFEST.exists(), "Synthetic data manifest not found"

    def test_manifest_seed_is_42(self):
        with open(self.MANIFEST) as f:
            m = json.load(f)
        assert m["seed"] == 42

    def test_manifest_olist_inventory_count(self):
        with open(self.MANIFEST) as f:
            m = json.load(f)
        counts = {Path(e["file"]).name: e["rows"] for e in m["files"]
                  if "synthetic/olist" in e["file"].replace("\\","/")}
        assert counts.get("inventory.csv") == 92587

    def test_manifest_pharma_inventory_count(self):
        with open(self.MANIFEST) as f:
            m = json.load(f)
        counts = {Path(e["file"]).name: e["rows"] for e in m["files"]
                  if "synthetic/pharma" in e["file"].replace("\\","/")}
        assert counts.get("inventory.csv") == 16848


# ─────────────────────────────────────────────────────────────────────────────
# T7: Purchase Order Consistency
# ─────────────────────────────────────────────────────────────────────────────

class TestPurchaseOrderConsistency:

    SYN_OLIST  = ROOT / "data" / "synthetic" / "olist"
    SYN_PHARMA = ROOT / "data" / "synthetic" / "pharma"

    def test_olist_po_actual_delivery_after_order_date(self):
        po = pd.read_csv(self.SYN_OLIST / "purchase_orders.csv", low_memory=False)
        order_dates  = pd.to_datetime(po["order_date"],       errors="coerce")
        actual_dates = pd.to_datetime(po["actual_delivery"],  errors="coerce")
        assert (actual_dates >= order_dates).all(), \
            "Some Olist POs have actual_delivery < order_date"

    def test_pharma_po_actual_delivery_after_order_date(self):
        po = pd.read_csv(self.SYN_PHARMA / "purchase_orders.csv", low_memory=False)
        order_dates  = pd.to_datetime(po["order_date"],      errors="coerce")
        actual_dates = pd.to_datetime(po["actual_delivery"], errors="coerce")
        assert (actual_dates >= order_dates).all()

    def test_olist_po_total_cost_non_negative(self):
        po = pd.read_csv(self.SYN_OLIST / "purchase_orders.csv", low_memory=False)
        assert (pd.to_numeric(po["total_cost_brl"], errors="coerce") >= 0).all()

    def test_pharma_po_domain_field(self):
        po = pd.read_csv(self.SYN_PHARMA / "purchase_orders.csv", low_memory=False)
        assert (po["domain"] == "pharma").all()

    def test_olist_po_domain_field(self):
        po = pd.read_csv(self.SYN_OLIST / "purchase_orders.csv", low_memory=False)
        assert (po["domain"] == "ecommerce").all()


# ─────────────────────────────────────────────────────────────────────────────
# T8: Batch Expiry Consistency
# ─────────────────────────────────────────────────────────────────────────────

class TestBatchExpiry:

    SYN_PHARMA = ROOT / "data" / "synthetic" / "pharma"

    def test_expiry_after_manufacture(self):
        df  = pd.read_csv(self.SYN_PHARMA / "product_batches.csv", low_memory=False)
        mfg = pd.to_datetime(df["manufacture_date"], errors="coerce")
        exp = pd.to_datetime(df["expiry_date"],       errors="coerce")
        assert (exp > mfg).all(), "Some batches have expiry_date <= manufacture_date"

    def test_shelf_life_range(self):
        df  = pd.read_csv(self.SYN_PHARMA / "product_batches.csv", low_memory=False)
        mfg = pd.to_datetime(df["manufacture_date"], errors="coerce")
        exp = pd.to_datetime(df["expiry_date"],       errors="coerce")
        shelf_days = (exp - mfg).dt.days
        assert (shelf_days >= 180).all(), f"Min shelf life {shelf_days.min()} < 180 days"
        assert (shelf_days <= 730).all(), f"Max shelf life {shelf_days.max()} > 730 days"

    def test_batches_cover_all_atc_codes(self):
        df = pd.read_csv(self.SYN_PHARMA / "product_batches.csv", low_memory=False)
        expected_codes = {"M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"}
        actual_codes   = set(df["atc_code"].unique())
        assert expected_codes == actual_codes, \
            f"Missing ATC codes in batches: {expected_codes - actual_codes}"


# ─────────────────────────────────────────────────────────────────────────────
# T9: Workspace Separation
# ─────────────────────────────────────────────────────────────────────────────

class TestWorkspaceSeparation:

    SYN_OLIST  = ROOT / "data" / "synthetic" / "olist"
    SYN_PHARMA = ROOT / "data" / "synthetic" / "pharma"

    def test_no_supplier_id_overlap(self):
        ec_supp = set(pd.read_csv(self.SYN_OLIST  / "suppliers.csv")["supplier_id"])
        ph_supp = set(pd.read_csv(self.SYN_PHARMA / "suppliers.csv")["supplier_id"])
        assert len(ec_supp & ph_supp) == 0, \
            f"Supplier IDs overlap between domains: {ec_supp & ph_supp}"

    def test_olist_domain_label(self):
        df = pd.read_csv(self.SYN_OLIST / "suppliers.csv")
        assert (df["domain"] == "ecommerce").all()

    def test_pharma_domain_label(self):
        df = pd.read_csv(self.SYN_PHARMA / "suppliers.csv")
        assert (df["domain"] == "pharma").all()

    def test_synthetic_flag_set(self):
        for path in [self.SYN_OLIST / "product_costs.csv",
                     self.SYN_PHARMA / "pharma_product_pricing.csv"]:
            df = pd.read_csv(path, low_memory=False)
            assert "is_synthetic" in df.columns
            assert df["is_synthetic"].all(), f"{path.name}: is_synthetic not True for all rows"


# ─────────────────────────────────────────────────────────────────────────────
# T10: Business Documents
# ─────────────────────────────────────────────────────────────────────────────

class TestBusinessDocuments:

    DOCS_DIR = ROOT / "data" / "documents"

    EXPECTED_DOCS = [
        "INV-POL-001_inventory_management_policy.md",
        "PROC-POL-002_procurement_policy.md",
        "SUPP-POL-003_supplier_evaluation_policy.md",
        "PHARM-POL-004_pharma_expiry_management_policy.md",
        "PRICE-POL-005_pricing_and_discount_policy.md",
        "CRM-STRAT-006_customer_retention_strategy.md",
        "KPI-DICT-007_business_kpi_dictionary.md",
        "OPS-SOP-008_operational_standard_operating_procedures.md",
        "DECISION-GUIDE-009_business_decision_support_guidelines.md",
        "GOV-POL-010_data_governance_policy.md",
    ]

    def test_all_documents_exist(self):
        for doc in self.EXPECTED_DOCS:
            path = self.DOCS_DIR / doc
            assert path.exists(), f"Missing business document: {doc}"

    def test_all_documents_non_empty(self):
        for doc in self.EXPECTED_DOCS:
            content = (self.DOCS_DIR / doc).read_text(encoding="utf-8")
            assert len(content) > 500, f"{doc} is too short ({len(content)} chars)"

    def test_all_documents_have_disclaimer(self):
        for doc in self.EXPECTED_DOCS:
            content = (self.DOCS_DIR / doc).read_text(encoding="utf-8")
            assert "DISCLAIMER" in content or "fictional" in content.lower(), \
                f"{doc} missing fictional/disclaimer label"

    def test_kpi_dictionary_has_formulas(self):
        content = (self.DOCS_DIR / "KPI-DICT-007_business_kpi_dictionary.md").read_text(encoding="utf-8")
        for term in ["Formula", "GMV", "Gross Profit", "SIMULATED"]:
            assert term in content, f"KPI dictionary missing '{term}'"


# ─────────────────────────────────────────────────────────────────────────────
# T11: Data Types and Financial Value Sanity
# ─────────────────────────────────────────────────────────────────────────────

class TestDataTypes:

    RAW_OLIST  = ROOT / "data" / "raw" / "olist"
    SYN_OLIST  = ROOT / "data" / "synthetic" / "olist"
    SYN_PHARMA = ROOT / "data" / "synthetic" / "pharma"

    def test_prices_non_negative(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_items_dataset.csv", low_memory=False)
        assert (df["price"] >= 0).all()
        assert (df["freight_value"] >= 0).all()

    def test_review_scores_in_range(self):
        df = pd.read_csv(self.RAW_OLIST / "olist_order_reviews_dataset.csv", low_memory=False)
        scores = pd.to_numeric(df["review_score"], errors="coerce").dropna()
        assert ((scores >= 1) & (scores <= 5)).all()

    def test_pharma_quantities_non_negative(self):
        df = pd.read_csv(self.RAW_OLIST.parent.parent / "raw" / "pharma" / "salesdaily.csv", low_memory=False)
        for col in ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]:
            assert (df[col] >= 0).all(), f"Negative values in {col}"

    def test_product_costs_positive(self):
        df = pd.read_csv(self.SYN_OLIST / "product_costs.csv", low_memory=False)
        assert (df["unit_cost_brl"] > 0).all()

    def test_pharma_pricing_margin_positive(self):
        df = pd.read_csv(self.SYN_PHARMA / "pharma_product_pricing.csv", low_memory=False)
        assert (df["unit_price_eur"] > df["unit_cost_eur"]).all(), \
            "Some pharma products have price <= cost (negative margin)"
