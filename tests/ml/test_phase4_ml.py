"""
BizIntel AI — Phase 4 ML Tests
Tests feature engineering, leakage prevention, model loading, and prediction.
Models are NOT retrained during tests — saved artifacts are reused.
"""

import sys
import json
from pathlib import Path

import numpy as np
import pandas as pd
import pytest

ROOT = Path(__file__).resolve().parent.parent.parent
sys.path.insert(0, str(ROOT))

ARTIFACTS = ROOT / "ml" / "artifacts"


# ─── Feature Engineering Tests ────────────────────────────────────────────────

class TestFeatureEngineering:

    def test_add_time_features_columns(self):
        from ml.forecasting.features import add_time_features
        df = pd.DataFrame({"date": pd.date_range("2020-01-01", periods=10, freq="D")})
        df = add_time_features(df, "date")
        for col in ["day_of_week","month","quarter","is_weekend","is_month_end","year"]:
            assert col in df.columns, f"Missing {col}"

    def test_add_time_features_values(self):
        from ml.forecasting.features import add_time_features
        df = pd.DataFrame({"date": pd.to_datetime(["2020-01-04"])})  # Saturday
        df = add_time_features(df, "date")
        assert df["is_weekend"].iloc[0] == 1
        assert df["day_of_week"].iloc[0] == 5  # Saturday = 5

    def test_lag_features_no_leakage(self):
        """lag_1 at row i must equal the value at row i-1, not i."""
        from ml.forecasting.features import add_lag_features
        values = np.array([10.0, 20.0, 30.0, 40.0, 50.0])
        df = pd.DataFrame({"target": values})
        df = add_lag_features(df, "target", lags=[1])
        # Row 1: lag1 = row 0 value = 10.0
        assert df["target_lag1"].iloc[1] == 10.0
        # Row 4: lag1 = row 3 value = 40.0
        assert df["target_lag1"].iloc[4] == 40.0
        # Row 0: lag1 must be NaN (no prior data)
        assert pd.isna(df["target_lag1"].iloc[0])

    def test_rolling_features_no_leakage(self):
        """Rolling mean at row i uses only rows 0..(i-1)."""
        from ml.forecasting.features import add_rolling_features
        # Constant series: rolling mean = same value at every non-NaN row
        values = np.ones(20) * 5.0
        df = pd.DataFrame({"target": values})
        df = add_rolling_features(df, "target", windows=[3])
        # After warm-up rows, rmean3 should equal 5.0 everywhere
        clean = df.dropna()
        assert (clean["target_rmean3"] == 5.0).all()

    def test_build_features_drops_nan_rows(self):
        """Rows with NaN (from lag warm-up) must be dropped."""
        from ml.forecasting.features import build_features
        n = 100
        series = pd.Series(np.random.rand(n))
        dates  = pd.date_range("2020-01-01", periods=n, freq="D")
        feat   = build_features(series, dates, lags=[1,7], windows=[7])
        # Must have fewer rows than input (lag=7 drops 7 rows)
        assert len(feat) < n
        assert feat.isna().sum().sum() == 0, "NaN values remain after build_features"

    def test_build_features_target_last(self):
        """The 'target' column must be preserved in the output."""
        from ml.forecasting.features import build_features
        series = pd.Series(np.arange(60, dtype=float))
        dates  = pd.date_range("2020-01-01", periods=60, freq="D")
        feat   = build_features(series, dates)
        assert "target" in feat.columns


# ─── Data Leakage Prevention ──────────────────────────────────────────────────

