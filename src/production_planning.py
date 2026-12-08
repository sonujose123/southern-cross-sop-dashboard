"""Production planning: forecast-driven capacity conversion.

For each production line and future week:
  required_cases   = sum of SKU forecasts on that line
  required_hours   = required_cases / ideal_rate (cases/hour)
  planned_hours    = min(required_hours, net_available_hours)
  capacity_shortfall_cases = max(required - planned_hours * rate, 0)
  utilisation_pct  = required_hours / net_available_hours * 100

Net available hours = available_hours - planned maintenance, taken from
the most recent capacity week as a forward template (documented
assumption; capacity is weekly-recurrent in this synthetic data).
"""
from __future__ import annotations

import pandas as pd

from src import config


def latest_capacity_template(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    cap = frames["capacity"].sort_values("production_date")
    latest = cap.groupby("production_line").tail(1)[[
        "production_line", "available_hours", "planned_maintenance_hours",
        "ideal_production_rate"]]
    return latest.copy()


def build_production_plan(forecast: pd.DataFrame, frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    prod_lines = (frames["products"][["product_id", "production_line"]]
                  .drop_duplicates())
    f = forecast.merge(prod_lines, on="product_id", how="left")
    weekly = (f.groupby(["date", "production_line"], as_index=False)
              .agg(required_cases=("forecast_demand_cases", "sum")))
    cap = latest_capacity_template(frames)
    cap["net_available_hours"] = cap["available_hours"] - cap["planned_maintenance_hours"]
    plan = weekly.merge(cap, on="production_line", how="left")
    plan["required_hours"] = plan["required_cases"] / plan["ideal_production_rate"]
    plan["planned_hours"] = plan[["required_hours", "net_available_hours"]].min(axis=1)
    plan["planned_cases"] = plan["planned_hours"] * plan["ideal_production_rate"]
    plan["capacity_shortfall_cases"] = (plan["required_cases"] - plan["planned_cases"]).clip(lower=0)
    plan["spare_hours"] = plan["net_available_hours"] - plan["planned_hours"]
    plan["utilisation_pct"] = plan["required_hours"] / plan["net_available_hours"] * 100
    plan["recommended_production_cases"] = plan["required_cases"]
    return plan.sort_values(["date", "production_line"]).reset_index(drop=True)


def line_utilisation_history(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    from src.data_transformations import capacity_history
    return capacity_history(frames)


def line_summary(plan: pd.DataFrame, history: pd.DataFrame) -> pd.DataFrame:
    """Per-line summary: history utilisation + next-8-week pressure."""
    rows = []
    for line in config.PRODUCTION_LINES:
        h = history[history["production_line"] == line]
        p = plan[plan["production_line"] == line]
        rows.append({
            "production_line": line,
            "hist_avg_utilisation_pct": round(float(h["utilisation_pct"].mean()), 1) if len(h) else None,
            "hist_max_utilisation_pct": round(float(h["utilisation_pct"].max()), 1) if len(h) else None,
            "forecast_avg_utilisation_pct": round(float(p["utilisation_pct"].mean()), 1) if len(p) else None,
            "forecast_max_utilisation_pct": round(float(p["utilisation_pct"].max()), 1) if len(p) else None,
            "total_shortfall_cases_8wk": round(float(p["capacity_shortfall_cases"].sum()), 0),
            "peak_week_shortfall_cases": round(float(p["capacity_shortfall_cases"].max()), 0) if len(p) else 0,
        })
    return pd.DataFrame(rows)
