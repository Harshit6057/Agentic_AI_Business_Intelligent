"""
BizIntel AI — Export Service
Generates Excel workbooks and CSVs for all six dashboards.
Reuses ReportService for data; writes openpyxl-formatted files.

Usage:
    .venv\Scripts\python.exe scripts\generate_reports.py
Or imported by FastAPI endpoint (Phase 8).
"""

from __future__ import annotations
import sys
from pathlib import Path
from datetime import datetime
from typing import Optional

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

try:
    from openpyxl import Workbook
    from openpyxl.styles import (
        PatternFill, Font, Alignment, Border, Side, numbers
    )
    from openpyxl.utils import get_column_letter
    HAS_OPENPYXL = True
except ImportError:
    HAS_OPENPYXL = False

from analytics.reporting.report_service import get_report_service

REPORTS_DIR = ROOT / "data" / "reports"
REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ─── Colour palette ──────────────────────────────────────────────────────────

HEADER_FILL   = PatternFill("solid", fgColor="1F4E79")  # dark navy
SUBHDR_FILL   = PatternFill("solid", fgColor="2E75B6")  # medium blue
REAL_FILL     = PatternFill("solid", fgColor="E2EFDA")  # light green
SIM_FILL      = PatternFill("solid", fgColor="FFF2CC")  # light amber
WHITE_FILL    = PatternFill("solid", fgColor="FFFFFF")
HEADER_FONT   = Font(color="FFFFFF", bold=True, name="Calibri", size=11)
NORMAL_FONT   = Font(name="Calibri", size=10)
BOLD_FONT     = Font(name="Calibri", size=10, bold=True)
THIN          = Side(style="thin", color="BFBFBF")
THIN_BORDER   = Border(left=THIN, right=THIN, top=THIN, bottom=THIN)
CENTER        = Alignment(horizontal="center", vertical="center")
RIGHT         = Alignment(horizontal="right")


def _apply_header(ws, row: int, columns: list[str]) -> None:
    for col_idx, col_name in enumerate(columns, 1):
        cell = ws.cell(row=row, column=col_idx, value=col_name)
        cell.fill   = HEADER_FILL
        cell.font   = HEADER_FONT
        cell.border = THIN_BORDER
        cell.alignment = CENTER


def _write_df(ws, df: pd.DataFrame, start_row: int = 1,
               sim_cols: list[str] = None) -> None:
    """Write a DataFrame to a worksheet with formatting."""
    if not HAS_OPENPYXL:
        return
    sim_cols = sim_cols or []
    _apply_header(ws, start_row, list(df.columns))

    for r_idx, row in enumerate(df.itertuples(index=False), start_row + 1):
        for c_idx, (col_name, value) in enumerate(zip(df.columns, row), 1):
            cell = ws.cell(row=r_idx, column=c_idx, value=value)
            cell.font   = NORMAL_FONT
            cell.border = THIN_BORDER
            if col_name in sim_cols:
                cell.fill = SIM_FILL
            else:
                cell.fill = REAL_FILL if r_idx % 2 == 0 else WHITE_FILL
            if isinstance(value, float):
                cell.alignment = RIGHT

    # Auto-width
    for col_idx, col_name in enumerate(df.columns, 1):
        col_letter = get_column_letter(col_idx)
        max_len = max(len(str(col_name)),
                       df.iloc[:, col_idx-1].astype(str).str.len().max() if len(df) else 0)
        ws.column_dimensions[col_letter].width = min(max_len + 4, 40)


def _add_disclaimer(ws, row: int, text: str, is_simulated: bool = False) -> None:
    cell = ws.cell(row=row, column=1, value=text)
    cell.font = Font(name="Calibri", size=9, italic=True,
                     color="C00000" if is_simulated else "595959")


# ─── Individual report generators ────────────────────────────────────────────

