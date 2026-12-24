"""
BizIntel AI — Forecasting Predictor (Inference API)
Loads saved model artifacts and returns predictions.
Designed for FastAPI and LangGraph tool use.
"""

from __future__ import annotations
import json
from pathlib import Path
from typing import Optional

import numpy as np
import pandas as pd
import joblib

ROOT       = Path(__file__).resolve().parent.parent.parent
ARTIFACTS  = ROOT / "ml" / "artifacts"


def list_trained_models() -> list[dict]:
    """List all saved model result JSON files with key metadata."""
    results = []
    for p in sorted(ARTIFACTS.glob("*_results.json")):
        try:
            with open(p) as f:
                data = json.load(f)
            results.append({
                "file":        p.name,
                "domain":      data.get("domain"),
                "target":      data.get("target"),
                "best_model":  data.get("best_model"),
                "trained_at":  data.get("trained_at"),
                "test_metrics": data["models"].get(data["best_model"], {}).get("test", {}),
            })
        except Exception:
            pass
    return results


def load_forecast_results(domain: str, target: str) -> Optional[dict]:
    """
    Load the most recent results JSON for a given domain + target.
    Returns None if not found.
    """
    pattern = f"{domain}_{target}_*_results.json"
    files = sorted(ARTIFACTS.glob(pattern))
    if not files:
        return None
    with open(files[-1]) as f:
        return json.load(f)


def get_forecast(domain: str, target: str,
                  horizon: int = 30) -> Optional[dict]:
    """
    Return forecast for the requested horizon from saved results.
    horizon must be one of 7, 30, or 90.

    Returns dict with:
        domain, target, horizon, best_model, dates, values, ci_lower, ci_upper
    or None if model not trained.
    """
    data = load_forecast_results(domain, target)
    if data is None:
        return None

    h_key = f"{horizon}d"
    if h_key not in data.get("forecasts", {}):
        # Try nearest available
        available = [int(k[:-1]) for k in data["forecasts"] if k.endswith("d") and k[:-1].isdigit()]
        if not available:
            return None
        horizon = min(available, key=lambda x: abs(x - horizon))
        h_key   = f"{horizon}d"

    fc = data["forecasts"][h_key]
    return {
        "domain":     domain,
        "target":     target,
        "horizon_days": horizon,
        "best_model": data.get("best_model"),
        "trained_at": data.get("trained_at"),
        "dates":      fc["dates"],
        "values":     fc["values"],
        "ci_lower":   fc.get("ci_lower"),
        "ci_upper":   fc.get("ci_upper"),
        "ci_note":    data["forecasts"].get("ci_note"),
        "test_metrics": data["models"].get(data["best_model"], {}).get("test", {}),
        "data_type":  "REAL_volume_data" if domain == "pharma" else "REAL_gmv_data",
    }


def get_model_comparison(domain: str, target: str) -> Optional[dict]:
    """
    Return val + test metrics for all three models on a given target.
    Useful for dashboard model comparison table.
    """
    data = load_forecast_results(domain, target)
    if data is None:
        return None
    return {
        "domain":      domain,
        "target":      target,
        "best_model":  data.get("best_model"),
        "train_dates": data.get("train_dates"),
        "val_dates":   data.get("val_dates"),
        "test_dates":  data.get("test_dates"),
        "train_size":  data.get("train_size"),
        "val_size":    data.get("val_size"),
        "test_size":   data.get("test_size"),
        "models":      data.get("models", {}),
    }


def get_test_actuals_vs_preds(domain: str, target: str) -> Optional[dict]:
    """Return test-set actuals vs best-model predictions for dashboard chart."""
    data = load_forecast_results(domain, target)
    if data is None:
        return None
    return {
        "domain":      domain,
        "target":      target,
        "best_model":  data.get("best_model"),
        "dates":       data.get("test_dates", []),
        "actuals":     data.get("test_actuals", []),
        "predictions": data.get("test_predictions", []),
    }


if __name__ == "__main__":
    models = list_trained_models()
    if not models:
        print("No trained models found. Run ml/forecasting/trainer.py first.")
    else:
        print(f"Found {len(models)} trained model(s):\n")
        for m in models:
            test = m.get("test_metrics", {})
            print(f"  {m['domain']:<12} {m['target']:<10} "
                  f"best={m['best_model']:<14} "
                  f"MAE={test.get('mae','?')}  WAPE={test.get('wape_pct','?')}%")
