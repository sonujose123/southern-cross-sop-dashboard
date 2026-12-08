import numpy as np
import pandas as pd
import pytest
from src.forecasting import (MODEL_NAMES, backtest_models, clean_series, forecast_forward,
                             forecast_holt_winters, forecast_moving_average,
                             forecast_random_forest, forecast_seasonal_naive, select_best_model)
from src.metrics import bias, cost_of_error, evaluate, mae, rmse, wape

def test_metrics_known_values():
    a = [100.0, 200.0, 300.0]; f = [110.0, 190.0, 330.0]
    assert mae(a, f) == pytest.approx(50/3)
    assert rmse(a, f) == pytest.approx(np.sqrt((100+100+900)/3))
    assert wape(a, f) == pytest.approx(50/600)
    assert bias(a, f) == pytest.approx(30/600)
    m = evaluate(a, f)
    assert set(m) == {"MAE","RMSE","WAPE","Bias"}

def test_cost_of_error_directions():
    c = cost_of_error([100.0],[80.0], unit_cost=5.0, selling_price=9.0)
    assert c["Lost margin (under-forecast)"] == pytest.approx(20*4.0)
    assert c["Holding cost (over-forecast)"] == 0.0
    c2 = cost_of_error([100.0],[130.0], unit_cost=5.0, selling_price=9.0)
    assert c2["Holding cost (over-forecast)"] > 0
    assert c2["Lost margin (under-forecast)"] == 0.0

def test_baseline_models_shapes_and_clipping():
    s = pd.Series(np.arange(120, dtype=float)*10 + 500)
    for fn in [forecast_seasonal_naive, forecast_moving_average, forecast_holt_winters, forecast_random_forest]:
        out = fn(s, 8) if fn is not forecast_moving_average else fn(s, horizon=8)
        assert len(out) == 8
        assert np.all(np.asarray(out) >= 0)
    assert forecast_moving_average(pd.Series([10.0,20.0,30.0,40.0]), horizon=3).tolist() == [25.0]*3

def test_seasonal_naive_repeats_last_year():
    s = pd.Series(np.tile(np.arange(52, dtype=float), 3))
    out = forecast_seasonal_naive(s, 5)
    assert out.tolist() == [0.0,1.0,2.0,3.0,4.0]

def test_backtest_returns_all_models():
    rng = np.random.default_rng(7)
    y = 1000 + 300*np.sin(np.arange(156)*2*np.pi/52) + rng.normal(0, 30, 156)
    s = pd.Series(y); s.name = "SKU-TEST"
    bt = backtest_models(s)
    assert set(bt["Model"]) == set(MODEL_NAMES)
    assert len(bt) == 4
    assert bt["WAPE"].notna().all()
    best = select_best_model(bt)
    assert best in MODEL_NAMES

def test_forecast_forward_interval_positive():
    rng = np.random.default_rng(3)
    y = 800 + 200*np.sin(np.arange(156)*2*np.pi/52) + rng.normal(0, 20, 156)
    s = pd.Series(y)
    pred, info = forecast_forward(s, model_name="Seasonal Naive")
    assert len(pred) == 8
    assert info["interval_80"] > 0
    assert np.all(pred >= 0)