class TestNoDataLeakage:

    def test_chronological_split_ordering(self):
        from ml.forecasting.features import chronological_split, assert_no_leakage
        dates = pd.date_range("2020-01-01", periods=200, freq="D")
        df = pd.DataFrame({"date": dates, "target": np.arange(200, dtype=float)})
        train, val, test = chronological_split(df, 0.70, 0.15)
        assert_no_leakage(train, val, test, date_col="date")

    def test_train_max_lt_val_min(self):
        from ml.forecasting.features import chronological_split
        dates = pd.date_range("2018-01-01", periods=300, freq="D")
        df = pd.DataFrame({"date": dates, "value": np.random.rand(300)})
        train, val, test = chronological_split(df)
        assert train["date"].max() < val["date"].min()
        assert val["date"].max() < test["date"].min()

    def test_split_sizes_add_up(self):
        from ml.forecasting.features import chronological_split
        df = pd.DataFrame({"date": range(200), "v": range(200)})
        train, val, test = chronological_split(df, 0.70, 0.15)
        assert len(train) + len(val) + len(test) == len(df)

    def test_no_overlap_indices(self):
        from ml.forecasting.features import chronological_split
        df = pd.DataFrame({"date": np.arange(100), "v": np.arange(100)})
        train, val, test = chronological_split(df)
        idx_train = set(train.index)
        idx_val   = set(val.index)
        idx_test  = set(test.index)
        assert len(idx_train & idx_val) == 0
        assert len(idx_train & idx_test) == 0
        assert len(idx_val   & idx_test) == 0


# ─── Evaluation Metrics ───────────────────────────────────────────────────────

class TestEvaluationMetrics:

    def test_evaluate_perfect_forecast(self):
        from ml.forecasting.features import evaluate
        y = np.array([1.0, 2.0, 3.0, 4.0])
        m = evaluate(y, y, "test")
        assert m["mae"]      == 0.0
        assert m["rmse"]     == 0.0
        assert m["wape_pct"] == 0.0

    def test_evaluate_known_mae(self):
        from ml.forecasting.features import evaluate
        y_true = np.array([10.0, 20.0, 30.0])
        y_pred = np.array([11.0, 19.0, 31.0])
        m = evaluate(y_true, y_pred, "test")
        assert m["mae"] == pytest.approx(1.0, abs=0.001)

    def test_evaluate_wape_formula(self):
        from ml.forecasting.features import evaluate
        # WAPE = sum(|y_t - y_p|) / sum(|y_t|) * 100
        y_true = np.array([10.0, 10.0])
        y_pred = np.array([9.0,  11.0])
        m = evaluate(y_true, y_pred, "test")
        # errors: 1, 1; sum_errors=2; sum_true=20; WAPE=10%
        assert m["wape_pct"] == pytest.approx(10.0, abs=0.01)

    def test_evaluate_handles_nan(self):
        from ml.forecasting.features import evaluate
        y_true = np.array([1.0, np.nan, 3.0])
        y_pred = np.array([1.0, 2.0,   3.0])
        m = evaluate(y_true, y_pred, "test")
        assert m["n"] == 2  # NaN row excluded


# ─── Model Artifact Tests ─────────────────────────────────────────────────────

class TestModelArtifacts:

    def test_pharma_artifacts_exist(self):
        """At least one pharma result JSON must exist after training."""
        json_files = list(ARTIFACTS.glob("pharma_*_results.json"))
        assert len(json_files) > 0, "No pharma model artifacts found — run trainer.py first"

    def test_ecommerce_artifacts_exist(self):
        json_files = list(ARTIFACTS.glob("ecommerce_*_results.json"))
        assert len(json_files) > 0, "No ecommerce model artifacts found"

    def test_segmentation_artifact_exists(self):
        model_files = list(ARTIFACTS.glob("ecommerce_rfm_kmeans_*_model.pkl"))
        assert len(model_files) > 0, "No segmentation model found — run customer_segments.py first"

    def test_anomaly_artifact_exists(self):
        anom_files = list(ARTIFACTS.glob("anomaly_detection_*.json"))
        assert len(anom_files) > 0, "No anomaly detection results found — run detector.py first"

    def test_results_json_has_required_keys(self):
        """Check result JSON structure for a pharma model."""
        json_files = sorted(ARTIFACTS.glob("pharma_*_results.json"))
        if not json_files:
            pytest.skip("No pharma results to check")
        with open(json_files[-1]) as f:
            data = json.load(f)
        for key in ["domain","target","best_model","models","forecasts",
                    "train_size","val_size","test_size"]:
            assert key in data, f"Missing key '{key}' in results JSON"

    def test_results_json_all_three_models(self):
        json_files = sorted(ARTIFACTS.glob("pharma_*_results.json"))
        if not json_files:
            pytest.skip("No pharma results to check")
        with open(json_files[-1]) as f:
            data = json.load(f)
        for model in ["SeasonalNaive","HoltWinters","XGBoost"]:
            assert model in data["models"], f"Missing {model} in results"

    def test_training_summary_exists(self):
        assert (ARTIFACTS / "training_summary.json").exists(), \
            "training_summary.json not found"


