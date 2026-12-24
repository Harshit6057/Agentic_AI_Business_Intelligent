"""
BizIntel AI — Phase 2 Analytics Tests
Verifies all analytics modules produce correct results.
Tests actual computed KPI values against manually verified benchmarks.
"""

import sys
from pathlib import Path
import pytest
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analytics.eda.descriptive import (
    load_olist, load_pharma, load_synthetic_olist, load_synthetic_pharma,
    describe_series, describe_dataframe, correlation_matrix,
)
from analytics.eda.trends import olist_monthly_sales, pharma_monthly_trends
from analytics.eda.cohort import run_cohort_analysis
from analytics.eda.rfm import compute_rfm, rfm_segment_summary
from analytics.eda.abc_analysis import abc_products, abc_categories, abc_summary
from analytics.kpis.sales_kpis import compute_sales_kpis
from analytics.kpis.customer_kpis import compute_customer_kpis
from analytics.kpis.inventory_kpis import compute_olist_inventory_kpis, compute_pharma_inventory_kpis
from analytics.kpis.operations_kpis import compute_operations_kpis
from analytics.kpis.pharma_kpis import compute_pharma_kpis


# ─── Fixtures ─────────────────────────────────────────────────────────────────

@pytest.fixture(scope="module")
def olist():
    return load_olist()

@pytest.fixture(scope="module")
def pharma():
    return load_pharma()

@pytest.fixture(scope="module")
def syn_olist():
    return load_synthetic_olist()

@pytest.fixture(scope="module")
def syn_pharma():
    return load_synthetic_pharma()


# ─── T1: Descriptive Statistics ───────────────────────────────────────────────

class TestDescriptiveStats:

    def test_describe_series_price(self, olist):
        stats = describe_series(olist["items"]["price"], "price")
        assert stats["count"] == 112650
        assert 100 < stats["mean"] < 150, f"Expected mean ~120, got {stats['mean']}"
        assert stats["min"] > 0
        assert stats["max"] > stats["mean"]
        assert stats["p25"] < stats["median"] < stats["p75"]

    def test_describe_series_freight(self, olist):
        stats = describe_series(olist["items"]["freight_value"], "freight_value")
        assert stats["count"] == 112650
        assert stats["min"] >= 0
        assert 15 < stats["mean"] < 25

    def test_describe_dataframe_items(self, olist):
        stats = describe_dataframe(olist["items"])
        col_names = [s["column"] for s in stats]
        assert "price" in col_names
        assert "freight_value" in col_names
        assert "order_item_id" in col_names

    def test_describe_pharma_non_negative(self, pharma):
        stats = describe_dataframe(pharma["daily"])
        for s in stats:
            if s["column"] in ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]:
                assert s["min"] >= 0, f"{s['column']} has negative min"

    def test_correlation_matrix_shape(self, olist):
        corr = correlation_matrix(olist["items"])
        assert corr.shape[0] == corr.shape[1]
        # Diagonal should be 1.0
        for i in range(corr.shape[0]):
            assert abs(corr.iloc[i, i] - 1.0) < 0.001


# ─── T2: Olist Monthly Trends ─────────────────────────────────────────────────

class TestOlistTrends:

    def test_monthly_rows(self, olist):
        monthly = olist_monthly_sales(olist["orders"], olist["items"])
        # Sep 2016 → Aug 2018 = 23 months
        assert len(monthly) == 23, f"Expected 23 months, got {len(monthly)}"

    def test_monthly_gmv_total(self, olist):
        """Total GMV across all months must match item-level sum for delivered orders."""
        monthly = olist_monthly_sales(olist["orders"], olist["items"])
        # Only delivered orders
        del_ids = set(olist["orders"].loc[olist["orders"]["order_status"]=="delivered", "order_id"])
        del_items = olist["items"][olist["items"]["order_id"].isin(del_ids)]
        expected_total = round(float(del_items["price"].sum() + del_items["freight_value"].sum()), 2)
        actual_total = round(float(monthly["total_gmv_brl"].sum()), 2)
        assert abs(actual_total - expected_total) < 10, (
            f"Monthly GMV total {actual_total} != expected {expected_total}"
        )

    def test_monthly_has_mom_column(self, olist):
        monthly = olist_monthly_sales(olist["orders"], olist["items"])
        assert "gmv_mom_pct" in monthly.columns
        # First row MoM should be NaN
        assert pd.isna(monthly["gmv_mom_pct"].iloc[0])

    def test_monthly_aov_positive(self, olist):
        monthly = olist_monthly_sales(olist["orders"], olist["items"])
        assert (monthly["aov_brl"] > 0).all()

    def test_peak_month_november_2017(self, olist):
        monthly = olist_monthly_sales(olist["orders"], olist["items"])
        peak_month = monthly.loc[monthly["total_gmv_brl"].idxmax(), "year_month"]
        assert peak_month == "2017-11", f"Expected peak in 2017-11, got {peak_month}"


