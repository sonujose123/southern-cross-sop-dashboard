"""Demand forecasting: backtest comparison + forward forecast.

Three approaches are compared per SKU (national weekly demand), plus a
Random Forest on lag features:

1. Seasonal Naive   - repeat the same week last year (52-week lag).
2. Moving Average   - mean of the last 4 weeks held flat.
3. Holt-Winters     - Exponential Smoothing (additive trend, damped,
                      additive seasonality, 52-week period).
4. Random Forest    - lag-feature regression (recursive multi-step).

Protocol (chronological, no leakage):
- Train on all but the most recent VALIDATION_WEEKS (13) weeks.
- Score all models on that 13-week hold-out (WAPE primary).
- Refit the winner per SKU on full history, forecast FORECAST_WEEKS ahead.

Uncertainty band: derived from hold-out residuals of the selected model
(80% interval approx. +/- 1.28 * RMSE_holdout). Documented approximation,
not a full predictive distribution.
"""

from __future__ import annotations

import warnings

import numpy as np
import pandas as pd

from src import config
from src.metrics import evaluate

warnings.filterwarnings("ignore")

MODEL_NAMES = ["Seasonal Naive", "Moving Average (4wk)", "Holt-Winters", "Random Forest"]
SEASONAL_PERIOD = 52
MA_WINDOW = 4
_RF_LAGS = [1, 2, 4, 8, 13, 26, 52]


def forecast_seasonal_naive(series: pd.Series, horizon: int) -> np.ndarray:
    y = np.asarray(series, dtype=float)
    if len(y) == 0:
        return np.zeros(horizon)
    if len(y) >= SEASONAL_PERIOD:
        base = y[-SEASONAL_PERIOD:]
        out = np.array([base[i % SEASONAL_PERIOD] for i in range(horizon)])
    else:
        out = np.full(horizon, y.mean())
    return np.clip(out, 0, None)


def forecast_moving_average(series: pd.Series, window: int = MA_WINDOW, horizon: int = 8) -> np.ndarray:
    y = np.asarray(series, dtype=float)
    level = y[-window:].mean() if len(y) else 0.0
    return np.full(horizon, max(level, 0.0))


def forecast_holt_winters(series: pd.Series, horizon: int) -> np.ndarray:
    from statsmodels.tsa.holtwinters import ExponentialSmoothing
    y = pd.Series(np.clip(np.asarray(series, dtype=float), 0, None))
    try:
        model = ExponentialSmoothing(
            y, trend="add", damped_trend=True, seasonal="add",
            seasonal_periods=SEASONAL_PERIOD,
            initialization_method="estimated")
        fit = model.fit(optimized=True)
        out = np.asarray(fit.forecast(horizon), dtype=float)
    except Exception:
        return forecast_seasonal_naive(series, horizon)
    return np.clip(out, 0, None)


def _rf_feature_row(history: list[float]) -> list[float]:
    return ([history[-l] for l in _RF_LAGS]
            + [float(np.mean(history[-4:])), float(np.mean(history[-52:]))])


def forecast_random_forest(series: pd.Series, horizon: int, random_state: int = 42) -> np.ndarray:
    from sklearn.ensemble import RandomForestRegressor
    y = np.asarray(series, dtype=float)
    if len(y) < 70:
        return forecast_seasonal_naive(series, horizon)
    X, target = [], []
    for t in range(52, len(y)):
        X.append(_rf_feature_row(list(y[:t])))
        target.append(y[t])
    rf = RandomForestRegressor(n_estimators=200, max_depth=8, min_samples_leaf=2,
                                random_state=random_state, n_jobs=-1)
    rf.fit(np.array(X), np.array(target))
    history = list(y)
    out = []
    for _ in range(horizon):
        pred = max(float(rf.predict([_rf_feature_row(history)])[0]), 0.0)
        out.append(pred)
        history.append(pred)
    return np.array(out)


_FORECASTERS = {
    "Seasonal Naive": lambda s, h: forecast_seasonal_naive(s, h),
    "Moving Average (4wk)": lambda s, h: forecast_moving_average(s, horizon=h),
    "Holt-Winters": forecast_holt_winters,
    "Random Forest": forecast_random_forest,
}