def build_executive_report(svc, date_from=None, date_to=None) -> pd.ExcelFile:
    """Executive dashboard workbook."""
    if not HAS_OPENPYXL:
        return None

    dash = svc.executive_dashboard(date_from=date_from, date_to=date_to)
    wb = Workbook()
    ws = wb.active
    ws.title = "Executive KPIs"

    # Title
    ws["A1"] = "BizIntel AI — Executive Dashboard"
    ws["A1"].font = Font(name="Calibri", size=14, bold=True)
    ws["A2"] = f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M')} | Filters: {date_from or 'All'} → {date_to or 'All'}"
    ws["A2"].font = Font(name="Calibri", size=10, italic=True, color="595959")

    # E-Commerce KPIs
    ws["A4"] = "E-COMMERCE KPIs (REAL DATA)"
    ws["A4"].font = BOLD_FONT
    ws["A4"].fill = SUBHDR_FILL
    ws["A4"].font = Font(color="FFFFFF", bold=True)

    ec = dash["ecommerce"]
    ec_rows = [
        ("Total GMV (BRL)",                   ec["total_gmv_brl"],        "REAL"),
        ("Total Orders",                       ec["total_order_count"],     "REAL"),
        ("Average Order Value (BRL)",          ec["aov_brl"],              "REAL"),
        ("GMV MoM Growth %",                   ec["gmv_mom_pct"],          "REAL"),
        ("On-Time Delivery Rate %",            ec["on_time_delivery_rate_pct"], "REAL"),
        ("Order Cancellation Rate %",          ec["cancellation_rate_pct"], "REAL"),
        ("Avg Review Score (1-5)",             ec["avg_review_score"],     "REAL"),
        ("NPS Proxy",                          ec["nps_proxy"],            "REAL"),
        ("Repeat Purchase Rate %",             ec["repeat_purchase_rate_pct"], "REAL"),
        ("Simulated Gross Profit (BRL)",       ec["sim_gross_profit_brl"], "SIMULATED"),
        ("Simulated Gross Margin %",           ec["sim_gross_margin_pct"], "SIMULATED"),
    ]
    ws["A5"] = "KPI"; ws["B5"] = "Value"; ws["C5"] = "Data Type"
    for cell in [ws["A5"], ws["B5"], ws["C5"]]:
        cell.fill = HEADER_FILL; cell.font = HEADER_FONT; cell.border = THIN_BORDER
    for i, (name, val, dtype) in enumerate(ec_rows, 6):
        ws.cell(i, 1, name).border = THIN_BORDER
        ws.cell(i, 2, val).border  = THIN_BORDER
        ws.cell(i, 3, dtype).border= THIN_BORDER
        if dtype == "SIMULATED":
            for c in range(1, 4):
                ws.cell(i, c).fill = SIM_FILL

    # Pharma KPIs
    ph = dash["pharma"]
    row_offset = 6 + len(ec_rows) + 2
    ws.cell(row_offset, 1, "PHARMACEUTICAL KPIs").font = Font(bold=True)
    ws.cell(row_offset, 1).fill = SUBHDR_FILL
    ws.cell(row_offset, 1).font = Font(color="FFFFFF", bold=True)
    ph_rows = [
        ("Total Units Sold (all categories)", ph["total_units_sold"],    "REAL"),
        ("Best Volume Category",              ph["best_category"],       "REAL"),
        ("Best Demand Month",                 ph["best_demand_month"],   "REAL"),
        ("Simulated Revenue (EUR)",           ph["sim_total_revenue_eur"], "SIMULATED"),
        ("Simulated Gross Margin %",          ph["sim_gross_margin_pct"], "SIMULATED"),
    ]
    hrow = row_offset + 1
    ws.cell(hrow, 1, "KPI").fill = HEADER_FILL; ws.cell(hrow, 1).font = HEADER_FONT
    ws.cell(hrow, 2, "Value").fill = HEADER_FILL; ws.cell(hrow, 2).font = HEADER_FONT
    ws.cell(hrow, 3, "Data Type").fill = HEADER_FILL; ws.cell(hrow, 3).font = HEADER_FONT
    for i, (name, val, dtype) in enumerate(ph_rows, hrow + 1):
        ws.cell(i, 1, name).border = THIN_BORDER
        ws.cell(i, 2, val).border  = THIN_BORDER
        ws.cell(i, 3, dtype).border= THIN_BORDER
        if dtype == "SIMULATED":
            for c in range(1, 4):
                ws.cell(i, c).fill = SIM_FILL

    # Monthly trend sheet
    ws2 = wb.create_sheet("Monthly Trend")
    trend_df = pd.DataFrame(dash["monthly_trend_sparkline"])
    if not trend_df.empty:
        _write_df(ws2, trend_df)
        ws2.cell(1, 1, "Monthly GMV Trend (last 12 months — REAL)")
        _add_disclaimer(ws2, len(trend_df) + 3, "Source: olist_order_items + olist_orders (delivered orders only)")

    ws.column_dimensions["A"].width = 38
    ws.column_dimensions["B"].width = 20
    ws.column_dimensions["C"].width = 15
    return wb


