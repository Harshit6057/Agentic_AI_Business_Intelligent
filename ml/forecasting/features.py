"""
BizIntel AI — Forecasting Feature Engineering
Builds lag, rolling-average, and calendar features from a time series.
No data leakage: all features are computed from t-1 or earlier.
"""

from __future__ import annotations
import pandas as pd
import numpy as np
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent.parent

ATC_CODES = ["M01AB", "M01AE", "N02BA", "N02BE", "N05B", "N05C", "R03", "R06"]

# ─── Data loaders ─────────────────────────────────────────────────────────────

def load_pharma_daily_series() -> pd.DataFrame:
    """Return long-format daily pharma sales with consistent date index."""
    path = ROOT / "data" / "raw" / "pharma" / "salesdaily.csv"
    df = pd.read_csv(path, low_memory=False)
    date_col = df.columns[0]
    df[date_col] = pd.to_datetime(df[date_col])
    df = df.rename(columns={date_col: "date"})
    df = df.sort_values("date").reset_index(drop=True)
    # Ensure complete date range
    full_range = pd.date_range(df["date"].min(), df["date"].max(), freq="D")
    df = df.set_index("date").reindex(full_range).rename_axis("date").reset_index()
    # Fill any gaps with 0 (legitimate 0-sale days, not missing data)
    for col in ATC_CODES:
        if col in df.columns:
            df[col] = df[col].fillna(0.0)
    return df


def load_olist_daily_sales() -> pd.DataFrame:
    """Return daily total GMV and order count from delivered Olist orders."""
    items_path  = ROOT / "data" / "raw" / "olist" / "olist_order_items_dataset.csv"
    orders_path = ROOT / "data" / "raw" / "olist" / "olist_orders_dataset.csv"
    items  = pd.read_csv(items_path,  low_memory=False)
    orders = pd.read_csv(orders_path, low_memory=False,
                          parse_dates=["order_purchase_timestamp"])
    delivered = orders[orders["order_status"] == "delivered"].copy()
    delivered["date"] = delivered["order_purchase_timestamp"].dt.normalize()
    item_del = items.merge(delivered[["order_id", "date"]], on="order_id", how="inner")
    daily = item_del.groupby("date").agg(
        gmv_brl=("price", "sum"),
        order_count=("order_id", "nunique"),
        item_count=("order_item_id", "count"),
    ).reset_index()
    full_range = pd.date_range(daily["date"].min(), daily["date"].max(), freq="D")
    daily = daily.set_index("date").reindex(full_range).rename_axis("date").reset_index()
    daily[["gmv_brl", "order_count", "item_count"]] = (
        daily[["gmv_brl", "order_count", "item_count"]].fillna(0)
    )
    return daily.sort_values("date").reset_index(drop=True)


# ─── Feature engineering ──────────────────────────────────────────────────────

def add_time_features(df: pd.DataFrame, date_col: str = "date") -> pd.DataFrame:
    """Add calendar features: day_of_week, month, quarter, is_weekend, etc."""
    df = df.copy()
    dt = pd.to_datetime(df[date_col])
    df["day_of_week"]  = dt.dt.dayofweek          # 0=Mon…6=Sun
    df["month"]        = dt.dt.month
    df["quarter"]      = dt.dt.quarter
    df["day_of_month"] = dt.dt.day
    df["week_of_year"] = dt.dt.isocalendar().week.astype(int)
    df["is_weekend"]   = (dt.dt.dayofweek >= 5).astype(int)
    df["is_month_end"] = dt.dt.is_month_end.astype(int)
    df["year"]         = dt.dt.year
    return df


def add_lag_features(df: pd.DataFrame, target_col: str,
                      lags: list[int] = None) -> pd.DataFrame:
    """
    Add lag features strictly from t-1 or earlier (no leakage).
    NaN rows introduced at the start are dropped by the caller after all features are built.
    """
    if lags is None:
        lags = [1, 2, 3, 7, 14, 28]
    df = df.copy()
    for lag in lags:
        df[f"{target_col}_lag{lag}"] = df[target_col].shift(lag)
    return df


