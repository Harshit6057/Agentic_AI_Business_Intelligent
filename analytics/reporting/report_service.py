"""
BizIntel AI — Reporting Service
Central reporting layer for Phase 3.
Assembles dashboard data from Phase 2 analytics modules.
Designed for future FastAPI and React integration.

This service works from CSV files (no PostgreSQL required).
When PostgreSQL is available, the same KPIs can also be served from SQL views.
"""

from __future__ import annotations
import sys
from pathlib import Path
from typing import Optional
import pandas as pd
import numpy as np

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from analytics.eda.descriptive import (
    load_olist, load_pharma, load_synthetic_olist, load_synthetic_pharma,
)
from analytics.eda.trends import olist_monthly_sales, pharma_monthly_trends, olist_category_trends
from analytics.eda.cohort import run_cohort_analysis
from analytics.eda.rfm import compute_rfm, rfm_segment_summary
from analytics.eda.abc_analysis import abc_products, abc_categories, abc_summary
from analytics.kpis.sales_kpis import compute_sales_kpis
from analytics.kpis.customer_kpis import compute_customer_kpis
from analytics.kpis.inventory_kpis import compute_olist_inventory_kpis, compute_pharma_inventory_kpis
from analytics.kpis.operations_kpis import compute_operations_kpis
from analytics.kpis.pharma_kpis import compute_pharma_kpis


