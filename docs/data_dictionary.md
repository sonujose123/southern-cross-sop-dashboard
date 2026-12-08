# Data dictionary — Southern Cross Beverages (simulated)

History: **156 weeks, Monday 2020-07-06 to Sunday 2023-06-25** (FY2020-21 … FY2022-23). Weekly buckets run Monday–Sunday. Database: `data/processed/scbeverages.db` (SQLite), rebuilt from `data/raw/*.csv`.

## products.csv (12 rows)
| Column | Meaning |
|---|---|
| product_id | SKU key, SKU-001…SKU-012 |
| product_name | Full product name (brand + format) |
| product_category | Bottled water / Flavoured water / Orange juice / Apple juice / Energy drinks / Sports drinks |
| package_size_litres, units_per_case | Format |
| production_line | Line 1–4 (each line makes 3 SKUs) |
| unit_cost, selling_price | AUD per case; margin = price − cost |
| shelf_life_days, active_status | 120–365 days; all Active |

## sales.csv (156 × 12 × 5 = 9,360 rows)
Grain: week × SKU × region.
| Column | Meaning |
|---|---|
| sales_date | Week-start Monday |
| region | NSW / VIC / QLDS / WA / SA (Sydney/Melbourne/Brisbane/Perth/Adelaide metro demand shares 34/27/19/13/7%) |
| sales_quantity_cases, sales_revenue | Demand cases; revenue AUD |
| promotion_flag, discount_percentage | Promo weeks lift demand (category-specific) |
| customer_segment | Retail / Grocery / Convenience / HoReCa / Wholesale |

## production.csv (156 × 12 = 1,872 rows)
Grain: week × SKU. planned/actual/good/rejected quantity (cases), production_hours, downtime_hours.

## capacity.csv (156 × 4 = 624 rows)
Grain: week × line. available_hours (96), planned_maintenance_hours, ideal_production_rate (cases/h), maximum_capacity_cases = (available − maintenance) × rate, jittered. Ideal rates/capacities per day are defined in `src/config.py` (Line 1: 190/h … Line 4: 245/h).

## inventory.csv (156 × 12 = 1,872 rows)
Grain: week × SKU (National warehouse). opening/received/dispatched/closing_stock_cases, safety_stock, reorder_level (SKU-specific, stable).

## packaging.csv (48 rows)
4 materials per SKU (container/closure/label/case). consumption_per_case = 1 (units), available_quantity, reorder_level, supplier_lead_time_days, unit_cost.

## calendar.csv (156 rows)
calendar_date = week_start (Monday), week_end (Sunday), week_number 1–156, month, quarter, financial_year (FY2020-21…), season (AU), public_holiday_flag, promotion_flag. Coverage check asserts exactly these 156 Mondays.
