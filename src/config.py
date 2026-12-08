"""Central configuration for the Southern Cross Beverages analytics project.

All business constants used by the data generator, forecasting, production
planning and inventory modules live here so that calculations stay consistent
across the dashboard, the SQL layer and the automated tests.
"""

from __future__ import annotations

from datetime import date

COMPANY_NAME = "Southern Cross Beverages Pty Ltd"
COMPANY_TAGLINE = "Ready-to-drink beverage manufacturing — Australia"
DATA_NOTE = "Simulated / synthetic dataset. Southern Cross Beverages Pty Ltd is fictional."

# ---------------------------------------------------------------------------
# Time frame: three full Australian financial years, weekly buckets.
# Sales weeks run Monday-Sunday; the first week starts Monday 06/07/2020
# (start of FY2020-21) and the last week ends Sunday 25/06/2023 (FY2022-23).
# ---------------------------------------------------------------------------
HISTORY_START = date(2020, 7, 6)          # Monday
HISTORY_END = date(2023, 7, 2)            # Sunday of week 156 (last week_start 26/06/2023)
FORECAST_WEEKS = 8                        # forward planning horizon
VALIDATION_WEEKS = 13                     # most-recent weeks held out for backtesting
BACKTEST_WEEKS = 26                       # rolling-origin backtest window (page 6)
N_WEEKS = 156

REGIONS = ["NSW", "VIC", "QLD", "WA", "SA"]
REGION_NAMES = {
    "NSW": "NSW (Sydney metro)",
    "VIC": "VIC (Melbourne metro)",
    "QLD": "QLD (Brisbane metro)",
    "WA": "WA (Perth metro)",
    "SA": "SA (Adelaide metro)",
}
# Share of national demand per region (sums to 1.0).
REGION_SHARES = {"NSW": 0.34, "VIC": 0.27, "QLD": 0.19, "WA": 0.13, "SA": 0.07}

PRODUCTION_LINES = ["Line 1", "Line 2", "Line 3", "Line 4"]
CUSTOMER_SEGMENTS = ["Retail", "Grocery", "Convenience", "HoReCa", "Wholesale"]

# Daily production capacity per line (cases/day at ideal rate, 16 h/day).
LINE_CAPACITY_PER_DAY = {
    "Line 1": 3040,
    "Line 2": 2320,
    "Line 3": 3440,
    "Line 4": 3920,
}
# Ideal fill rate in cases per hour, used to derive capacity from hours.
IDEAL_RATE_CASES_PER_HOUR = {
    "Line 1": 190,
    "Line 2": 145,
    "Line 3": 215,
    "Line 4": 245,
}
DAYS_PER_WEEK = 6            # production runs Monday-Saturday
HOURS_PER_DAY = 16           # two-shift operation
MAINTENANCE_HOURS_PER_WEEK = 4   # scheduled weekly maintenance block

# Category demand behaviour (national weekly cases per SKU before seasonality).
# summer_amp = amplitude of the annual (52-week) seasonal cycle that peaks in
# the Australian summer (early January). trend = weekly growth rate.
CATEGORY_PROFILES = {
    "Bottled water":   {"base": 6000.0, "summer_amp": 0.45, "trend": 0.0008, "promo_lift": 0.10},
    "Flavoured water": {"base": 4300.0, "summer_amp": 0.38, "trend": 0.0012, "promo_lift": 0.22},
    "Orange juice":    {"base": 3800.0, "summer_amp": 0.30, "trend": 0.0004, "promo_lift": 0.28},
    "Apple juice":     {"base":  3200.0, "summer_amp": 0.22, "trend": 0.0002, "promo_lift": 0.24},
    "Energy drinks":   {"base": 4200.0, "summer_amp": 0.28, "trend": 0.0016, "promo_lift": 0.32},
    "Sports drinks":   {"base": 4000.0, "summer_amp": 0.52, "trend": 0.0013, "promo_lift": 0.20},
}