def clean_series(df: pd.DataFrame, date_col: str, value_col: str) -> pd.Series:
    s = df.groupby(date_col)[value_col].sum().sort_index()
    idx = pd.date_range(s.index.min(), s.index.max(), freq="7D")
    s = s.reindex(idx, fill_value=0.0)
    return s


def backtest_models(series: pd.Series, validation_weeks: int = config.VALIDATION_WEEKS) -> pd.DataFrame:
    """Chronological hold-out evaluation for one series."""
    y = np.asarray(series, dtype=float)
    split = len(y) - validation_weeks
    if split < 60:
        raise ValueError("Series too short for backtest")
    train = pd.Series(y[:split])
    test = y[split:]
    rows = []
    for name in MODEL_NAMES:
        pred = _FORECASTERS[name](train, validation_weeks)
        m = evaluate(test, pred)
        m.update({"Model": name, "product_id": series.name})
        rows.append(m)
    return pd.DataFrame(rows)


def select_best_model(metrics: pd.DataFrame) -> str:
    ok = metrics.dropna(subset=["WAPE"])
    if ok.empty:
        return "Seasonal Naive"
    return str(ok.sort_values("WAPE").iloc[0]["Model"])


def holdout_interval(series: pd.Series, model_name: str) -> float:
    """80% interval half-width from hold-out residuals of chosen model."""
    y = np.asarray(series, dtype=float)
    split = len(y) - config.VALIDATION_WEEKS
    pred = _FORECASTERS[model_name](pd.Series(y[:split]), config.VALIDATION_WEEKS)
    resid_rmse = float(np.sqrt(np.mean((y[split:] - pred) ** 2)))
    return 1.28 * resid_rmse


def forecast_forward(series: pd.Series, horizon: int = config.FORECAST_WEEKS,
                     model_name: str | None = None) -> tuple[np.ndarray, dict]:
    if model_name is None:
        model_name = select_best_model(backtest_models(series))
    pred = np.clip(_FORECASTERS[model_name](series, horizon), 0, None)
    return pred, {"model": model_name, "interval_80": holdout_interval(series, model_name)}


def build_forecast_tables(weekly: pd.DataFrame) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    """(backtest_metrics, forward_forecast, holdout_predictions) at SKU level.

    weekly: columns sales_date, product_id, demand_cases (national).
    """
    metrics_rows, forward_rows, holdout_rows = [], [], []
    for pid in sorted(weekly["product_id"].unique()):
        sub = weekly[weekly["product_id"] == pid]
        series = clean_series(sub, "sales_date", "demand_cases")
        series.name = pid
        bt = backtest_models(series)
        metrics_rows.append(bt)
        best = select_best_model(bt)

        y = np.asarray(series, dtype=float)
        split = len(y) - config.VALIDATION_WEEKS
        train = pd.Series(y[:split])
        test_dates = series.index[split:]
        for name in MODEL_NAMES:
            pred = _FORECASTERS[name](train, config.VALIDATION_WEEKS)
            for d, a, f in zip(test_dates, y[split:], pred):
                holdout_rows.append({"product_id": pid, "date": d, "actual": float(a),
                                     "forecast": float(f), "model": name,
                                     "is_best": name == best})

        pred, info = forecast_forward(series, model_name=best)
        last_4 = float(y[-4:].mean())
        for i, f in enumerate(pred):
            d = series.index[-1] + pd.Timedelta(weeks=i + 1)
            forward_rows.append({
                "date": d, "product_id": pid, "forecast_demand_cases": float(f),
                "lower_80": max(float(f) - info["interval_80"], 0.0),
                "upper_80": float(f) + info["interval_80"],
                "model": best,
                "change_vs_last4_pct": float((f - last_4) / last_4 * 100) if last_4 else np.nan,
            })
    return (pd.concat(metrics_rows, ignore_index=True),
            pd.DataFrame(forward_rows),
            pd.DataFrame(holdout_rows))
