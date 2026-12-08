"""Forecast accuracy metrics (single source of truth).

Used by the forecasting module, the model-evaluation page and the tests so
every WAPE figure in the dashboard is computed identically.
"""

from __future__ import annotations

import numpy as np
import pandas as pd


def mae(actual, forecast) -> float:
    a = np.asarray(actual, dtype=float)
    f = np.asarray(forecast, dtype=float)
    return float(np.mean(np.abs(a - f)))


def rmse(actual, forecast) -> float:
    a = np.asarray(actual, dtype=float)
    f = np.asarray(forecast, dtype=float)
    return float(np.sqrt(np.mean((a - f) ** 2)))


def wape(actual, forecast) -> float:
    """Weighted Absolute Percentage Error = sum(|a-f|) / sum(|a|)."""
    a = np.asarray(actual, dtype=float)
    f = np.asarray(forecast, dtype=float)
    denom = np.sum(np.abs(a))
    if denom == 0:
        return float("nan")
    return float(np.sum(np.abs(a - f)) / denom)


def bias(actual, forecast) -> float:
    """Mean forecast error as a proportion of mean actual.

    bias = sum(forecast - actual) / sum(actual).
    Positive = over-forecasting, negative = under-forecasting.
    """
    a = np.asarray(actual, dtype=float)
    f = np.asarray(forecast, dtype=float)
    denom = np.sum(a)
    if denom == 0:
        return float("nan")
    return float((np.sum(f) - denom) / denom)


def evaluate(actual, forecast) -> dict:
    return {
        "MAE": mae(actual, forecast),
        "RMSE": rmse(actual, forecast),
        "WAPE": wape(actual, forecast),
        "Bias": bias(actual, forecast),
    }


def cost_of_error(actual, forecast, unit_cost, selling_price,
                  holding_cost_per_case_week: float = 0.06) -> dict:
    """Illustrative weekly cost of forecast error (AUD).

    Under-forecast (stockout risk): lost margin per missing case =
    selling_price - unit_cost.
    Over-forecast (excess stock): holding cost per case-week plus a small
    capital charge approximated by 0.5% of unit cost per week of excess.
    """
    a = np.asarray(actual, dtype=float)
    f = np.asarray(forecast, dtype=float)
    uc = np.full_like(a, float(unit_cost)) if np.isscalar(unit_cost) else np.asarray(unit_cost, dtype=float)
    sp = np.full_like(a, float(selling_price)) if np.isscalar(selling_price) else np.asarray(selling_price, dtype=float)
    shortfall = np.clip(a - f, 0, None)
    excess = np.clip(f - a, 0, None)
    margin = np.clip(sp - uc, 0, None)
    lost_margin = float(np.sum(shortfall * margin))
    holding = float(np.sum(excess * (holding_cost_per_case_week + 0.005 * uc)))
    return {
        "Lost margin (under-forecast)": lost_margin,
        "Holding cost (over-forecast)": holding,
        "Total illustrative cost": lost_margin + holding,
    }
