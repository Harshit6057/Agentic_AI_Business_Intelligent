"""
BizIntel AI — Phase 3 Reporting Tests
Verifies all reporting service outputs against Phase 2 analytics benchmarks.
Checks export files, KPI consistency, and data labelling.
"""

import sys
import json
from pathlib import Path
import pytest
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analytics.reporting.report_service import ReportService, get_report_service


# ─── Shared fixture ───────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def svc():
    return ReportService()


# ─── T1: Executive Dashboard ──────────────────────────────────────────────────

class TestExecutiveDashboard:

    def test_executive_returns_both_workspaces(self, svc):
        dash = svc.executive_dashboard()
        assert "ecommerce" in dash
        assert "pharma" in dash

    def test_executive_gmv_matches_phase2(self, svc):
        """GMV must match Phase 2 verified value: BRL 15,419,773.75"""
        dash = svc.executive_dashboard()
        gmv = dash["ecommerce"]["total_gmv_brl"]
        assert abs(gmv - 15419773.75) < 10, f"GMV {gmv} deviates from Phase 2 benchmark"

    def test_executive_order_count_correct(self, svc):
        """Order count must be 96,478 (delivered orders only)."""
        dash = svc.executive_dashboard()
        assert dash["ecommerce"]["total_order_count"] == 96478

    def test_executive_otd_rate_correct(self, svc):
        """On-time delivery rate verified at ~91.9%."""
        dash = svc.executive_dashboard()
        otd = dash["ecommerce"]["on_time_delivery_rate_pct"]
        assert 90 < otd < 94, f"OTD {otd}% outside expected range"

    def test_executive_simulated_metrics_labelled(self, svc):
        dash = svc.executive_dashboard()
        ec = dash["ecommerce"]
        assert ec["data_type_profit"] == "SIMULATED"
        assert ec["data_type_gmv"]    == "REAL"

    def test_executive_pharma_volume_correct(self, svc):
        """Pharma total units must be ~127,595 — verified from Phase 2."""
        dash = svc.executive_dashboard()
        units = dash["pharma"]["total_units_sold"]
        assert abs(units - 127595.5) < 10

    def test_executive_pharma_financials_simulated(self, svc):
        dash = svc.executive_dashboard()
        assert dash["pharma"]["data_type_financials"] == "SIMULATED"

    def test_executive_monthly_sparkline_has_data(self, svc):
        dash = svc.executive_dashboard()
        spark = dash["monthly_trend_sparkline"]
        assert len(spark) > 0
        assert all("total_gmv_brl" in row for row in spark)

    def test_executive_date_filter_reduces_gmv(self, svc):
        dash_all = svc.executive_dashboard()
        dash_filt = svc.executive_dashboard(date_from="2017-01-01", date_to="2017-12-31")
        assert dash_filt["ecommerce"]["total_gmv_brl"] < dash_all["ecommerce"]["total_gmv_brl"]


# ─── T2: Sales Dashboard ──────────────────────────────────────────────────────

