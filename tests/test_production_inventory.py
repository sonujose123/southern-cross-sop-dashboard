import pandas as pd
from src.data_loader import load_raw
from src.data_transformations import capacity_history, classify_stock, latest_inventory, weekly_sales_by_product, add_product_info
from src.forecasting import build_forecast_tables
from src.inventory_analysis import inventory_snapshot, packaging_feasibility
from src.production_planning import build_production_plan, latest_capacity_template

def _data():
    frames = load_raw()
    weekly = weekly_sales_by_product(frames)
    _, fwd, _ = build_forecast_tables(weekly)
    return frames, fwd

def test_capacity_history_utilisation():
    frames, _ = _data()
    h = capacity_history(frames)
    assert len(h) > 0
    assert h["utilisation_pct"].notna().all()
    assert (h["utilisation_pct"] >= 0).all()

def test_classify_thresholds():
    assert classify_stock(0, 100) == "Potential stockout"
    assert classify_stock(49, 100) == "Critical"
    assert classify_stock(99, 100) == "Low"
    assert classify_stock(100, 100) == "Healthy"
    assert classify_stock(500, 100) == "Healthy"

def test_production_plan_identities():
    frames, fwd = _data()
    plan = build_production_plan(fwd, frames)
    assert len(plan) == 32
    assert set(plan.columns) >= {"required_cases","planned_cases","capacity_shortfall_cases","utilisation_pct","required_hours","net_available_hours"}
    assert (plan["planned_cases"] <= plan["required_cases"] + 1e-6).all()
    assert (plan["capacity_shortfall_cases"] <= plan["required_cases"] + 1e-6).all()
    cap = plan["required_hours"] / plan["net_available_hours"] * 100
    assert ((plan["utilisation_pct"] - cap).abs() < 1e-6).all()

def test_inventory_and_packaging():
    frames, fwd = _data()
    snap = inventory_snapshot(frames)
    assert len(snap) == 12
    assert set(snap["status"]) <= {"Healthy","Low","Critical","Potential stockout"}
    assert (snap["inventory_value_aud"] >= 0).all()
    pack = packaging_feasibility(frames, fwd)
    assert len(pack) > 0
    assert pack["weeks_of_packaging"].notna().all()
    latest = latest_inventory(frames)
    assert len(latest) == 12
    assert latest["product_name"].notna().all()