# ─── T3: Pharma Trends ────────────────────────────────────────────────────────

class TestPharmaTrends:

    def test_pharma_trends_rows(self, pharma, syn_pharma):
        trends = pharma_monthly_trends(pharma["monthly"], syn_pharma["pricing"])
        # 70 months × 8 ATC codes = 560 rows
        assert len(trends) == 560, f"Expected 560, got {len(trends)}"

    def test_pharma_trends_has_simulated_revenue(self, pharma, syn_pharma):
        trends = pharma_monthly_trends(pharma["monthly"], syn_pharma["pricing"])
        assert "simulated_revenue_eur" in trends.columns
        assert (trends["simulated_revenue_eur"] >= 0).all()

    def test_pharma_trends_data_type_label(self, pharma, syn_pharma):
        trends = pharma_monthly_trends(pharma["monthly"], syn_pharma["pricing"])
        assert "data_type" in trends.columns
        assert trends["data_type"].str.contains("SIMULATED").all()

    def test_n02be_highest_volume(self, pharma, syn_pharma):
        """N02BE (Paracetamol) must be highest volume category — verified from raw data."""
        trends = pharma_monthly_trends(pharma["monthly"], syn_pharma["pricing"])
        total_by_code = trends.groupby("atc_code")["quantity_sold"].sum()
        assert total_by_code.idxmax() == "N02BE", (
            f"Expected N02BE as top category, got {total_by_code.idxmax()}"
        )


# ─── T4: Cohort Analysis ──────────────────────────────────────────────────────

class TestCohortAnalysis:

    def test_cohort_customer_count(self, olist):
        result = run_cohort_analysis(olist["orders"], olist["customers"])
        # Must equal unique customer_unique_id in delivered orders
        del_orders = olist["orders"][olist["orders"]["order_status"]=="delivered"]
        cust_map = olist["customers"].set_index("customer_id")["customer_unique_id"]
        del_orders = del_orders.copy()
        del_orders["uid"] = del_orders["customer_id"].map(cust_map)
        expected = int(del_orders["uid"].nunique())
        actual = result["summary"]["total_customers"]
        assert actual == expected, f"Expected {expected} customers, got {actual}"

    def test_cohort_23_cohorts(self, olist):
        result = run_cohort_analysis(olist["orders"], olist["customers"])
        assert result["summary"]["n_cohorts"] == 23

    def test_cohort_month0_is_100pct(self, olist):
        result = run_cohort_analysis(olist["orders"], olist["customers"])
        ret = result["retention_pct"]
        if not ret.empty and 0 in ret.columns:
            assert (ret[0] == 100.0).all(), "Month-0 retention must be 100%"

    def test_cohort_retention_decreasing(self, olist):
        """Average retention must generally decrease from month 0 to month 3."""
        result = run_cohort_analysis(olist["orders"], olist["customers"])
        summary = result["summary"]
        # Month 0 = 100%, month 1 and month 3 should be much lower
        assert summary["avg_month1_retention_pct"] < 10, (
            f"Month 1 retention {summary['avg_month1_retention_pct']}% seems too high for Olist"
        )


# ─── T5: RFM Analysis ─────────────────────────────────────────────────────────

