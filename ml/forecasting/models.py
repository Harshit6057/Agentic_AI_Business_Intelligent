"""
BizIntel AI — Forecasting Models
Implements Seasonal Naive, Holt-Winters, and XGBoost forecasters.
Each model exposes a consistent fit / predict / evaluate interface.

Design decisions:
- SARIMA is replaced with SARIMAX from statsmodels: more stable on 2K+ daily rows.
  Auto-order detection uses a simple grid search capped at (1,1,1)(1,1,1,7) to stay
  within CPU/16GB constraints.
- XGBoost uses lag + rolling features built by features.py.
- Holt-Winters is used for monthly/weekly data; for daily it handles seasonality=7.
- All models clip predictions to >= 0 (demand cannot be negative).
"""

from __future__ import annotations
import warnings
import numpy as np
import pandas as pd
from pathlib import Path

warnings.filterwarnings("ignore", category=FutureWarning)
warnings.filterwarnings("ignore", category=UserWarning)

from ml.forecasting.features import evaluate


# ─── Seasonal Naive (baseline) ───────────────────────────────────────────────

class SeasonalNaive:
    """Predict = value from same weekday s steps ago (default s=7)."""

    def __init__(self, season_len: int = 7):
        self.season_len = season_len
        self.name = f"SeasonalNaive(s={season_len})"
        self._history: np.ndarray | None = None

    def fit(self, y_train: np.ndarray) -> "SeasonalNaive":
        self._history = np.asarray(y_train, dtype=float)
        return self

    def predict(self, steps: int) -> np.ndarray:
        s = self.season_len
        tail = self._history[-s:] if len(self._history) >= s else self._history
        reps = int(np.ceil(steps / max(len(tail), 1)))
        return np.tile(tail, reps)[:steps].clip(0)

    def predict_in_sample(self, y: np.ndarray) -> np.ndarray:
        """Return one-step-ahead seasonal naive predictions aligned to y."""
        s   = self.season_len
        all_ = np.concatenate([self._history, y])
        preds = []
        offset = len(self._history)
        for i in range(len(y)):
            idx = offset + i - s
            preds.append(all_[idx] if idx >= 0 else 0.0)
        return np.array(preds).clip(0)


# ─── Holt-Winters ─────────────────────────────────────────────────────────────

class HoltWintersForecaster:
    """
    Wrapper around statsmodels ExponentialSmoothing.
    trend='add', seasonal='add', seasonal_periods auto-detected.
    """

    def __init__(self, seasonal_periods: int = 7):
        self.seasonal_periods = seasonal_periods
        self.name = f"HoltWinters(sp={seasonal_periods})"
        self._model = None
        self._fitted = None

    def fit(self, y_train: np.ndarray) -> "HoltWintersForecaster":
        from statsmodels.tsa.holtwinters import ExponentialSmoothing
        y = np.asarray(y_train, dtype=float).clip(0)
        # Need at least 2× season_len to fit seasonal model
        if len(y) < 2 * self.seasonal_periods:
            self.seasonal_periods = None
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            self._model = ExponentialSmoothing(
                y,
                trend="add",
                seasonal="add" if self.seasonal_periods else None,
                seasonal_periods=self.seasonal_periods,
                initialization_method="estimated",
            )
            self._fitted = self._model.fit(optimized=True)
        return self

    def predict(self, steps: int) -> np.ndarray:
        return self._fitted.forecast(steps).clip(0)

    def predict_in_sample(self, n_ahead: int = 1) -> np.ndarray:
        """Return one-step-ahead in-sample forecasts for the training data."""
        return self._fitted.fittedvalues.clip(0).values


# ─── XGBoost ─────────────────────────────────────────────────────────────────

class XGBoostForecaster:
    """
    XGBoost regressor using lag + rolling features.
    Features are built externally by features.build_features().
    """

    def __init__(self, n_estimators: int = 300, max_depth: int = 4,
                  learning_rate: float = 0.05, subsample: float = 0.8):
        import xgboost as xgb
        self.name = "XGBoost"
        self.params = dict(n_estimators=n_estimators, max_depth=max_depth,
                           learning_rate=learning_rate, subsample=subsample,
                           random_state=42, n_jobs=-1,
                           objective="reg:squarederror", tree_method="hist")
        self._model = xgb.XGBRegressor(**self.params)
        self._feature_cols: list[str] | None = None
        self._scaler = None

    def fit(self, X_train: pd.DataFrame, y_train: np.ndarray) -> "XGBoostForecaster":
        from sklearn.preprocessing import StandardScaler
        self._feature_cols = list(X_train.columns)
        self._scaler = StandardScaler()
        X_scaled = self._scaler.fit_transform(X_train.values)
        self._model.fit(X_scaled, y_train)
        return self

    def predict(self, X: pd.DataFrame) -> np.ndarray:
        X_scaled = self._scaler.transform(X[self._feature_cols].values)
        return self._model.predict(X_scaled).clip(0)

    def predict_steps(self, last_known: pd.Series, steps: int,
                       calendar_df: pd.DataFrame,
                       lags: list[int] = None, windows: list[int] = None) -> np.ndarray:
        """
        Autoregressive multi-step forecast.
        last_known: full history as a pd.Series (needed to build lags at boundary).
        calendar_df: DataFrame with date column + calendar features for the forecast horizon.
        """
        from ml.forecasting.features import add_lag_features, add_rolling_features
        if lags   is None: lags    = [1, 2, 3, 7, 14, 28]
        if windows is None: windows = [7, 14, 28]

        history = list(last_known.values.astype(float))
        preds = []

        for i in range(steps):
            row_df = calendar_df.iloc[[i]].copy()
            # Build lag features from current history
            for lag in lags:
                idx = -lag
                val = history[idx] if abs(idx) <= len(history) else 0.0
                row_df[f"target_lag{lag}"] = val
            # Build rolling features
            for w in windows:
                available = history[-w:] if len(history) >= w else history
                row_df[f"target_rmean{w}"] = float(np.mean(available)) if available else 0.0
                row_df[f"target_rstd{w}"]  = float(np.std(available))  if len(available) > 1 else 0.0

            feat_cols = [c for c in self._feature_cols if c in row_df.columns]
            pred = float(self.predict(row_df[feat_cols]))
            preds.append(max(pred, 0.0))
            history.append(pred)

        return np.array(preds)

    def feature_importance(self) -> pd.Series:
        return pd.Series(
            self._model.feature_importances_,
            index=self._feature_cols
        ).sort_values(ascending=False)
