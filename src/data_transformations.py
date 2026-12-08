"""Analytical transformations shared by every dashboard page."""
from __future__ import annotations

import pandas as pd

from src import config


def weekly_sales_by_product(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return (frames["sales"]
            .groupby(["sales_date", "product_id"], as_index=False)
            .agg(demand_cases=("sales_quantity_cases", "sum"),
                 revenue_aud=("sales_revenue", "sum")))


def weekly_sales_by_product_region(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    return (frames["sales"]
            .groupby(["sales_date", "product_id", "region"], as_index=False)
            .agg(demand_cases=("sales_quantity_cases", "sum"),
                 revenue_aud=("sales_revenue", "sum")))


def add_product_info(df: pd.DataFrame, frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    prod = frames["products"][["product_id", "product_name", "product_category",
                               "production_line", "unit_cost", "selling_price"]]
    return df.merge(prod, on="product_id", how="left")


def latest_inventory(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    inv = frames["inventory"].sort_values("snapshot_date")
    return add_product_info(inv.groupby("product_id").tail(1).copy(), frames)


def classify_stock(closing: float, safety: float) -> str:
    if safety <= 0:
        return "Healthy"
    if closing <= 0:
        return "Potential stockout"
    ratio = closing / safety
    if ratio < config.CRITICAL_MULTIPLE:
        return "Critical"
    if ratio < config.LOW_MULTIPLE:
        return "Low"
    return "Healthy"


def classify_series(df: pd.DataFrame) -> pd.Series:
    return df.apply(lambda r: classify_stock(r["closing_stock_cases"], r["safety_stock"]), axis=1)


def future_week_starts(frames: dict[str, pd.DataFrame], n_weeks: int = config.FORECAST_WEEKS) -> list[pd.Timestamp]:
    last = frames["sales"]["sales_date"].max()
    return [last + pd.Timedelta(weeks=i + 1) for i in range(n_weeks)]


def capacity_history(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    p = (frames["production"]
         .groupby(["production_date", "production_line"], as_index=False)
         .agg(actual_cases=("actual_quantity", "sum"),
              good_cases=("good_quantity", "sum"),
              planned_cases=("planned_quantity", "sum"),
              prod_hours=("production_hours", "sum")))
    joined = p.merge(frames["capacity"], on=["production_date", "production_line"], how="left")
    joined["utilisation_pct"] = joined["actual_cases"] / joined["maximum_capacity_cases"] * 100
    joined["net_available_hours"] = joined["available_hours"] - joined["planned_maintenance_hours"]
    joined["required_hours"] = joined["prod_hours"]
    return joined


def avg_ideal_rate(frames: dict[str, pd.DataFrame]) -> dict[str, float]:
    return (frames["capacity"].groupby("production_line")["ideal_production_rate"]
            .mean().round(1).to_dict())