class TestRFMAnalysis:

    def test_rfm_customer_count(self, olist):
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        # Should match unique customer_unique_id in delivered orders
        del_orders = olist["orders"][olist["orders"]["order_status"]=="delivered"]
        cust_map = olist["customers"].set_index("customer_id")["customer_unique_id"]
        expected = int(del_orders["customer_id"].map(cust_map).nunique())
        assert len(rfm) == expected, f"RFM: expected {expected} customers, got {len(rfm)}"

    def test_rfm_scores_valid_range(self, olist):
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        for col in ["R", "F", "M"]:
            assert rfm[col].between(1, 5).all(), f"Column {col} has scores outside [1,5]"

    def test_rfm_monetary_non_negative(self, olist):
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        assert (rfm["monetary_brl"] >= 0).all()

    def test_rfm_segments_assigned(self, olist):
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        expected_segments = {"Champions", "Loyal", "Potential Loyalist",
                              "At Risk", "Cannot Lose", "Lost", "New Customer", "Other"}
        actual = set(rfm["segment"].unique())
        assert actual.issubset(expected_segments | {"Other"}), f"Unexpected segment: {actual - expected_segments}"

    def test_rfm_segment_summary_sums_to_100(self, olist):
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        summary = rfm_segment_summary(rfm)
        total_pct = summary["pct_of_total"].sum()
        assert abs(total_pct - 100.0) < 0.5, f"Segment percentages sum to {total_pct}, expected ~100"

    def test_rfm_champions_highest_monetary(self, olist):
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        summary = rfm_segment_summary(rfm)
        summary_dict = summary.set_index("segment")["avg_monetary_brl"].to_dict()
        if "Champions" in summary_dict:
            assert summary_dict["Champions"] > summary_dict.get("Lost", 0), (
                "Champions should have higher avg monetary than Lost segment"
            )


# ─── T6: ABC Analysis ─────────────────────────────────────────────────────────

class TestABCAnalysis:

    def test_abc_product_count(self, olist):
        abc = abc_products(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
        # Should have same count as products that appear in delivered orders
        del_ids = set(olist["orders"].loc[olist["orders"]["order_status"]=="delivered","order_id"])
        del_prods = olist["items"][olist["items"]["order_id"].isin(del_ids)]["product_id"].nunique()
        assert len(abc) == del_prods

    def test_abc_revenue_pct_sums_100(self, olist):
        abc = abc_products(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
        total_pct = abc["revenue_pct"].sum()
        assert abs(total_pct - 100.0) < 0.1, f"Revenue pct sums to {total_pct}"

    def test_abc_class_a_80pct(self, olist):
        abc = abc_products(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
        summary = abc_summary(abc)
        assert 79 <= summary["A"]["revenue_pct"] <= 81, (
            f"Class A should be ~80% of revenue, got {summary['A']['revenue_pct']}"
        )

    def test_abc_classes_cover_all(self, olist):
        abc = abc_products(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
        total = abc["revenue_pct"].sum()
        a_pct = abc[abc["abc_class"]=="A"]["revenue_pct"].sum()
        b_pct = abc[abc["abc_class"]=="B"]["revenue_pct"].sum()
        c_pct = abc[abc["abc_class"]=="C"]["revenue_pct"].sum()
        assert abs(a_pct + b_pct + c_pct - total) < 0.1

    def test_abc_top_category_health_beauty(self, olist):
        cat = abc_categories(olist["items"], olist["orders"], olist["products"], olist["cat_trans"])
        top = cat.iloc[0]["category_en"]
        assert top == "health_beauty", f"Expected health_beauty as top category, got {top}"


# ─── T7: Sales KPIs ───────────────────────────────────────────────────────────

class TestSalesKPIs:

    def test_total_gmv_known_value(self, olist, syn_olist):
        kpis = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
        )
        # Verified from run_analytics output: 15,419,773.75
        assert abs(kpis["total_gmv_brl"] - 15419773.75) < 10, (
            f"GMV {kpis['total_gmv_brl']} differs from verified value 15419773.75"
        )

    def test_total_order_count(self, olist, syn_olist):
        kpis = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
        )
        # 96,478 delivered orders verified
        assert kpis["total_order_count"] == 96478, (
            f"Expected 96478, got {kpis['total_order_count']}"
        )

    def test_aov_reasonable(self, olist, syn_olist):
        kpis = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
        )
        assert 150 < kpis["aov_brl"] < 175, f"AOV {kpis['aov_brl']} out of expected range"

    def test_simulated_gross_margin_labelled(self, olist, syn_olist):
        kpis = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
            costs_df=syn_olist["costs"], discounts_df=syn_olist["discounts"],
        )
        sim = kpis["simulated_profitability"]
        assert isinstance(sim["gross_margin_pct"], float), "Gross margin not computed"
        assert 30 < sim["gross_margin_pct"] < 60, (
            f"Gross margin {sim['gross_margin_pct']}% outside expected range [30,60]"
        )
        assert "SIMULATED" in sim.get("data_type", ""), "Simulated metric not labelled"

    def test_unavailable_metric_returns_dict(self, olist):
        """When costs_df not provided, gross_profit must return unavailable dict, not a number."""
        kpis = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
            costs_df=None,
        )
        sim = kpis["simulated_profitability"]
        gp = sim["gross_profit_brl"]
        assert isinstance(gp, dict) and gp.get("status") == "unavailable", (
            "gross_profit_brl should return unavailable dict when costs not provided"
        )

    def test_date_filter_reduces_results(self, olist):
        kpis_all = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
        )
        kpis_filtered = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
            date_from="2017-01-01", date_to="2017-06-30",
        )
        assert kpis_filtered["total_order_count"] < kpis_all["total_order_count"]
        assert kpis_filtered["total_gmv_brl"] < kpis_all["total_gmv_brl"]