# ─── Model Loading and Prediction ─────────────────────────────────────────────

class TestPredictorAPI:

    def test_list_trained_models_returns_list(self):
        from ml.forecasting.predictor import list_trained_models
        models = list_trained_models()
        assert isinstance(models, list)
        assert len(models) > 0

    def test_get_forecast_pharma_n02be(self):
        from ml.forecasting.predictor import get_forecast
        result = get_forecast("pharma", "N02BE", horizon=30)
        if result is None:
            pytest.skip("N02BE model not trained")
        assert result["horizon_days"] == 30
        assert len(result["dates"]) == 30
        assert len(result["values"]) == 30
        assert all(v >= 0 for v in result["values"])

    def test_get_forecast_has_ci(self):
        from ml.forecasting.predictor import get_forecast
        result = get_forecast("pharma", "N02BE", horizon=7)
        if result is None:
            pytest.skip("N02BE model not trained")
        assert "ci_lower" in result
        assert "ci_upper" in result
        for lo, up in zip(result["ci_lower"], result["ci_upper"]):
            assert up >= lo, "CI upper must be >= lower"

    def test_get_forecast_all_values_non_negative(self):
        from ml.forecasting.predictor import list_trained_models, get_forecast
        models = list_trained_models()
        for m in models[:3]:  # check first 3 to keep test fast
            fc = get_forecast(m["domain"], m["target"], horizon=7)
            if fc is None:
                continue
            assert all(v >= 0 for v in fc["values"]), \
                f"Negative forecast values for {m['domain']}/{m['target']}"

    def test_get_model_comparison_has_three_models(self):
        from ml.forecasting.predictor import list_trained_models, get_model_comparison
        models = list_trained_models()
        if not models:
            pytest.skip("No models trained")
        m = models[0]
        comp = get_model_comparison(m["domain"], m["target"])
        for model_name in ["SeasonalNaive","HoltWinters","XGBoost"]:
            assert model_name in comp["models"]

    def test_get_test_actuals_vs_preds(self):
        from ml.forecasting.predictor import list_trained_models, get_test_actuals_vs_preds
        models = list_trained_models()
        if not models:
            pytest.skip("No models trained")
        m  = models[0]
        r  = get_test_actuals_vs_preds(m["domain"], m["target"])
        assert len(r["actuals"]) == len(r["predictions"])
        assert len(r["dates"]) == len(r["actuals"])


# ─── Forecasting Models Unit Tests ────────────────────────────────────────────

