"""
BizIntel AI — Report Generation Script
Runs all dashboard reporting services and exports Excel + CSV files.

Usage:
    .venv\Scripts\python.exe scripts\generate_reports.py
"""
import sys
from pathlib import Path
ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from analytics.reporting.export_service import run_all_exports

if __name__ == "__main__":
    print("BizIntel AI — Generating all dashboard reports...\n")
    run_all_exports()