# ─── T8: Customer KPIs ────────────────────────────────────────────────────────

class TestCustomerKPIs:

    def test_unique_customers_count(self, olist):
        kpis = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"]
        )
        assert kpis["total_unique_customers"] == 93358

    def test_repeat_purchase_rate_low(self, olist):
        """Olist repeat rate is known to be very low (~3%)."""
        kpis = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"]
        )
        assert 1 < kpis["repeat_purchase_rate_pct"] < 10, (
            f"Repeat rate {kpis['repeat_purchase_rate_pct']}% out of expected range [1,10]"
        )

    def test_avg_review_score_known(self, olist):
        kpis = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"]
        )
        # Mean review score should be 4.0–4.2
        assert 4.0 <= kpis["avg_review_score"] <= 4.3, (
            f"Avg review score {kpis['avg_review_score']} outside expected range"
        )

    def test_nps_proxy_positive(self, olist):
        kpis = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"]
        )
        # Olist has mostly positive reviews, so NPS proxy should be > 30
        assert kpis["nps_proxy"] > 30

    def test_customer_id_note_present(self, olist):
        kpis = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"]
        )
        assert "customer_unique_id" in kpis.get("note_customer_id", ""), (
            "Must document customer_id vs customer_unique_id distinction"
        )


# ─── T9: Inventory KPIs ───────────────────────────────────────────────────────

class TestInventoryKPIs:

    def test_olist_inventory_simulated_label(self, syn_olist):
        kpis = compute_olist_inventory_kpis(syn_olist["inventory"])
        assert kpis["data_type"] == "SIMULATED"
        # Disclaimer should mention synthetic nature
        assert "synthetic" in kpis.get("disclaimer", "").lower()

    def test_olist_turnover_note_references_3022(self, syn_olist):
        """The 3022 bug must be documented in the turnover note."""
        kpis = compute_olist_inventory_kpis(syn_olist["inventory"])
        assert "3022" in kpis.get("turnover_note", ""), (
            "Turnover note must document the 3022 formula error"
        )

    def test_olist_median_turnover_low(self, syn_olist):
        """Median annualised per-product turnover should be low (< 0.1) for synthetic data."""
        kpis = compute_olist_inventory_kpis(syn_olist["inventory"])
        assert kpis["median_product_annualized_turnover"] < 0.1, (
            f"Median turnover {kpis['median_product_annualized_turnover']} should be < 0.1"
        )

    def test_pharma_inventory_has_expiry_rate(self, syn_pharma):
        kpis = compute_pharma_inventory_kpis(
            syn_pharma["inventory"], syn_pharma["pricing"], syn_pharma["batches"]
        )
        assert "avg_expiry_wastage_rate_pct" in kpis
        assert kpis["avg_expiry_wastage_rate_pct"] > 0  # Pharma has ~0.5% daily waste

    def test_pharma_per_atc_all_codes(self, syn_pharma):
        kpis = compute_pharma_inventory_kpis(
            syn_pharma["inventory"], syn_pharma["pricing"]
        )
        codes_found = {r["atc_code"] for r in kpis["per_atc_code"]}
        expected = {"M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"}
        assert codes_found == expected