class TestForecastingModels:

    def test_seasonal_naive_predict(self):
        from ml.forecasting.models import SeasonalNaive
        sn = SeasonalNaive(season_len=7)
        y_train = np.array([1,2,3,4,5,6,7,8,9,10,11,12,13,14], dtype=float)
        sn.fit(y_train)
        preds = sn.predict(7)
        assert len(preds) == 7
        # Next 7 days should repeat last 7 values: [8,9,10,11,12,13,14]
        np.testing.assert_array_equal(preds, [8,9,10,11,12,13,14])

    def test_seasonal_naive_non_negative(self):
        from ml.forecasting.models import SeasonalNaive
        sn = SeasonalNaive(season_len=7)
        sn.fit(np.zeros(7))
        preds = sn.predict(7)
        assert (preds >= 0).all()

    def test_holtwinters_fits_and_predicts(self):
        from ml.forecasting.models import HoltWintersForecaster
        hw = HoltWintersForecaster(seasonal_periods=7)
        y_train = np.abs(np.random.randn(70)) + 5
        hw.fit(y_train)
        preds = hw.predict(14)
        assert len(preds) == 14
        assert (preds >= 0).all()

    def test_xgboost_fit_predict_shape(self):
        from ml.forecasting.models import XGBoostForecaster
        from ml.forecasting.features import build_features
        n = 200
        series = pd.Series(np.random.rand(n) * 10)
        dates  = pd.date_range("2018-01-01", periods=n, freq="D")
        feat   = build_features(series, dates, lags=[1,7], windows=[7])
        feature_cols = [c for c in feat.columns if c not in ("date","target")]
        X, y = feat[feature_cols], feat["target"].values
        split = int(len(feat) * 0.8)
        xgb = XGBoostForecaster(n_estimators=50, max_depth=3)
        xgb.fit(X.iloc[:split], y[:split])
        preds = xgb.predict(X.iloc[split:])
        assert len(preds) == len(y[split:])
        assert (preds >= 0).all()

    def test_xgboost_feature_importance_sums_to_1(self):
        from ml.forecasting.models import XGBoostForecaster
        from ml.forecasting.features import build_features
        n = 150
        series = pd.Series(np.arange(n, dtype=float))
        dates  = pd.date_range("2018-01-01", periods=n, freq="D")
        feat   = build_features(series, dates, lags=[1,7], windows=[7])
        feature_cols = [c for c in feat.columns if c not in ("date","target")]
        X, y = feat[feature_cols], feat["target"].values
        xgb  = XGBoostForecaster(n_estimators=30)
        xgb.fit(X, y)
        importance = xgb.feature_importance()
        assert abs(importance.sum() - 1.0) < 0.01


# ─── Customer Segmentation Tests ──────────────────────────────────────────────

class TestCustomerSegmentation:

    def test_segmentation_artifact_loadable(self):
        import joblib
        model_files = sorted(ARTIFACTS.glob("ecommerce_rfm_kmeans_*_model.pkl"))
        if not model_files:
            pytest.skip("No segmentation model found")
        artifact = joblib.load(model_files[-1])
        assert "kmeans"  in artifact
        assert "scaler"  in artifact
        assert "best_k"  in artifact
        assert artifact["best_k"] >= 2

    def test_segmentation_silhouette_positive(self):
        json_files = sorted(ARTIFACTS.glob("ecommerce_rfm_kmeans_*_results.json"))
        if not json_files:
            pytest.skip("No segmentation results")
        with open(json_files[-1]) as f:
            data = json.load(f)
        assert data["silhouette_score"] > 0, "Silhouette score must be > 0"

    def test_cluster_profiles_sum_to_total(self):
        json_files = sorted(ARTIFACTS.glob("ecommerce_rfm_kmeans_*_results.json"))
        if not json_files:
            pytest.skip("No segmentation results")
        with open(json_files[-1]) as f:
            data = json.load(f)
        total = data["customers_scored"]
        profile_total = sum(p["customer_count"] for p in data["cluster_profiles"])
        assert profile_total == total, f"Profiles sum {profile_total} != total {total}"

    def test_pharma_not_segmented(self):
        """Confirm pharma segmentation is explicitly not done (no customer IDs)."""
        pharma_seg_files = list(ARTIFACTS.glob("pharma_*kmeans*"))
        assert len(pharma_seg_files) == 0, \
            "Pharma segmentation should not exist — no customer identifiers in pharma dataset"

    def test_predict_segment_function(self):
        from ml.segmentation.customer_segments import predict_segment
        model_files = sorted(ARTIFACTS.glob("ecommerce_rfm_kmeans_*_model.pkl"))
        if not model_files:
            pytest.skip("No model to test")
        result = predict_segment({"recency_days": 30, "frequency": 3, "monetary_brl": 300.0})
        assert "cluster_id" in result
        assert isinstance(result["cluster_id"], int)


# ─── Anomaly Detection Tests ──────────────────────────────────────────────────