def build_sales_report(svc, date_from=None, date_to=None) -> "Workbook":
    if not HAS_OPENPYXL:
        return None
    dash = svc.sales_dashboard(date_from=date_from, date_to=date_to)
    wb = Workbook()

    # Sheet 1: Monthly trend
    ws1 = wb.active; ws1.title = "Monthly Trend"
    df1 = pd.DataFrame(dash["monthly_trend"])
    sim_cols = ["sim_gross_profit_brl"] if "sim_gross_profit_brl" in df1.columns else []
    _write_df(ws1, df1, sim_cols=sim_cols)
    _add_disclaimer(ws1, len(df1) + 3,
                     "GMV columns: REAL. Columns prefixed 'sim_': SIMULATED synthetic cost data.", True)

    # Sheet 2: Category revenue
    ws2 = wb.create_sheet("Category Revenue")
    df2 = pd.DataFrame(dash["category_revenue"])
    _write_df(ws2, df2)

    # Sheet 3: Payment types
    ws3 = wb.create_sheet("Payment Types")
    df3 = pd.DataFrame([{"payment_type": k, "total_brl": v}
                          for k, v in dash["payment_types"].items()])
    _write_df(ws3, df3)

    return wb


def build_customer_report(svc) -> "Workbook":
    if not HAS_OPENPYXL:
        return None
    dash = svc.customer_dashboard()
    wb = Workbook()

    # Sheet 1: Segment summary
    ws1 = wb.active; ws1.title = "RFM Segments"
    df1 = pd.DataFrame(dash["rfm_segment_summary"])
    _write_df(ws1, df1)
    _add_disclaimer(ws1, len(df1) + 3, "REAL data. CLV is ESTIMATED.")

    # Sheet 2: Cohort retention
    ws2 = wb.create_sheet("Cohort Retention")
    ret = dash["cohort_retention_matrix"]
    if ret:
        cohort_df = pd.DataFrame(ret).T.reset_index().rename(columns={"index": "cohort_month"})
        _write_df(ws2, cohort_df)
        _add_disclaimer(ws2, len(cohort_df) + 3, "Values = % of cohort still purchasing. REAL data.")

    # Sheet 3: Review scores
    ws3 = wb.create_sheet("Review Distribution")
    rev_df = pd.DataFrame([
        {"review_score": k, "count": v}
        for k, v in dash["review_score_distribution"].items()
    ])
    _write_df(ws3, rev_df)

    return wb


def build_inventory_report(svc, domain: str = "ecommerce") -> "Workbook":
    if not HAS_OPENPYXL:
        return None
    dash = svc.inventory_dashboard(domain=domain)
    wb = Workbook()

    ws1 = wb.active; ws1.title = f"Inventory KPIs ({domain})"
    kpi_rows = [{"KPI": k, "Value": str(v), "Data Type": "SIMULATED"}
                 for k, v in dash["kpi_summary"].items()]
    _write_df(ws1, pd.DataFrame(kpi_rows), sim_cols=["Value"])
    _add_disclaimer(ws1, len(kpi_rows) + 3, dash.get("turnover_note", ""), True)

    if domain == "pharma" and dash.get("per_atc_code"):
        ws2 = wb.create_sheet("Per ATC Code")
        _write_df(ws2, pd.DataFrame(dash["per_atc_code"]),
                   sim_cols=["total_cogs", "avg_inv_value", "annualized_turnover"])

    if domain == "ecommerce" and dash.get("overstock_sample"):
        ws2 = wb.create_sheet("Overstock Sample")
        _write_df(ws2, pd.DataFrame(dash["overstock_sample"]))

    return wb


