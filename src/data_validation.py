"""Data quality checks — every dashboard load is validated.

Checks: required columns per table, duplicate keys, missing values,
negative quantities/prices, date parsing, and calendar continuity
(weekly steps, coverage 2020-07-06 .. 2023-06-25).

Returns a tidy report DataFrame: check, table, status, detail.
These same checks back the automated tests (tests/test_data_quality.py).
"""
from __future__ import annotations

import pandas as pd

from src import config

_start = config.HISTORY_START
_end = config.HISTORY_END

EXPECTED_COLUMNS = {
    "products": ["product_id", "product_name", "product_category", "production_line",
                 "unit_cost", "selling_price"],
    "sales": ["sales_date", "product_id", "region", "sales_quantity_cases", "sales_revenue"],
    "production": ["production_date", "production_line", "product_id",
                   "planned_quantity", "actual_quantity", "good_quantity"],
    "capacity": ["production_line", "production_date", "available_hours",
                 "ideal_production_rate", "maximum_capacity_cases"],
    "inventory": ["snapshot_date", "product_id", "opening_stock_cases",
                  "closing_stock_cases", "safety_stock", "reorder_level"],
    "packaging": ["packaging_material_id", "product_id", "available_quantity",
                  "reorder_level", "supplier_lead_time_days"],
    "calendar": ["calendar_date", "week_number", "week_start", "week_end"],
}
KEYS = {
    "products": ["product_id"],
    "packaging": ["packaging_material_id"],
    "calendar": ["calendar_date"],
    "sales": ["sales_date", "product_id", "region"],
    "production": ["production_date", "product_id"],
    "inventory": ["snapshot_date", "product_id"],
    "capacity": ["production_line", "production_date"],
}
_NUMERIC_POSITIVE = {
    "sales": ["sales_quantity_cases", "sales_revenue"],
    "production": ["planned_quantity", "actual_quantity", "good_quantity"],
    "inventory": ["closing_stock_cases", "safety_stock"],
    "products": ["unit_cost", "selling_price"],
    "capacity": ["maximum_capacity_cases"],
}


def validate_frames(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []

    def add(check, table, ok, detail):
        rows.append({"check": check, "table": table,
                     "status": "PASS" if ok else "FAIL", "detail": detail})

    for table, cols in EXPECTED_COLUMNS.items():
        df = frames.get(table)
        if df is None:
            add("Table present", table, False, "Missing table")
            continue
        missing_cols = [c for c in cols if c not in df.columns]
        add("Required columns present", table, not missing_cols,
            "All present" if not missing_cols else f"Missing: {', '.join(missing_cols)}")

        keys = KEYS.get(table, [])
        if keys and all(k in df.columns for k in keys):
            dupes = int(df.duplicated(subset=keys).sum())
            add("No duplicate keys", table, dupes == 0, f"{dupes} duplicates" if dupes else "Unique")

        nulls = int(df[cols].isna().sum().sum()) if cols else 0
        add("No missing values (key fields)", table, nulls == 0,
            f"{nulls} missing" if nulls else "None")

        for col in _NUMERIC_POSITIVE.get(table, []):
            if col in df.columns:
                neg = int((pd.to_numeric(df[col], errors="coerce") < 0).sum())
                add(f"Non-negative: {col}", table, neg == 0,
                    f"{neg} negatives" if neg else "OK")

    # Calendar continuity + documented coverage
    cal = frames.get("calendar")
    if cal is not None and "week_start" in cal.columns:
        starts = pd.to_datetime(cal["week_start"]).sort_values().reset_index(drop=True)
        expected = pd.date_range(_start, pd.Timestamp(_end) - pd.Timedelta(days=6), freq="7D")
        contiguous = len(starts) == len(expected) and (starts.values == expected.values).all()
        add("Calendar continuity (weekly, 156 weeks)", "calendar", contiguous,
            f"{starts.min().date()} .. {starts.max().date()} ({len(starts)} weeks)")

    # Referential integrity: all sales products exist in master
    if "sales" in frames and "products" in frames:
        known = set(frames["products"]["product_id"])
        unknown = set(frames["sales"]["product_id"].unique()) - known
        add("Sales product_ids in master", "sales", not unknown,
            "All known" if not unknown else f"Unknown: {sorted(unknown)}")

    # Row counts (documented dimensions)
    expected_rows = {"products": 12, "packaging": 48, "calendar": 156}
    for table, n in expected_rows.items():
        if table in frames:
            ok = len(frames[table]) == n
            add(f"Row count = {n}", table, ok, f"{len(frames[table])} rows")
    return pd.DataFrame(rows)


def assert_valid(frames: dict[str, pd.DataFrame]) -> pd.DataFrame:
    report = validate_frames(frames)
    failures = report[report["status"] == "FAIL"]
    if not failures.empty:
        raise ValueError("Data validation failed:\n" + failures.to_string(index=False))
    return report
