"""Synthetic data generator for Southern Cross Beverages Pty Ltd.

Generates three years of weekly operational data (156 weeks, FY2020-21 to
FY2022-23) across seven linked datasets. The generator is fully seeded so
the project is reproducible. Demand is built from category base levels,
an annual summer-peaked seasonal cycle (Australian summer), day-of-week
effects, public-holiday effects, promotions (with price discounts) and
controlled noise; production follows lagged demand plus a replenishment
policy, which keeps capacity utilisation realistic (typically 55-85%).

Because sales are generated first, forecast backtests on the most recent
13 weeks have genuine signal to learn from while remaining honestly
informative (the seasonal cycle and trend are in the data, so seasonal
models should beat naive ones).

Run:  python -m src.data_generator
"""

from __future__ import annotations

import math
from datetime import date, timedelta
from pathlib import Path

import numpy as np
import pandas as pd

from src import config

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"

SEED = 42
# Weekly calendar patterns.
DOW_EFFECT = np.array([1.06, 1.04, 1.00, 0.99, 1.03, 0.92, 0.85])   # Mon..Sun
REGION_SEASONALITY = {"NSW": 1.00, "VIC": 0.92, "QLD": 1.08, "WA": 1.04, "SA": 0.96}
HOLIDAY_LIFT = {"Bottled water": 1.30, "Flavoured water": 1.20, "Orange juice": 1.12,
                "Apple juice": 1.08, "Energy drinks": 1.18, "Sports drinks": 1.16}
HOLIDAY_WEEK_DIP = 0.82     # demand dips in the week containing a major holiday
CATEGORY_REGION_SHARE_ADJ = {  # small category-region affinity tweaks
    "Energy drinks": {"NSW": 1.06, "VIC": 1.02},
    "Sports drinks": {"QLD": 1.10, "WA": 1.06},
    "Bottled water": {"SA": 0.94, "QLD": 1.04},
}


def week_starts() -> list[date]:
    return [config.HISTORY_START + timedelta(weeks=i) for i in range(config.N_WEEKS)]


def financial_year(d: date) -> str:
    """Australian financial year label, e.g. 2020-07-06 -> 'FY2020-21'."""
    y = d.year if d.month >= 7 else d.year - 1
    return f"FY{y}-{str(y + 1)[-2:]}"


def season_for(d: date) -> str:
    return config.SEASON_BY_MONTH[d.month]


def is_summer_week(week_start: date) -> float:
    """Cosine seasonal factor peaking in early January (Australian summer).

    Returns a value in [-1, 1]; week 27 of each 52-week year is the peak.
    """
    day_of_year = week_start.timetuple().tm_yday
    return math.cos(2 * math.pi * (day_of_year - 10) / 365.25)


def build_calendar() -> pd.DataFrame:
    holidays = {d for d, _ in config.AU_PUBLIC_HOLIDAYS}
    rows = []
    for i, ws in enumerate(week_starts()):
        week_days = [ws + timedelta(days=k) for k in range(7)]
        has_holiday = any(d in holidays for d in week_days)
        # Promotions: a seasonal campaign in the 4 weeks before Christmas,
        # plus 3 rotating national campaigns per year.
        promo_camp = (ws.month == 12 and ws.day <= 24) or \
            (1 <= i % 52 <= 3) or (20 <= i % 52 <= 22) or (39 <= i % 52 <= 41)
        rows.append({
            "calendar_date": ws,
            "week_number": i + 1,
            "month": ws.month,
            "quarter": (ws.month - 1) // 3 + 1,
            "financial_year": financial_year(ws),
            "season": season_for(ws),
            "public_holiday_flag": int(has_holiday),
            "promotion_flag": int(promo_camp),
            "week_start": ws,
            "week_end": ws + timedelta(days=6),
        })
    return pd.DataFrame(rows)


def build_product_master() -> pd.DataFrame:
    rows = []
    for pid, name, cat, size, upc, line, cost, price, shelf in config.PRODUCTS:
        rows.append({
            "product_id": pid,
            "product_name": name,
            "product_category": cat,
            "package_size_litres": size,
            "units_per_case": upc,
            "production_line": line,
            "unit_cost": cost,
            "selling_price": price,
            "shelf_life_days": shelf,
            "active_status": "Active",
        })
    return pd.DataFrame(rows)


def _sales_quantity(rng: np.random.Generator, week_idx: int, ws: date,
                    profile: dict, region: str, promo: bool,
                    has_holiday: bool, discount: float) -> float:
    """Expected weekly cases for one product-region-week cell."""
    base = profile["base"]
    seasonal = 1.0 + profile["summer_amp"] * 0.55 * is_summer_week(ws)
    trend = (1.0 + profile["trend"]) ** week_idx
    region_share = config.REGION_SHARES[region] * REGION_SEASONALITY[region]
    adj = CATEGORY_REGION_SHARE_ADJ.get(
        _current_category, {}).get(region, 1.0)
    dow = DOW_EFFECT.mean()  # weekly total uses mean day effect (normalised)
    holiday = HOLIDAY_WEEK_DIP if has_holiday else 1.0
    promo_lift = (1.0 + profile["promo_lift"] * (0.7 + discount)) if promo else 1.0
    noise = rng.lognormal(mean=0.0, sigma=0.09)
    weekly = base * seasonal * trend * region_share * adj * dow * holiday * promo_lift * noise
    return max(weekly, 1.0)