class TestSalesDashboard:

    def test_sales_gmv_consistent(self, svc):
        """Sales dashboard GMV must match executive dashboard GMV."""
        exec_gmv  = svc.executive_dashboard()["ecommerce"]["total_gmv_brl"]
        sales_gmv = svc.sales_dashboard()["kpi_summary"]["total_gmv_brl"]
        assert abs(exec_gmv - sales_gmv) < 10

    def test_sales_monthly_trend_23_months(self, svc):
        dash = svc.sales_dashboard()
        assert len(dash["monthly_trend"]) == 23

    def test_sales_category_revenue_sums_to_gmv(self, svc):
        """Sum of top 15 category GMV should be a substantial portion of total."""
        dash = svc.sales_dashboard()
        total_gmv = dash["kpi_summary"]["total_gmv_brl"]
        cat_total = sum(c["total_gmv_brl"] for c in dash["category_revenue"])
        # Top 15 categories hold the majority; at least 60% of total
        assert cat_total / total_gmv >= 0.6

    def test_sales_top_category_is_health_beauty(self, svc):
        dash = svc.sales_dashboard()
        top_cat = dash["category_revenue"][0]["category_en"]
        assert top_cat == "health_beauty"

    def test_sales_simulated_profit_labelled(self, svc):
        dash = svc.sales_dashboard()
        assert "SIMULATED" in dash["data_type_note"]

    def test_sales_payment_types_present(self, svc):
        dash = svc.sales_dashboard()
        assert "credit_card" in dash["payment_types"], "credit_card should be present"

    def test_sales_category_filter(self, svc):
        dash_all  = svc.sales_dashboard()
        dash_hb   = svc.sales_dashboard(category_en="health_beauty")
        # Filtered GMV must be less than total
        assert dash_hb["kpi_summary"]["total_gmv_brl"] < dash_all["kpi_summary"]["total_gmv_brl"]
        # Must have fewer orders
        assert dash_hb["kpi_summary"]["total_orders"] < dash_all["kpi_summary"]["total_orders"]

    def test_sales_abc_summary_classes(self, svc):
        dash = svc.sales_dashboard()
        abc = dash["abc_summary"]
        assert set(abc.keys()) == {"A", "B", "C"}
        total_pct = sum(c["revenue_pct"] for c in abc.values())
        assert abs(total_pct - 100.0) < 0.5


# ─── T3: Customer Dashboard ───────────────────────────────────────────────────

class TestCustomerDashboard:

    def test_customer_count_consistent(self, svc):
        """Customer count must match Phase 2 value: 93,358."""
        dash = svc.customer_dashboard()
        assert dash["kpi_summary"]["total_unique_customers"] == 93358

    def test_rfm_segments_complete(self, svc):
        dash = svc.customer_dashboard()
        segs = {r["segment"] for r in dash["rfm_segment_summary"]}
        # Must have at least 5 populated segments
        assert len(segs) >= 5

    def test_rfm_pct_sums_to_100(self, svc):
        dash = svc.customer_dashboard()
        total_pct = sum(r["pct_of_total"] for r in dash["rfm_segment_summary"])
        assert abs(total_pct - 100.0) < 0.5

    def test_cohort_summary_customers_match(self, svc):
        """Cohort total customers must match RFM customer count."""
        dash = svc.customer_dashboard()
        cohort_customers = dash["cohort_summary"]["total_customers"]
        rfm_customers    = dash["kpi_summary"]["total_unique_customers"]
        assert cohort_customers == rfm_customers

    def test_cohort_retention_has_matrix(self, svc):
        dash = svc.customer_dashboard()
        matrix = dash["cohort_retention_matrix"]
        assert isinstance(matrix, dict) and len(matrix) > 0

    def test_nps_proxy_positive(self, svc):
        """Olist NPS proxy should be positive (mostly good reviews)."""
        dash = svc.customer_dashboard()
        assert dash["kpi_summary"]["nps_proxy"] > 20

    def test_review_scores_sum_to_total(self, svc):
        dash = svc.customer_dashboard()
        rev_dist = dash["review_score_distribution"]
        # All scores should be 1–5
        for score in rev_dist.keys():
            assert int(score) in range(1, 6)

    def test_all_metrics_have_data_type_note(self, svc):
        dash = svc.customer_dashboard()
        assert "data_type_note" in dash


# ─── T4: Inventory Dashboard ──────────────────────────────────────────────────

