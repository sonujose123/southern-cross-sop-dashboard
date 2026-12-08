"""Inventory risk and packaging analysis.

Finished-goods (latest snapshot):
  cover_multiple  = closing / safety_stock
  weeks_of_cover  = closing / avg weekly demand (trailing 13 weeks)
  status          = Healthy / Low / Critical / Potential stockout
                    (thresholds in config.CRITICAL_MULTIPLE / LOW_MULTIPLE)
  inventory_value = closing_stock_cases * unit_cost

Packaging feasibility:
  required_material     = planned_cases_for_product * consumption_per_case
  weeks_of_packaging    = available / (avg weekly cases * consumption)
  feasible              = required <= available
  Covenant: every forecast week's packaging requirement must be <= stock
  available (documented check, surfaced per product on Page 5).
"""
from __future__ import annotations

import pandas as pd

from src import config
from src.data_transformations import classify_stock


def _trailing_avg_weekly_demand(frames: dict[str, pd.DataFrame], weeks: int = 13) -> pd.Series:
    sales = frames["sales"]
    dates = sorted(sales["sales_date"].unique())[-weeks:]
    sub = sales[sales["sales_date"].isin(dates)]
    return sub.groupby("product_id")["sales_quantity_cases"].sum() / weeks


def inventory_snapshot(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    from src.data_transformations import latest_inventory
    latest = latest_inventory(frames).copy()
    avg_demand = _trailing_avg_weekly_demand(frames)
    latest["avg_weekly_demand"] = latest["product_id"].map(avg_demand)
    latest["cover_multiple"] = latest["closing_stock_cases"] / latest["safety_stock"]
    latest["weeks_of_cover"] = latest["closing_stock_cases"] / latest["avg_weekly_demand"]
    latest["inventory_value_aud"] = latest["closing_stock_cases"] * latest["unit_cost"]
    latest["status"] = latest.apply(
        lambda r: classify_stock(r["closing_stock_cases"], r["safety_stock"]), axis=1)
    latest["below_reorder"] = latest["closing_stock_cases"] < latest["reorder_level"]
    return latest.sort_values("cover_multiple")


def packaging_feasibility(frames: dict[str, pd.DataFrame], forecast: pd.DataFrame) -> pd.DataFrame:
    """Per-material feasibility against 8-week forecast demand."""
    pack = frames["products"][["product_id"]].copy()
    pack = frames["packaging"].copy()
    avg_demand = _trailing_avg_weekly_demand(frames)
    total8 = (forecast.groupby("product_id")["forecast_demand_cases"].sum())
    peak_week = (forecast.groupby("product_id")["forecast_demand_cases"].max())
    pack["avg_weekly_demand_cases"] = pack["product_id"].map(avg_demand)
    pack["required_8wk"] = pack["product_id"].map(total8) * pack["consumption_per_case"]
    pack["required_peak_week"] = pack["product_id"].map(peak_week) * pack["consumption_per_case"]
    pack["weeks_of_packaging"] = pack["available_quantity"] / (
        pack["avg_weekly_demand_cases"] * pack["consumption_per_case"])
    pack["single_week_feasible"] = pack["required_peak_week"] <= pack["available_quantity"]
    pack["eight_week_cover_sufficient"] = pack["required_8wk"] <= pack["available_quantity"]
    pack["below_reorder"] = pack["available_quantity"] < pack["reorder_level"]
    pack = pack.merge(frames["products"][["product_id", "product_name", "product_category"]],
                      on="product_id", how="left")
    return pack.sort_values("weeks_of_packaging")


def inventory_alerts(snapshot: pd.DataFrame, pack: pd.DataFrame) -> list[str]:
    alerts: list[str] = []
    for _, r in snapshot.iterrows():
        if r["status"] == "Potential stockout":
            alerts.append(f"{r['product_id']} ({r['product_name']}): stockout — closing stock at zero.")
        elif r["status"] == "Critical":
            alerts.append(f"{r['product_id']} ({r['product_name']}): CRITICAL finish — "
                          f"{r['weeks_of_cover']:.1f} weeks cover, below 0.5x safety stock.")
        elif r["status"] == "Low":
            alerts.append(f"{r['product_id']} ({r['product_name']}): LOW — "
                          f"{r['weeks_of_cover']:.1f} weeks cover, below safety stock.")
    for _, r in pack[pack["below_reorder"]].iterrows():
        alerts.append(f"Packaging {r['packaging_material_id']} below reorder level "
                      f"({r['available_quantity']:,.0f} < {r['reorder_level']:,.0f}).")
    for _, r in pack[~pack["single_week_feasible"]].iterrows():
        alerts.append(f"Packaging {r['packaging_material_id']}: a single peak week of "
                      f"planned production exceeds available stock.")
    return alerts


def stock_trend(frames: dict[str, pd.DataFrame], product_id: str, weeks: int = 26) -> pd.DataFrame:
    inv = frames["inventory"]
    sub = inv[inv["product_id"] == product_id].sort_values("snapshot_date").tail(weeks)
    return sub[["snapshot_date", "closing_stock_cases", "safety_stock", "reorder_level"]].copy()