_current_category = ""  # set inside build_sales for the affinity adjustment


def build_sales(calendar: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    global _current_category
    rng = np.random.default_rng(SEED)
    prod_by_id = products.set_index("product_id").to_dict("index")
    rows = []
    for _, cal in calendar.iterrows():
        ws = cal["week_start"]
        idx = int(cal["week_number"]) - 1
        for pid, p in prod_by_id.items():
            _current_category = p["product_category"]
            profile = config.CATEGORY_PROFILES[p["product_category"]]
            promo = bool(cal["promotion_flag"]) and rng.random() < 0.55
            discount = float(rng.uniform(0.05, 0.25)) if promo else 0.0
            for region in config.REGIONS:
                qty = _sales_quantity(
                    rng, idx, ws, profile, region, promo,
                    bool(cal["public_holiday_flag"]), discount)
                qty = round(qty, 1)
                revenue = round(qty * p["selling_price"] * (1 - discount), 2)
                rows.append({
                    "sales_date": ws,
                    "product_id": pid,
                    "region": region,
                    "sales_quantity_cases": qty,
                    "sales_revenue": revenue,
                    "promotion_flag": int(promo),
                    "discount_percentage": round(discount * 100, 1),
                    "customer_segment": rng.choice(
                        config.CUSTOMER_SEGMENTS,
                        p=[0.30, 0.28, 0.18, 0.14, 0.10]),
                })
    df = pd.DataFrame(rows)
    return df.sort_values(["sales_date", "product_id", "region"]).reset_index(drop=True)


def _weekly_demand_by_product(sales: pd.DataFrame) -> pd.DataFrame:
    return (sales.groupby(["sales_date", "product_id"])["sales_quantity_cases"]
            .sum().rename("demand").reset_index())


def build_production(weekly_demand: pd.DataFrame, products: pd.DataFrame) -> pd.DataFrame:
    """Production follows lagged demand plus replenishment to a target stock."""
    rng = np.random.default_rng(SEED + 1)
    prod_by_id = products.set_index("product_id").to_dict("index")
    demand = weekly_demand.pivot(index="sales_date", columns="product_id", values="demand")
    rows = []
    target_weeks = 3.0
    for pid, p in prod_by_id.items():
        series = demand[pid].values
        stock = series[0] * target_weeks
        for i, ws in enumerate(demand.index):
            lag = series[i - 1] if i > 0 else series[0]
            desired = lag + (target_weeks * lag - stock) * 0.5
            planned = max(desired * rng.uniform(0.95, 1.05), 0.0)
            downtime = float(rng.uniform(0, 3.2))
            good = planned * rng.uniform(0.965, 0.995)
            rejected = planned - good
            hours = planned / config.IDEAL_RATE_CASES_PER_HOUR[p["production_line"]] \
                * rng.uniform(1.00, 1.06)   # slight OEE loss vs ideal rate
            actual = good + rejected
            stock += good - series[i]
            rows.append({
                "production_date": ws,
                "production_line": p["production_line"],
                "product_id": pid,
                "planned_quantity": round(planned, 1),
                "actual_quantity": round(actual, 1),
                "good_quantity": round(good, 1),
                "rejected_quantity": round(rejected, 1),
                "production_hours": round(hours, 2),
                "downtime_hours": round(downtime, 2),
            })
    return pd.DataFrame(rows).sort_values(["production_date", "product_id"]).reset_index(drop=True)


def build_capacity(calendar: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 2)
    rows = []
    for _, cal in calendar.iterrows():
        ws = cal["week_start"]
        for line in config.PRODUCTION_LINES:
            rate = config.IDEAL_RATE_CASES_PER_HOUR[line]
            available = config.DAYS_PER_WEEK * config.HOURS_PER_DAY
            planned_maint = config.MAINTENANCE_HOURS_PER_WEEK * rng.uniform(0.7, 1.6)
            max_cap = max((available - planned_maint) * rate, 0)
            rows.append({
                "production_line": line,
                "production_date": ws,
                "available_hours": available,
                "planned_maintenance_hours": round(planned_maint, 2),
                "ideal_production_rate": rate,
                "maximum_capacity_cases": round(max_cap, 1),
            })
    return pd.DataFrame(rows)


def build_inventory(weekly_demand: pd.DataFrame, products: pd.DataFrame,
                    production: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 3)
    prod_by_id = products.set_index("product_id").to_dict("index")
    demand = weekly_demand.pivot(index="sales_date", columns="product_id", values="demand")
    good_prod = (production.groupby(["production_date", "product_id"])["good_quantity"]
                 .sum().unstack(fill_value=0))
    # Per-SKU cover policy (weeks of demand held as target closing stock).
    # Most SKUs run a healthy ~2 weeks; a few are deliberately run lean
    # (fast-moving energy drinks on a tight line, a slow apple SKU with
    # short shelf-life discipline) so the dashboard shows real risk signal.
    target_weeks_by_sku = {
        "SKU-001": 2.1, "SKU-002": 2.0, "SKU-003": 1.9, "SKU-004": 1.8,
        "SKU-005": 1.4, "SKU-006": 1.7, "SKU-007": 0.9, "SKU-008": 1.6,
        "SKU-009": 0.6, "SKU-010": 1.1, "SKU-011": 1.9, "SKU-012": 2.2,
    }
    rows = []
    for pid, p in prod_by_id.items():
        series = demand[pid].values
        prod_series = good_prod[pid].reindex(demand.index).fillna(0).values
        tw = target_weeks_by_sku.get(pid, 2.0)
        opening = series[0] * tw * rng.uniform(0.9, 1.1)
        mean_demand = series.mean()
        safety = round(mean_demand * 1.15, 1)
        reorder = round(mean_demand * 1.6, 1)
        for i, ws in enumerate(demand.index):
            # Received = production adjusted so closing stock gravitates to
            # the per-SKU target (weekly control loop, capped at 0).
            target_close = series[i] * tw
            received = max(prod_series[i] + (target_close - opening) * 0.55, 0.0)
            dispatched = float(series[i])
            closing = opening + received - dispatched
            if closing < 0:   # stockout floor: backorders cleared next week
                closing = 0.0
            rows.append({
                "snapshot_date": ws,
                "product_id": pid,
                "warehouse_region": "National",
                "opening_stock_cases": round(opening, 1),
                "received_quantity": round(received, 1),
                "dispatched_quantity": round(dispatched, 1),
                "closing_stock_cases": round(closing, 1),
                "safety_stock": safety,
                "reorder_level": reorder,
            })
            opening = closing
    return pd.DataFrame(rows)


def build_packaging(products: pd.DataFrame) -> pd.DataFrame:
    rng = np.random.default_rng(SEED + 4)
    rows = []
    # Materials per product: primary bottle/can, cap, label, case carton.
    # Each material stock covers roughly 2.5-4 weeks of typical demand so the
    # inventory page shows a realistic mix of healthy and tight materials.
    rng_local = np.random.default_rng(SEED + 5)
    for pid in products["product_id"]:
        cat = products.loc[products["product_id"] == pid, "product_category"].iloc[0]
        base = config.CATEGORY_PROFILES[cat]["base"]
        typical = base * 1.02
        materials = [
            (f"{pid}-BOT", f"{pid} bottle/can", 1.0, typical * rng_local.uniform(2.2, 3.4), typical * 0.22, 14, 0.42),
            (f"{pid}-CAP", f"{pid} closure", 1.0, typical * rng_local.uniform(2.6, 3.8), typical * 0.20, 21, 0.09),
            (f"{pid}-LBL", f"{pid} label", 1.0, typical * rng_local.uniform(2.4, 3.6), typical * 0.20, 10, 0.21),
            (f"{pid}-CTN", f"{pid} case carton", 1.0, typical * rng_local.uniform(2.2, 3.4), typical * 0.20, 18, 1.35),  # 1 carton per case; stock ~2-3 weeks of cases
        ]
        for mid, name, per_case, avail, reorder, lead, cost in materials:
            rows.append({
                "packaging_material_id": mid,
                "packaging_material_name": name,
                "product_id": pid,
                "consumption_per_case": per_case,
                "available_quantity": round(avail * rng.uniform(0.45, 1.35), 1),
                "reorder_level": reorder,
                "supplier_lead_time_days": lead,
                "unit_cost": cost,
            })
    df = pd.DataFrame(rows)
    df.loc[df["product_id"] == "SKU-009", "available_quantity"] = 620.0  # deliberate tight stock
    df.loc[df["product_id"] == "SKU-005", "reorder_level"] = 9500.0      # deliberate below-reorder
    return df


def generate_all(out_dir: Path = RAW_DIR) -> dict[str, pd.DataFrame]:
    out_dir.mkdir(parents=True, exist_ok=True)
    calendar = build_calendar()
    products = build_product_master()
    sales = build_sales(calendar, products)
    weekly = _weekly_demand_by_product(sales)
    production = build_production(weekly, products)
    capacity = build_capacity(calendar)
    inventory = build_inventory(weekly, products, production)
    packaging = build_packaging(products)

    frames = {
        "products": products,
        "sales": sales,
        "production": production,
        "capacity": capacity,
        "inventory": inventory,
        "packaging": packaging,
        "calendar": calendar,
    }
    for name, df in frames.items():
        df.to_csv(out_dir / f"{name}.csv", index=False)
    return frames


def main() -> None:
    frames = generate_all()
    for name, df in frames.items():
        print(f"{name:12s} rows={len(df):6d}  -> data/raw/{name}.csv")


if __name__ == "__main__":
    main()