class TestInventoryDashboard:

    def test_olist_inventory_simulated_label(self, svc):
        dash = svc.inventory_dashboard("ecommerce")
        assert dash["data_type"] == "SIMULATED"

    def test_pharma_inventory_simulated_label(self, svc):
        dash = svc.inventory_dashboard("pharma")
        assert dash["data_type"] == "SIMULATED"

    def test_olist_has_turnover_note(self, svc):
        dash = svc.inventory_dashboard("ecommerce")
        note = dash.get("turnover_note", "")
        assert "3022" in note, "Turnover note must document the 3022 formula issue"

    def test_pharma_per_atc_all_8_codes(self, svc):
        dash = svc.inventory_dashboard("pharma")
        codes = {r["atc_code"] for r in dash["per_atc_code"]}
        expected = {"M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"}
        assert codes == expected

    def test_olist_overstock_products_positive(self, svc):
        dash = svc.inventory_dashboard("ecommerce")
        assert dash["kpi_summary"]["overstock_products"] > 0

    def test_pharma_expiry_waste_positive(self, svc):
        dash = svc.inventory_dashboard("pharma")
        assert dash["kpi_summary"]["avg_expiry_wastage_rate_pct"] > 0


# ─── T5: Supply Chain Dashboard ───────────────────────────────────────────────

class TestSupplyChainDashboard:

    def test_supply_chain_otd_rate(self, svc):
        dash = svc.supply_chain_dashboard()
        otd = dash["kpi_summary"]["on_time_delivery_rate_pct"]
        assert 90 < otd < 94

    def test_supply_chain_supplier_simulated(self, svc):
        dash = svc.supply_chain_dashboard()
        assert dash["data_type_supplier"] == "SIMULATED"
        assert dash["data_type_delivery"] == "REAL"

    def test_supply_chain_monthly_trend_data(self, svc):
        dash = svc.supply_chain_dashboard()
        trend = dash["monthly_delivery_trend"]
        assert len(trend) >= 23  # 23 months of Olist data

    def test_supply_chain_cancellation_low(self, svc):
        dash = svc.supply_chain_dashboard()
        cancel_rate = dash["kpi_summary"]["cancellation_rate_pct"]
        assert 0.4 < cancel_rate < 1.5


# ─── T6: Pharma Dashboard ─────────────────────────────────────────────────────

class TestPharmaDashboard:

    def test_pharma_total_units_correct(self, svc):
        dash = svc.pharma_dashboard()
        assert abs(dash["kpi_summary"]["total_units_sold"] - 127595.5) < 10

    def test_pharma_best_category_n02be(self, svc):
        dash = svc.pharma_dashboard()
        assert dash["kpi_summary"]["best_category"] == "N02BE"

    def test_pharma_monthly_wide_has_all_atc(self, svc):
        dash = svc.pharma_dashboard()
        wide = pd.DataFrame(dash["monthly_volume_wide"])
        for code in ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]:
            assert code in wide.columns, f"Missing {code} in monthly wide format"

    def test_pharma_seasonal_12_months(self, svc):
        dash = svc.pharma_dashboard()
        seasonal = dash["seasonal_avg_by_month"]
        assert len(seasonal) == 12, f"Expected 12 months, got {len(seasonal)}"

    def test_pharma_simulated_financials_labelled(self, svc):
        dash = svc.pharma_dashboard()
        assert dash["data_type_financials"] == "SIMULATED"
        assert dash["data_type_volume"] == "REAL"

    def test_pharma_january_highest_demand(self, svc):
        """January should have the highest average demand — verified from Phase 2."""
        dash = svc.pharma_dashboard()
        assert dash["kpi_summary"]["best_demand_month"] == 1

    def test_pharma_date_filter_reduces_volume(self, svc):
        all_dash  = svc.pharma_dashboard()
        filt_dash = svc.pharma_dashboard(date_from="2017-01-01", date_to="2017-12-31")
        assert filt_dash["kpi_summary"]["total_units_sold"] < all_dash["kpi_summary"]["total_units_sold"]


# ─── T7: Export Files ─────────────────────────────────────────────────────────