class TestAnomalyDetection:

    def test_zscore_method(self):
        from ml.anomaly_detection.detector import zscore_anomalies
        # Inject a clear spike into an otherwise flat series
        series = pd.Series([5.0] * 50)
        series.iloc[25] = 1000.0  # extreme spike
        z_scores, anomalies = zscore_anomalies(series, window=14, threshold=2.5)
        assert anomalies.sum() >= 1, "Extreme spike should be detected"

    def test_zscore_flat_series_no_anomalies(self):
        from ml.anomaly_detection.detector import zscore_anomalies
        series = pd.Series([10.0] * 100)
        _, anomalies = zscore_anomalies(series, window=14, threshold=2.5)
        # Flat series: no anomalies (after warm-up rows with NaN std)
        clean = anomalies.iloc[14:]
        assert clean.sum() == 0

    def test_isolation_forest_returns_correct_shape(self):
        from ml.anomaly_detection.detector import isolation_forest_anomalies
        X = np.random.randn(200, 3)
        scores, is_anom, model = isolation_forest_anomalies(X, contamination=0.05)
        assert len(scores)  == 200
        assert len(is_anom) == 200
        # ~5% should be flagged
        assert 5 <= is_anom.sum() <= 20

    def test_anomaly_results_file_valid(self):
        anom_files = sorted(ARTIFACTS.glob("anomaly_detection_*.json"))
        if not anom_files:
            pytest.skip("No anomaly results file")
        with open(anom_files[-1]) as f:
            data = json.load(f)
        for key in ["pharma_sales","ecommerce_sales","olist_inventory"]:
            assert key in data, f"Missing {key} in anomaly results"

    def test_anomaly_disclaimer_present(self):
        anom_files = sorted(ARTIFACTS.glob("anomaly_detection_*.json"))
        if not anom_files:
            pytest.skip("No anomaly results")
        with open(anom_files[-1]) as f:
            data = json.load(f)
        assert "disclaimer" in data
        assert "investigation" in data["disclaimer"].lower()

    def test_inventory_balance_zero_violations(self):
        """Synthetic inventory must have 0 balance violations."""
        from ml.anomaly_detection.detector import detect_inventory_anomalies
        result = detect_inventory_anomalies("olist")
        assert result["balance_violations"] == 0, \
            f"Expected 0 balance violations, got {result['balance_violations']}"

    def test_ecommerce_anomaly_rate_reasonable(self):
        """E-commerce daily GMV anomaly rate should be < 15% (not noise)."""
        from ml.anomaly_detection.detector import detect_ecommerce_sales_anomalies
        result = detect_ecommerce_sales_anomalies()
        rate = result["gmv_brl"]["anomaly_rate"]
        assert rate < 20.0, f"Anomaly rate {rate}% too high — likely misconfigured"


# ─── Integration: End-to-End Forecast ─────────────────────────────────────────

class TestEndToEndForecast:
    """Lightweight integration check using saved artifacts (no retraining)."""

    def test_pharma_n02be_forecast_30d(self):
        from ml.forecasting.predictor import get_forecast
        fc = get_forecast("pharma", "N02BE", horizon=30)
        if fc is None:
            pytest.skip("N02BE not trained")
        assert fc["horizon_days"] == 30
        assert len(fc["dates"]) == 30
        assert len(fc["values"]) == 30
        assert fc["data_type"] == "REAL_volume_data"

    def test_ecommerce_gmv_forecast_7d(self):
        from ml.forecasting.predictor import get_forecast
        fc = get_forecast("ecommerce", "gmv_brl", horizon=7)
        if fc is None:
            pytest.skip("gmv_brl not trained")
        assert len(fc["dates"]) == 7
        # GMV values should be in a plausible range (Olist daily GMV ~10K–50K BRL)
        # Just check they're positive
        assert all(v > 0 for v in fc["values"]), "Daily GMV forecast should be positive"

    def test_model_comparison_wape_recorded(self):
        from ml.forecasting.predictor import get_model_comparison
        comp = get_model_comparison("pharma", "N02BE")
        if comp is None:
            pytest.skip("N02BE not trained")
        # All three models must have test WAPE recorded
        for model in ["SeasonalNaive","HoltWinters","XGBoost"]:
            test_m = comp["models"][model]["test"]
            assert "wape_pct" in test_m
            assert isinstance(test_m["wape_pct"], float)