class ReportService:
    """
    Lazy-loading report service.
    Data loaded once on first use and cached for the session.
    """

    def __init__(self):
        self._olist      = None
        self._pharma     = None
        self._syn_olist  = None
        self._syn_pharma = None

    def _ensure_olist(self):
        if self._olist is None:
            self._olist = load_olist()
        return self._olist

    def _ensure_pharma(self):
        if self._pharma is None:
            self._pharma = load_pharma()
        return self._pharma

    def _ensure_syn_olist(self):
        if self._syn_olist is None:
            self._syn_olist = load_synthetic_olist()
        return self._syn_olist

    def _ensure_syn_pharma(self):
        if self._syn_pharma is None:
            self._syn_pharma = load_synthetic_pharma()
        return self._syn_pharma

    # ─── Executive Dashboard ─────────────────────────────────────────────

    def executive_dashboard(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> dict:
        """
        Returns all KPI cards for the executive dashboard.
        Combines Olist and Pharma summaries.
        """
        olist     = self._ensure_olist()
        syn_olist = self._ensure_syn_olist()
        pharma     = self._ensure_pharma()
        syn_pharma = self._ensure_syn_pharma()

        # E-commerce KPIs
        ec_sales = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
            costs_df=syn_olist["costs"], discounts_df=syn_olist["discounts"],
            date_from=date_from, date_to=date_to,
        )
        ec_cust = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"],
            date_from=date_from, date_to=date_to,
        )
        ec_ops = compute_operations_kpis(
            olist["orders"], olist["items"],
            suppliers_df=syn_olist["suppliers"], po_df=syn_olist["po"],
            date_from=date_from, date_to=date_to,
        )

        # Monthly trend for sparkline
        monthly = olist_monthly_sales(olist["orders"], olist["items"])
        monthly_spark = monthly[["year_month", "total_gmv_brl", "order_count", "aov_brl"]].to_dict("records")

        # Pharma KPIs
        ph_kpis = compute_pharma_kpis(
            pharma["daily"], pharma["monthly"],
            pricing_df=syn_pharma["pricing"],
            date_from=date_from, date_to=date_to,
        )

        # MoM growth for most recent month
        monthly_sorted = monthly.sort_values("year_month")
        last_gmv_mom = monthly_sorted["gmv_mom_pct"].iloc[-1] if len(monthly_sorted) > 1 else None

        return {
            "workspace": "both",
            "filters": {"date_from": date_from, "date_to": date_to},

            # E-commerce KPI cards
            "ecommerce": {
                "total_gmv_brl":            ec_sales["total_gmv_brl"],
                "total_order_count":         ec_sales["total_order_count"],
                "aov_brl":                   ec_sales["aov_brl"],
                "gmv_mom_pct":               last_gmv_mom,
                "on_time_delivery_rate_pct": ec_ops["on_time_delivery_rate_pct"],
                "cancellation_rate_pct":     ec_ops["cancellation_rate_pct"],
                "avg_review_score":          ec_cust["avg_review_score"],
                "nps_proxy":                 ec_cust["nps_proxy"],
                "repeat_purchase_rate_pct":  ec_cust["repeat_purchase_rate_pct"],
                "sim_gross_profit_brl":      ec_sales["simulated_profitability"].get("gross_profit_brl"),
                "sim_gross_margin_pct":      ec_sales["simulated_profitability"].get("gross_margin_pct"),
                "data_type_gmv":             "REAL",
                "data_type_profit":          "SIMULATED",
            },

            # Pharma KPI cards
            "pharma": {
                "total_units_sold":               ph_kpis["total_all_units_sold"],
                "best_category":                  ph_kpis["best_volume_category"],
                "best_demand_month":              ph_kpis["best_demand_month"],
                "sim_total_revenue_eur":          ph_kpis["simulated_financials"].get("total_simulated_revenue_eur"),
                "sim_gross_margin_pct":           ph_kpis["simulated_financials"].get("total_simulated_gross_margin_pct"),
                "data_type_volume":               "REAL",
                "data_type_financials":           "SIMULATED",
            },

            # Sparkline data
            "monthly_trend_sparkline": monthly_spark[-12:],  # Last 12 months
        }

    # ─── Sales Dashboard ─────────────────────────────────────────────────

    def sales_dashboard(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
        category_en: Optional[str] = None,
    ) -> dict:
        """Revenue trend, category breakdown, profitability, top products."""
        olist     = self._ensure_olist()
        syn_olist = self._ensure_syn_olist()

        monthly   = olist_monthly_sales(olist["orders"], olist["items"])
        cat_trend = olist_category_trends(
            olist["orders"], olist["items"], olist["products"], olist["cat_trans"]
        )
        sales_kpis = compute_sales_kpis(
            olist["orders"], olist["items"], olist["payments"],
            olist["products"], olist["cat_trans"],
            costs_df=syn_olist["costs"], discounts_df=syn_olist["discounts"],
            date_from=date_from, date_to=date_to, category_en=category_en,
        )
        abc_cats = abc_categories(
            olist["items"], olist["orders"], olist["products"], olist["cat_trans"]
        )

        # Category revenue share (top 15)
        top_cats = abc_cats.head(15)[
            ["category_en","total_gmv_brl","revenue_pct","order_count","abc_class"]
        ].to_dict("records")

        # Monthly trend data
        monthly_data = monthly[
            ["year_month","total_gmv_brl","order_count","aov_brl",
             "gmv_mom_pct","gmv_yoy_pct","gmv_ma3"]
        ].to_dict("records")

        return {
            "workspace": "ecommerce",
            "filters": {"date_from": date_from, "date_to": date_to, "category": category_en},
            "kpi_summary": {
                "total_gmv_brl":    sales_kpis["total_gmv_brl"],
                "total_orders":     sales_kpis["total_order_count"],
                "aov_brl":          sales_kpis["aov_brl"],
                "total_items":      sales_kpis["total_item_count"],
                "avg_items_per_order": sales_kpis["avg_items_per_order"],
                "sim_gross_profit_brl":  sales_kpis["simulated_profitability"].get("gross_profit_brl"),
                "sim_gross_margin_pct":  sales_kpis["simulated_profitability"].get("gross_margin_pct"),
                "sim_avg_discount_pct":  sales_kpis["simulated_profitability"].get("avg_discount_pct"),
            },
            "monthly_trend":    monthly_data,
            "category_revenue": top_cats,
            "abc_summary":      abc_summary(abc_cats),
            "top_categories_by_gmv": sales_kpis["top_categories_by_gmv"],
            "payment_types":    sales_kpis["payment_type_breakdown"],
            "data_type_note":   "GMV and order metrics are REAL. Profit and discount are SIMULATED.",
        }

    # ─── Customer Dashboard ───────────────────────────────────────────────

    def customer_dashboard(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> dict:
        """RFM segments, cohort retention, CLV."""
        olist = self._ensure_olist()

        cust_kpis = compute_customer_kpis(
            olist["orders"], olist["payments"], olist["customers"], olist["reviews"],
            date_from=date_from, date_to=date_to,
        )
        rfm = compute_rfm(olist["orders"], olist["payments"], olist["customers"])
        seg_summary = rfm_segment_summary(rfm)
        cohort = run_cohort_analysis(olist["orders"], olist["customers"])

        # RFM top 10 by monetary
        rfm_top = rfm.head(10)[
            ["customer_unique_id","recency_days","frequency","monetary_brl","segment"]
        ].to_dict("records")

        # Retention matrix — first 6 months of first 6 cohorts
        ret_matrix = {}
        if not cohort["retention_pct"].empty:
            ret = cohort["retention_pct"]
            ret.index = ret.index.astype(str)
            ret.columns = [str(c) for c in ret.columns]
            ret_matrix = ret.iloc[:6, :7].astype(float).to_dict()

        return {
            "workspace": "ecommerce",
            "filters": {"date_from": date_from, "date_to": date_to},
            "kpi_summary": {
                "total_unique_customers":    cust_kpis["total_unique_customers"],
                "repeat_purchase_rate_pct":  cust_kpis["repeat_purchase_rate_pct"],
                "avg_clv_brl":               cust_kpis["avg_clv_brl"],
                "churn_proxy_pct":           cust_kpis["churn_proxy_pct"],
                "avg_review_score":          cust_kpis["avg_review_score"],
                "nps_proxy":                 cust_kpis["nps_proxy"],
            },
            "rfm_segment_summary": seg_summary.to_dict("records"),
            "rfm_top_customers":   rfm_top,
            "cohort_summary":      cohort["summary"],
            "cohort_retention_matrix": ret_matrix,
            "review_score_distribution": cust_kpis["review_score_distribution"],
            "data_type_note": "All metrics REAL except CLV which is ESTIMATED.",
        }

    # ─── Inventory Dashboard ──────────────────────────────────────────────

    def inventory_dashboard(self, domain: str = "ecommerce") -> dict:
        """Inventory turnover, DOI, stockout, overstock, reorder points."""
        if domain == "pharma":
            syn_pharma = self._ensure_syn_pharma()
            kpis = compute_pharma_inventory_kpis(
                syn_pharma["inventory"], syn_pharma["pricing"], syn_pharma["batches"]
            )
            return {
                "workspace":    "pharma",
                "data_type":    "SIMULATED",
                "kpi_summary": {
                    "portfolio_annualized_turnover": kpis["portfolio_annualized_turnover"],
                    "portfolio_days_of_inventory":   kpis["portfolio_days_of_inventory"],
                    "total_simulated_cogs_eur":      kpis["total_simulated_cogs_eur"],
                    "avg_expiry_wastage_rate_pct":   kpis["avg_expiry_wastage_rate_pct"],
                },
                "per_atc_code":      kpis["per_atc_code"],
                "batch_expiry":      kpis["batch_expiry_summary"],
                "turnover_note":     "Annualised inventory turnover. SIMULATED synthetic data.",
            }
        else:
            syn_olist = self._ensure_syn_olist()
            kpis = compute_olist_inventory_kpis(
                syn_olist["inventory"], syn_olist["suppliers"]
            )
            # Top 20 overstock products
            overstock = [r for r in kpis["per_product_summary"] if r.get("overstock_flag")][:20]
            return {
                "workspace":    "ecommerce",
                "data_type":    "SIMULATED",
                "kpi_summary": {
                    "portfolio_annualized_turnover":      kpis["portfolio_annualized_turnover"],
                    "portfolio_days_of_inventory":        kpis["portfolio_days_of_inventory"],
                    "median_product_annualized_turnover": kpis["median_product_annualized_turnover"],
                    "total_inventory_value_brl":          kpis["total_current_inventory_value_brl"],
                    "overstock_products":                 kpis["overstock_products"],
                    "overstock_rate_pct":                 kpis["overstock_rate_pct"],
                    "stockout_rate_pct":                  kpis["stockout_rate_pct"],
                    "avg_reorder_point":                  kpis["avg_reorder_point"],
                },
                "overstock_sample":  overstock,
                "turnover_note":     kpis["turnover_note"],
            }

    # ─── Supply Chain Dashboard ───────────────────────────────────────────

    def supply_chain_dashboard(self, domain: str = "ecommerce") -> dict:
        """Supplier performance, PO analysis, delivery efficiency."""
        olist     = self._ensure_olist()
        syn_olist = self._ensure_syn_olist()

        ops = compute_operations_kpis(
            olist["orders"], olist["items"],
            suppliers_df=syn_olist["suppliers"], po_df=syn_olist["po"],
        )
        sup_perf = ops["supplier_performance"]

        # Order status breakdown
        status_dist = ops["order_status_distribution"]

        # Monthly delivery trend
        orders = olist["orders"].copy()
        orders["purchase_date"] = pd.to_datetime(orders["order_purchase_timestamp"])
        orders["year_month"] = orders["purchase_date"].dt.to_period("M").astype(str)
        monthly_ops = orders.groupby("year_month").agg(
            total_orders=("order_id","count"),
            delivered=("order_status", lambda x: (x=="delivered").sum()),
            canceled=("order_status",  lambda x: (x=="canceled").sum()),
        ).reset_index()
        monthly_ops["delivery_rate_pct"] = (
            monthly_ops["delivered"] / monthly_ops["total_orders"] * 100
        ).round(2)

        return {
            "workspace": domain,
            "kpi_summary": {
                "on_time_delivery_rate_pct":  ops["on_time_delivery_rate_pct"],
                "avg_total_delivery_days":    ops["avg_total_delivery_days"],
                "avg_fulfillment_hours":      ops["avg_fulfillment_hours"],
                "cancellation_rate_pct":      ops["cancellation_rate_pct"],
                "avg_delay_days_late_only":   ops["avg_delay_days_late_only"],
                "sim_supplier_on_time_pct":   sup_perf.get("supplier_on_time_pct"),
                "sim_avg_lead_time_days":     sup_perf.get("avg_lead_time_days"),
            },
            "order_status_distribution": status_dist,
            "monthly_delivery_trend":    monthly_ops.to_dict("records"),
            "supplier_performance":      sup_perf,
            "data_type_delivery":        "REAL",
            "data_type_supplier":        "SIMULATED",
        }

    # ─── Pharma Dashboard ────────────────────────────────────────────────

    def pharma_dashboard(
        self,
        date_from: Optional[str] = None,
        date_to: Optional[str] = None,
    ) -> dict:
        """Drug category demand, seasonal patterns, simulated financials."""
        pharma     = self._ensure_pharma()
        syn_pharma = self._ensure_syn_pharma()

        kpis = compute_pharma_kpis(
            pharma["daily"], pharma["monthly"],
            pricing_df=syn_pharma["pricing"],
            date_from=date_from, date_to=date_to,
        )
        monthly_trends = pharma_monthly_trends(pharma["monthly"], syn_pharma["pricing"])

        # Pivot monthly trends to wide for chart
        monthly_wide = monthly_trends.pivot_table(
            index="year_month", columns="atc_code", values="quantity_sold", aggfunc="sum"
        ).reset_index()
        monthly_wide.columns = [str(c) for c in monthly_wide.columns]

        # Daily trends summary
        daily = pharma["daily"].copy()
        date_col = daily.columns[0]
        daily[date_col] = pd.to_datetime(daily[date_col])
        daily["year_month"] = daily[date_col].dt.to_period("M").astype(str)
        atc_cols = ["M01AB","M01AE","N02BA","N02BE","N05B","N05C","R03","R06"]
        daily["total"] = daily[atc_cols].sum(axis=1)
        daily_monthly = daily.groupby("year_month")["total"].sum().reset_index()

        # Seasonal: avg demand by month number
        daily["month_num"] = pd.to_datetime(daily[date_col]).dt.month
        seasonal = daily.groupby("month_num")[atc_cols].mean().round(4).reset_index()
        seasonal.columns = [str(c) for c in seasonal.columns]

        return {
            "workspace": "pharma",
            "filters": {"date_from": date_from, "date_to": date_to},
            "kpi_summary": {
                "total_units_sold":      kpis["total_all_units_sold"],
                "best_category":         kpis["best_volume_category"],
                "worst_category":        kpis["worst_volume_category"],
                "best_demand_month":     kpis["best_demand_month"],
                "best_demand_weekday":   kpis["best_demand_weekday"],
                "sim_total_revenue_eur": kpis["simulated_financials"].get("total_simulated_revenue_eur"),
                "sim_gross_margin_pct":  kpis["simulated_financials"].get("total_simulated_gross_margin_pct"),
            },
            "volume_by_atc":        kpis["volume_by_atc_code"],
            "monthly_volume_wide":  monthly_wide.to_dict("records"),
            "monthly_total_trend":  daily_monthly.to_dict("records"),
            "seasonal_avg_by_month": seasonal.to_dict("records"),
            "simulated_per_atc":    kpis["simulated_financials"].get("per_atc_code", {}),
            "data_type_volume":     "REAL",
            "data_type_financials": "SIMULATED",
        }

    # ─── Export helpers ───────────────────────────────────────────────────

    def export_to_csv(self, data: list[dict], path: Path) -> Path:
        """Export a list-of-dicts result to CSV."""
        df = pd.DataFrame(data)
        df.to_csv(path, index=False)
        return path

    def export_to_excel(self, sheets: dict[str, list[dict]], path: Path) -> Path:
        """Export multiple named sheets to an Excel workbook."""
        with pd.ExcelWriter(path, engine="openpyxl") as writer:
            for sheet_name, data in sheets.items():
                df = pd.DataFrame(data)
                safe_name = sheet_name[:31]  # Excel sheet name limit
                df.to_excel(writer, sheet_name=safe_name, index=False)
        return path


# ─── Singleton ────────────────────────────────────────────────────────────
_service = None

def get_report_service() -> ReportService:
    global _service
    if _service is None:
        _service = ReportService()
    return _service


if __name__ == "__main__":
    import json

    svc = get_report_service()

    print("Building executive dashboard...")
    exec_dash = svc.executive_dashboard()
    print(f"  Olist GMV: BRL {exec_dash['ecommerce']['total_gmv_brl']:,.2f}")
    print(f"  Orders: {exec_dash['ecommerce']['total_order_count']:,}")
    print(f"  OTD rate: {exec_dash['ecommerce']['on_time_delivery_rate_pct']}%")
    print(f"  Pharma units: {exec_dash['pharma']['total_units_sold']:,.2f}")

    print("\nBuilding sales dashboard...")
    sales = svc.sales_dashboard()
    print(f"  Top category: {list(sales['top_categories_by_gmv'].keys())[0]}")

    print("\nBuilding customer dashboard...")
    cust = svc.customer_dashboard()
    print(f"  Segments: {[r['segment'] for r in cust['rfm_segment_summary']]}")

    print("\nBuilding pharma dashboard...")
    ph = svc.pharma_dashboard()
    print(f"  Best category: {ph['kpi_summary']['best_category']}")
    print(f"  Sim revenue EUR: {ph['kpi_summary']['sim_total_revenue_eur']:,.2f}")