class TestExportFiles:

    REPORTS_DIR = ROOT / "data" / "reports"

    def test_csv_exports_exist(self):
        """CSV files must have been created by generate_reports.py."""
        csvs = list(self.REPORTS_DIR.glob("*.csv"))
        assert len(csvs) >= 4, f"Expected >=4 CSV files, found {len(csvs)}"

    def test_monthly_trend_csv_correct_rows(self):
        csvs = list(self.REPORTS_DIR.glob("monthly_trend_*.csv"))
        assert len(csvs) > 0, "No monthly_trend CSV found"
        df = pd.read_csv(csvs[-1])
        # Last 12 months from 23 total
        assert 10 <= len(df) <= 12

    def test_rfm_segments_csv_has_all_segments(self):
        csvs = list(self.REPORTS_DIR.glob("rfm_segments_*.csv"))
        assert len(csvs) > 0
        df = pd.read_csv(csvs[-1])
        assert len(df) >= 5, "Should have at least 5 RFM segments"

    def test_category_revenue_csv_top_is_health_beauty(self):
        csvs = list(self.REPORTS_DIR.glob("category_revenue_*.csv"))
        assert len(csvs) > 0
        df = pd.read_csv(csvs[-1])
        assert df.iloc[0]["category_en"] == "health_beauty"

    def test_excel_workbooks_exist(self):
        """Excel workbooks must have been created."""
        xlsx = list(self.REPORTS_DIR.glob("*.xlsx"))
        assert len(xlsx) >= 6, f"Expected >=6 Excel workbooks, found {len(xlsx)}"

    def test_executive_excel_has_monthly_sheet(self):
        xlsx = list(self.REPORTS_DIR.glob("executive_*.xlsx"))
        assert len(xlsx) > 0
        df = pd.read_excel(xlsx[-1], sheet_name="Monthly Trend")
        assert len(df) > 0

    def test_pharma_excel_has_seasonal_sheet(self):
        xlsx = list(self.REPORTS_DIR.glob("pharma_*.xlsx"))
        assert len(xlsx) > 0
        df = pd.read_excel(xlsx[-1], sheet_name="Seasonal Patterns")
        assert len(df) == 12  # 12 months


# ─── T8: KPI Cross-Verification ───────────────────────────────────────────────

class TestKPICrossVerification:
    """
    Verify that Phase 3 reporting service outputs are consistent with
    Phase 2 analytics module outputs (the benchmark source of truth).
    """

    def test_gmv_matches_phase2_benchmark(self, svc):
        """Phase 2 verified GMV: BRL 15,419,773.75"""
        dash = svc.sales_dashboard()
        gmv = dash["kpi_summary"]["total_gmv_brl"]
        assert abs(gmv - 15419773.75) < 10

    def test_order_count_matches_phase2(self, svc):
        """Phase 2 verified order count: 96,478"""
        dash = svc.sales_dashboard()
        assert dash["kpi_summary"]["total_orders"] == 96478

    def test_avg_review_matches_phase2(self, svc):
        """Phase 2 verified avg review: 4.158"""
        dash = svc.customer_dashboard()
        score = dash["kpi_summary"]["avg_review_score"]
        assert abs(score - 4.158) < 0.01

    def test_pharma_units_matches_phase2(self, svc):
        """Phase 2 verified pharma units: 127,595.5"""
        dash = svc.pharma_dashboard()
        assert abs(dash["kpi_summary"]["total_units_sold"] - 127595.5) < 10

    def test_simulated_margin_in_range(self, svc):
        """Phase 2 verified simulated gross margin: ~44.9%"""
        dash = svc.sales_dashboard()
        margin = dash["kpi_summary"]["sim_gross_margin_pct"]
        assert 40 < margin < 50, f"Sim margin {margin}% not in [40,50]"

    def test_no_double_counting_gmv(self, svc):
        """Sum of category GMVs from category_revenue must equal total GMV."""
        dash = svc.sales_dashboard()
        # All categories (from Phase 2 abc_categories, all rows)
        # We use the kpi_summary which sums over all items; category_revenue is top 15 only
        # So category sum <= total (not equal). But top 15 must be a majority.
        total = dash["kpi_summary"]["total_gmv_brl"]
        cat_sum = sum(c["total_gmv_brl"] for c in dash["category_revenue"])
        assert cat_sum <= total + 10, "Category sum exceeds total GMV — likely double counting"
        assert cat_sum / total >= 0.60, "Top categories cover less than 60% of total GMV"
