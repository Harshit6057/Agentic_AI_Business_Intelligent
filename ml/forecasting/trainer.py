"""
BizIntel AI — Forecasting Trainer
Trains all three models on a given time series, selects best by validation WAPE,
evaluates on held-out test set, and saves artifacts.

Usage:
    python ml/forecasting/trainer.py          # trains all targets
    python ml/forecasting/trainer.py --target N02BE --domain pharma
    python ml/forecasting/trainer.py --target gmv_brl --domain ecommerce
"""

from __future__ import annotations
import argparse
import json
import warnings
import sys
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd
import joblib

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

from ml.forecasting.features import (
    load_pharma_daily_series, load_olist_daily_sales,
    build_features, chronological_split, assert_no_leakage,
    add_time_features, evaluate,
)
from ml.forecasting.models import SeasonalNaive, HoltWintersForecaster, XGBoostForecaster

ARTIFACTS_DIR = ROOT / "ml" / "artifacts"
ARTIFACTS_DIR.mkdir(parents=True, exist_ok=True)

ATC_CODES = ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]

FORECAST_HORIZONS = [7, 30, 90]  # days


# ─── Core training routine ────────────────────────────────────────────────────

def train_target(series: pd.Series, dates: pd.DatetimeIndex,
                  domain: str, target: str) -> dict:
    """
    Train all models on one time series. Returns a results dict with:
    - evaluation metrics on val and test
    - best model name
    - forecasts for 7/30/90 days
    - artifact paths
    """
    print(f"\n  [{domain}] {target}  ({len(series)} days)")

    # Build feature matrix
    feat_df = build_features(series, dates, lags=[1,2,3,7,14,28], windows=[7,14,28])
    feat_df["date"] = dates[len(dates) - len(feat_df):]  # realign dates

    # Splits
    train_df, val_df, test_df = chronological_split(feat_df)
    assert_no_leakage(train_df, val_df, test_df, date_col="date")

    # Raw series splits (aligned to feature-df dates)
    y_train = train_df["target"].values
    y_val   = val_df["target"].values
    y_test  = test_df["target"].values

    feature_cols = [c for c in feat_df.columns if c not in ("date", "target")]

    results = {
        "domain": domain,
        "target": target,
        "train_size": len(y_train),
        "val_size":   len(y_val),
        "test_size":  len(y_test),
        "train_dates": [str(train_df["date"].min()), str(train_df["date"].max())],
        "val_dates":   [str(val_df["date"].min()),   str(val_df["date"].max())],
        "test_dates":  [str(test_df["date"].min()),  str(test_df["date"].max())],
        "models": {},
    }

    # ── 1. Seasonal Naive ────────────────────────────────────────────────────
    sn = SeasonalNaive(season_len=7)
    # Fit uses the raw series before feature-engineering drops rows
    raw_train_len = len(y_train)
    sn.fit(y_train)
    sn_val  = sn.predict(len(y_val))
    sn_test = sn.predict(len(y_test))
    results["models"]["SeasonalNaive"] = {
        "val":  evaluate(y_val,  sn_val,  "SeasonalNaive"),
        "test": evaluate(y_test, sn_test, "SeasonalNaive"),
    }
    print(f"    SeasonalNaive  val_WAPE={results['models']['SeasonalNaive']['val']['wape_pct']:.1f}%  "
          f"test_WAPE={results['models']['SeasonalNaive']['test']['wape_pct']:.1f}%")

    # ── 2. Holt-Winters ──────────────────────────────────────────────────────
    hw = HoltWintersForecaster(seasonal_periods=7)
    hw.fit(y_train)
    hw_val  = hw.predict(len(y_val))
    hw_test = hw.predict(len(y_test))
    results["models"]["HoltWinters"] = {
        "val":  evaluate(y_val,  hw_val,  "HoltWinters"),
        "test": evaluate(y_test, hw_test, "HoltWinters"),
    }
    print(f"    HoltWinters    val_WAPE={results['models']['HoltWinters']['val']['wape_pct']:.1f}%  "
          f"test_WAPE={results['models']['HoltWinters']['test']['wape_pct']:.1f}%")

    # ── 3. XGBoost ───────────────────────────────────────────────────────────
    xgb_model = XGBoostForecaster(n_estimators=200, max_depth=4,
                                   learning_rate=0.07, subsample=0.8)
    X_train = train_df[feature_cols]
    X_val   = val_df[feature_cols]
    X_test  = test_df[feature_cols]
    xgb_model.fit(X_train, y_train)
    xgb_val  = xgb_model.predict(X_val)
    xgb_test = xgb_model.predict(X_test)
    results["models"]["XGBoost"] = {
        "val":  evaluate(y_val,  xgb_val,  "XGBoost"),
        "test": evaluate(y_test, xgb_test, "XGBoost"),
    }
    print(f"    XGBoost        val_WAPE={results['models']['XGBoost']['val']['wape_pct']:.1f}%  "
          f"test_WAPE={results['models']['XGBoost']['test']['wape_pct']:.1f}%")

    # ── Select best by validation WAPE ───────────────────────────────────────
    best_name = min(results["models"],
                    key=lambda m: results["models"][m]["val"]["wape_pct"])
    results["best_model"] = best_name
    print(f"    >>> Best: {best_name}")

    # ── Forecasts from best model ─────────────────────────────────────────────
    all_y = np.concatenate([y_train, y_val, y_test])
    forecasts = {}

    if best_name == "XGBoost":
        last_dates = pd.date_range(
            start=pd.to_datetime(test_df["date"].max()) + pd.Timedelta(days=1),
            periods=FORECAST_HORIZONS[-1], freq="D"
        )
        cal_df = pd.DataFrame({"date": last_dates})
        cal_df = add_time_features(cal_df, "date")
        last_series = pd.Series(all_y)
        for h in FORECAST_HORIZONS:
            cal_h = cal_df.iloc[:h].copy()
            preds = xgb_model.predict_steps(last_series, h, cal_h)
            forecasts[f"{h}d"] = {
                "dates":  [str(d.date()) for d in last_dates[:h]],
                "values": [round(float(v), 4) for v in preds],
            }

    elif best_name == "HoltWinters":
        hw_full = HoltWintersForecaster(seasonal_periods=7)
        hw_full.fit(all_y)
        future_preds = hw_full.predict(FORECAST_HORIZONS[-1])
        last_date = pd.to_datetime(test_df["date"].max())
        for h in FORECAST_HORIZONS:
            future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=h, freq="D")
            forecasts[f"{h}d"] = {
                "dates":  [str(d.date()) for d in future_dates],
                "values": [round(float(v), 4) for v in future_preds[:h]],
            }

    else:  # SeasonalNaive
        sn_full = SeasonalNaive(season_len=7)
        sn_full.fit(all_y)
        future_preds = sn_full.predict(FORECAST_HORIZONS[-1])
        last_date = pd.to_datetime(test_df["date"].max())
        for h in FORECAST_HORIZONS:
            future_dates = pd.date_range(last_date + pd.Timedelta(days=1), periods=h, freq="D")
            forecasts[f"{h}d"] = {
                "dates":  [str(d.date()) for d in future_dates],
                "values": [round(float(v), 4) for v in future_preds[:h]],
            }

    # Bootstrap confidence interval (±1σ from residuals on test set)
    if best_name == "XGBoost":
        residuals = y_test - xgb_test
    elif best_name == "HoltWinters":
        residuals = y_test - hw_test
    else:
        residuals = y_test - sn_test
    ci_std = float(np.std(residuals))
    for h_key in forecasts:
        vals = np.array(forecasts[h_key]["values"])
        forecasts[h_key]["ci_lower"] = [round(max(0.0, v - ci_std), 4) for v in vals]
        forecasts[h_key]["ci_upper"] = [round(v + ci_std, 4) for v in vals]
    forecasts["ci_note"] = "±1σ from bootstrap residuals on held-out test set"

    results["forecasts"]  = forecasts
    results["ci_std"]     = round(ci_std, 4)

    # Test-set actuals vs best-model predictions (for dashboard)
    if best_name == "XGBoost":
        best_test_preds = xgb_test
    elif best_name == "HoltWinters":
        best_test_preds = hw_test
    else:
        best_test_preds = sn_test

    results["test_actuals"]     = [round(float(v), 4) for v in y_test]
    results["test_predictions"] = [round(float(v), 4) for v in best_test_preds]
    results["test_dates"]       = [str(d) for d in test_df["date"]]

    # ── Save artifacts ────────────────────────────────────────────────────────
    ts   = datetime.now().strftime("%Y%m%d")
    slug = f"{domain}_{target}_{ts}"

    # Save XGBoost model (always save even if not best — useful for API)
    xgb_path = ARTIFACTS_DIR / f"{slug}_xgboost.pkl"
    joblib.dump({"model": xgb_model, "feature_cols": feature_cols}, xgb_path)

    # Save HW model
    hw_path = ARTIFACTS_DIR / f"{slug}_holtwinters.pkl"
    joblib.dump(hw, hw_path)

    # Save results JSON
    json_path = ARTIFACTS_DIR / f"{slug}_results.json"
    with open(json_path, "w") as f:
        json.dump(results, f, indent=2, default=str)

    results["artifact_xgboost"]    = str(xgb_path)
    results["artifact_holtwinters"] = str(hw_path)
    results["artifact_results"]    = str(json_path)
    results["trained_at"]          = ts

    return results