PRODUCTS = [
    # product_id, product_name, category, size_L, units/case, line, unit_cost, price, shelf_life_d
    ("SKU-001", "Southern Cross Spring Water 600 mL",        "Bottled water",   0.60, 12, "Line 1",  4.80,  7.20, 365),
    ("SKU-002", "Southern Cross Spring Water 1.5 L",         "Bottled water",   1.50,  6, "Line 1",  5.40,  8.10, 365),
    ("SKU-003", "Citrus Burst Flavoured Water 500 mL",       "Flavoured water", 0.50, 12, "Line 2",  5.90,  9.60, 270),
    ("SKU-004", "Berry Blast Flavoured Water 500 mL",        "Flavoured water", 0.50, 12, "Line 2",  6.10,  9.90, 270),
    ("SKU-005", "Sunshine Orange Juice 1 L",                 "Orange juice",    1.00,  6, "Line 3",  9.80, 14.40, 120),
    ("SKU-006", "Sunshine Orange Juice 2 L",                 "Orange juice",    2.00,  4, "Line 3", 12.60, 18.90, 120),
    ("SKU-007", "Orchard Apple Juice 1 L",                   "Apple juice",     1.00,  6, "Line 3", 10.40, 15.60, 120),
    ("SKU-008", "Orchard Apple Juice 2 L",                   "Apple juice",     2.00,  4, "Line 3", 13.20, 19.80, 120),
    ("SKU-009", "Volt Energy Drink 250 mL",                  "Energy drinks",   0.25, 24, "Line 4", 11.20, 21.60, 300),
    ("SKU-010", "Volt Energy Drink Sugar-Free 250 mL",       "Energy drinks",   0.25, 24, "Line 4", 11.20, 21.60, 300),
    ("SKU-011", "HydraMax Sports Drink Blue Raspberry 600 mL", "Sports drinks", 0.60, 12, "Line 4",  8.90, 15.00, 240),
    ("SKU-012", "HydraMax Sports Drink Fruit Punch 600 mL",    "Sports drinks", 0.60, 12, "Line 4",  9.10, 15.30, 240),
]

# Public holidays occurring inside the 3-year history (date, name).
AU_PUBLIC_HOLIDAYS = [
    (date(2020, 12, 25), "Christmas Day"),
    (date(2020, 12, 26), "Boxing Day"),
    (date(2021, 1, 1), "New Year's Day"),
    (date(2021, 1, 26), "Australia Day"),
    (date(2021, 4, 2), "Good Friday"),
    (date(2021, 4, 5), "Easter Monday"),
    (date(2021, 4, 25), "ANZAC Day"),
    (date(2021, 6, 14), "Queen's Birthday (NSW)"),
    (date(2021, 12, 25), "Christmas Day"),
    (date(2021, 12, 26), "Boxing Day"),
    (date(2022, 1, 1), "New Year's Day"),
    (date(2022, 1, 26), "Australia Day"),
    (date(2022, 4, 15), "Good Friday"),
    (date(2022, 4, 18), "Easter Monday"),
    (date(2022, 4, 25), "ANZAC Day"),
    (date(2022, 6, 13), "Queen's Birthday (NSW)"),
    (date(2022, 12, 25), "Christmas Day"),
    (date(2022, 12, 26), "Boxing Day"),
    (date(2023, 1, 1), "New Year's Day"),
    (date(2023, 1, 26), "Australia Day"),
    (date(2023, 4, 7), "Good Friday"),
    (date(2023, 4, 10), "Easter Monday"),
    (date(2023, 4, 25), "ANZAC Day"),
    (date(2023, 6, 12), "Queen's Birthday (NSW)"),
]

# Australian seasons by month (southern hemisphere).
SEASON_BY_MONTH = {
    12: "Summer", 1: "Summer", 2: "Summer",
    3: "Autumn", 4: "Autumn", 5: "Autumn",
    6: "Winter", 7: "Winter", 8: "Winter",
    9: "Spring", 10: "Spring", 11: "Spring",
}

# ---------------------------------------------------------------------------
# Cost-of-error assumptions (illustrative only, Page 6).
# Lost margin on an understocked unit uses the product margin
# (selling_price - unit_cost). Holding cost is expressed per case-week
# (capital + storage + obsolescence risk) and is applied per unit of excess.
# ---------------------------------------------------------------------------
HOLDING_COST_PER_CASE_WEEK = 0.06   # AUD per case per week

# Inventory classification thresholds (multiples of safety stock).
CRITICAL_MULTIPLE = 0.5    # below 0.5x safety stock -> critical
LOW_MULTIPLE = 1.0         # below 1.0x safety stock -> low