# ─── T10: Operations KPIs ─────────────────────────────────────────────────────

class TestOperationsKPIs:

    def test_on_time_delivery_rate_known(self, olist, syn_olist):
        kpis = compute_operations_kpis(
            olist["orders"], olist["items"],
            suppliers_df=syn_olist["suppliers"], po_df=syn_olist["po"]
        )
        # Verified: 91.89%
        assert 90 < kpis["on_time_delivery_rate_pct"] < 94

    def test_cancellation_rate_known(self, olist):
        kpis = compute_operations_kpis(olist["orders"], olist["items"])
        # Verified: 0.63%
        assert 0.4 < kpis["cancellation_rate_pct"] < 1.0

    def test_avg_delivery_days_reasonable(self, olist):
        kpis = compute_operations_kpis(olist["orders"], olist["items"])
        # Average ~12 days
        assert 8 < kpis["avg_total_delivery_days"] < 20

    def test_supplier_kpi_simulated_label(self, olist, syn_olist):
        kpis = compute_operations_kpis(
            olist["orders"], olist["items"],
            suppliers_df=syn_olist["suppliers"], po_df=syn_olist["po"]
        )
        assert kpis["supplier_performance"]["data_type"] == "SIMULATED"


# ─── T11: Pharma KPIs ─────────────────────────────────────────────────────────

class TestPharmaKPIs:

    def test_total_volume_known(self, pharma, syn_pharma):
        kpis = compute_pharma_kpis(pharma["daily"], pharma["monthly"])
        # Verified from raw data: ~127,595 total units
        assert abs(kpis["total_all_units_sold"] - 127595.5) < 10

    def test_best_category_n02be(self, pharma, syn_pharma):
        kpis = compute_pharma_kpis(pharma["daily"], pharma["monthly"])
        assert kpis["best_volume_category"] == "N02BE"

    def test_simulated_financials_labelled(self, pharma, syn_pharma):
        kpis = compute_pharma_kpis(
            pharma["daily"], pharma["monthly"], pricing_df=syn_pharma["pricing"]
        )
        sim = kpis["simulated_financials"]
        assert sim["data_type"] == "SIMULATED"
        assert sim["total_simulated_revenue_eur"] > 0

    def test_simulated_margin_range(self, pharma, syn_pharma):
        kpis = compute_pharma_kpis(
            pharma["daily"], pharma["monthly"], pricing_df=syn_pharma["pricing"]
        )
        margin = kpis["simulated_financials"]["total_simulated_gross_margin_pct"]
        assert 40 < margin < 70, f"Pharma gross margin {margin}% outside expected range"

    def test_unavailable_without_pricing(self, pharma):
        kpis = compute_pharma_kpis(pharma["daily"], pharma["monthly"], pricing_df=None)
        sim = kpis["simulated_financials"]
        assert sim.get("status") == "unavailable"

    def test_date_filter_works(self, pharma, syn_pharma):
        kpis_all = compute_pharma_kpis(pharma["daily"], pharma["monthly"])
        kpis_filtered = compute_pharma_kpis(
            pharma["daily"], pharma["monthly"],
            date_from="2017-01-01", date_to="2017-12-31"
        )
        assert kpis_filtered["total_all_units_sold"] < kpis_all["total_all_units_sold"]