def add_rolling_features(df: pd.DataFrame, target_col: str,
                          windows: list[int] = None) -> pd.DataFrame:
    """
    Add rolling mean and std, shifted by 1 to prevent leakage.
    rolling(w).mean() at position t uses [t-w … t-1].
    """
    if windows is None:
        windows = [7, 14, 28]
    df = df.copy()
    for w in windows:
        df[f"{target_col}_rmean{w}"] = df[target_col].shift(1).rolling(w, min_periods=max(1, w//2)).mean()
        df[f"{target_col}_rstd{w}"]  = df[target_col].shift(1).rolling(w, min_periods=max(1, w//2)).std().fillna(0)
    return df


def build_features(series: pd.Series, date_index: pd.DatetimeIndex,
                    lags: list[int] = None, windows: list[int] = None) -> pd.DataFrame:
    """
    Full feature pipeline for a single numeric time series.
    Returns a DataFrame with all features; rows with NaN (from lags) dropped.
    The target column is preserved as the last column.
    """
    if lags   is None: lags    = [1, 2, 3, 7, 14, 28]
    if windows is None: windows = [7, 14, 28]

    df = pd.DataFrame({"date": date_index, "target": series.values})
    df = add_time_features(df, "date")
    df = add_lag_features(df, "target", lags=lags)
    df = add_rolling_features(df, "target", windows=windows)
    df = df.dropna().reset_index(drop=True)
    return df


# ─── Train/val/test split ─────────────────────────────────────────────────────

def chronological_split(df: pd.DataFrame,
                          train_frac: float = 0.70,
                          val_frac:   float = 0.15
                          ) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """
    Chronological split with no shuffling.
    Returns (train, val, test) DataFrames.
    Train / val / test = 70% / 15% / 15% by default.
    """
    n = len(df)
    t1 = int(n * train_frac)
    t2 = int(n * (train_frac + val_frac))
    return df.iloc[:t1].copy(), df.iloc[t1:t2].copy(), df.iloc[t2:].copy()


def assert_no_leakage(train: pd.DataFrame, val: pd.DataFrame,
                       test: pd.DataFrame, date_col: str = "date") -> None:
    """Raise if any temporal overlap exists between splits."""
    train_max = pd.to_datetime(train[date_col]).max()
    val_min   = pd.to_datetime(val[date_col]).min()
    val_max   = pd.to_datetime(val[date_col]).max()
    test_min  = pd.to_datetime(test[date_col]).min()
    assert train_max < val_min,  f"Leakage: train ends {train_max} but val starts {val_min}"
    assert val_max   < test_min, f"Leakage: val ends {val_max} but test starts {test_min}"


# ─── Evaluation metrics ───────────────────────────────────────────────────────

def evaluate(y_true: np.ndarray, y_pred: np.ndarray,
             model_name: str = "") -> dict:
    """Compute MAE, RMSE, WAPE. All inputs must be aligned arrays."""
    y_true = np.asarray(y_true, dtype=float)
    y_pred = np.asarray(y_pred, dtype=float)
    mask   = np.isfinite(y_true) & np.isfinite(y_pred)
    y_true, y_pred = y_true[mask], y_pred[mask]

    mae  = float(np.mean(np.abs(y_true - y_pred)))
    rmse = float(np.sqrt(np.mean((y_true - y_pred) ** 2)))
    denom = float(np.sum(np.abs(y_true)))
    wape = float(np.sum(np.abs(y_true - y_pred)) / denom * 100) if denom > 0 else float("nan")

    return {
        "model":    model_name,
        "n":        int(len(y_true)),
        "mae":      round(mae,  4),
        "rmse":     round(rmse, 4),
        "wape_pct": round(wape, 2),
    }