# ─── Pharma training ──────────────────────────────────────────────────────────

def train_pharma(targets: list[str] = None) -> dict:
    if targets is None:
        targets = ATC_CODES
    daily = load_pharma_daily_series()
    all_results = {}
    for code in targets:
        if code not in daily.columns:
            continue
        series = daily[code].astype(float)
        dates  = pd.to_datetime(daily["date"])
        try:
            r = train_target(series, dates, "pharma", code)
            all_results[code] = r
        except Exception as e:
            print(f"    ERROR training {code}: {e}")
            all_results[code] = {"error": str(e)}
    return all_results


# ─── Olist training ───────────────────────────────────────────────────────────

def train_ecommerce(targets: list[str] = None) -> dict:
    if targets is None:
        targets = ["gmv_brl", "order_count"]
    daily = load_olist_daily_sales()
    all_results = {}
    for col in targets:
        if col not in daily.columns:
            continue
        series = daily[col].astype(float)
        dates  = pd.to_datetime(daily["date"])
        try:
            r = train_target(series, dates, "ecommerce", col)
            all_results[col] = r
        except Exception as e:
            print(f"    ERROR training {col}: {e}")
            all_results[col] = {"error": str(e)}
    return all_results


# ─── Main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--domain", choices=["pharma","ecommerce","all"], default="all")
    parser.add_argument("--target", default=None,
                        help="Specific target (ATC code or 'gmv_brl'/'order_count')")
    args = parser.parse_args()

    print("BizIntel AI — Demand Forecasting Trainer")
    print("=" * 50)

    all_results = {}

    if args.domain in ("pharma", "all"):
        targets = [args.target] if args.target and args.target in ATC_CODES else None
        print("\nTraining pharma models...")
        ph_results = train_pharma(targets)
        all_results.update({f"pharma_{k}": v for k, v in ph_results.items()})

    if args.domain in ("ecommerce", "all"):
        ec_targets = ["ecommerce"] if not args.target else [args.target]
        valid_ec = [t for t in (["gmv_brl", "order_count"] if not args.target else [args.target])
                    if t in ["gmv_brl", "order_count"]]
        if valid_ec:
            print("\nTraining e-commerce models...")
            ec_results = train_ecommerce(valid_ec)
            all_results.update({f"ecommerce_{k}": v for k, v in ec_results.items()})

    # Summary
    print("\n" + "=" * 50)
    print("TRAINING SUMMARY")
    print("=" * 50)
    for key, r in all_results.items():
        if "error" in r:
            print(f"  {key}: ERROR — {r['error']}")
        else:
            best = r.get("best_model", "?")
            test_metrics = r["models"].get(best, {}).get("test", {})
            print(f"  {key:<35} best={best:<14} "
                  f"MAE={test_metrics.get('mae','?'):.3f}  "
                  f"WAPE={test_metrics.get('wape_pct','?'):.1f}%")

    # Save combined summary
    summary_path = ARTIFACTS_DIR / "training_summary.json"
    with open(summary_path, "w") as f:
        json.dump(all_results, f, indent=2, default=str)
    print(f"\nSummary saved → {summary_path}")


if __name__ == "__main__":
    main()