def build_pharma_report(svc, date_from=None, date_to=None) -> "Workbook":
    if not HAS_OPENPYXL:
        return None
    dash = svc.pharma_dashboard(date_from=date_from, date_to=date_to)
    wb = Workbook()

    # KPIs
    ws1 = wb.active; ws1.title = "Pharma KPIs"
    kpi_rows = [{"KPI": k, "Value": str(v),
                  "Data Type": "REAL" if "sim" not in k else "SIMULATED"}
                 for k, v in dash["kpi_summary"].items()]
    sim_cols = [r["KPI"] for r in kpi_rows if r["Data Type"] == "SIMULATED"]
    _write_df(ws1, pd.DataFrame(kpi_rows))

    # Monthly volume
    ws2 = wb.create_sheet("Monthly Volume")
    _write_df(ws2, pd.DataFrame(dash["monthly_volume_wide"]))
    _add_disclaimer(ws2, len(dash["monthly_volume_wide"]) + 3, "REAL sales volume data (packs/units).")

    # Seasonal patterns
    ws3 = wb.create_sheet("Seasonal Patterns")
    _write_df(ws3, pd.DataFrame(dash["seasonal_avg_by_month"]))

    return wb


# ─── Main export runner ───────────────────────────────────────────────────────

def run_all_exports():
    if not HAS_OPENPYXL:
        print("WARNING: openpyxl not installed — skipping Excel exports.")
        print("Install with: .venv\\Scripts\\python.exe -m pip install openpyxl")
        # Still export CSVs
        svc = get_report_service()
        _csv_exports(svc)
        return

    svc = get_report_service()
    ts  = datetime.now().strftime("%Y%m%d")

    reports = [
        ("executive_dashboard",    build_executive_report(svc),         f"executive_{ts}.xlsx"),
        ("sales_dashboard",        build_sales_report(svc),              f"sales_{ts}.xlsx"),
        ("customer_dashboard",     build_customer_report(svc),           f"customer_{ts}.xlsx"),
        ("inventory_ecommerce",    build_inventory_report(svc,"ecommerce"), f"inventory_ec_{ts}.xlsx"),
        ("inventory_pharma",       build_inventory_report(svc,"pharma"), f"inventory_ph_{ts}.xlsx"),
        ("pharma_dashboard",       build_pharma_report(svc),             f"pharma_{ts}.xlsx"),
    ]

    for name, wb, filename in reports:
        if wb is not None:
            path = REPORTS_DIR / filename
            wb.save(path)
            print(f"  Saved {name}: {path.name}")

    _csv_exports(svc)
    print("All exports complete.")


def _csv_exports(svc):
    """Always export CSV regardless of openpyxl availability."""
    ts = datetime.now().strftime("%Y%m%d")

    dash = svc.executive_dashboard()
    pd.DataFrame(dash["monthly_trend_sparkline"]).to_csv(
        REPORTS_DIR / f"monthly_trend_{ts}.csv", index=False
    )
    ph_dash = svc.pharma_dashboard()
    pd.DataFrame(ph_dash["monthly_volume_wide"]).to_csv(
        REPORTS_DIR / f"pharma_monthly_{ts}.csv", index=False
    )
    cust_dash = svc.customer_dashboard()
    pd.DataFrame(cust_dash["rfm_segment_summary"]).to_csv(
        REPORTS_DIR / f"rfm_segments_{ts}.csv", index=False
    )
    sales_dash = svc.sales_dashboard()
    pd.DataFrame(sales_dash["category_revenue"]).to_csv(
        REPORTS_DIR / f"category_revenue_{ts}.csv", index=False
    )
    print("  CSV exports saved.")


if __name__ == "__main__":
    run_all_exports()
