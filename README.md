# Southern Cross Beverages — Supply & Demand Planning Dashboard

![Streamlit](https://img.shields.io/badge/Streamlit-Dashboard-FF4B4B) ![Python](https://img.shields.io/badge/Python-Data%20Analytics-3776AB) ![SQLite](https://img.shields.io/badge/SQLite-Analytical%20Database-003B57) ![Tests](https://img.shields.io/badge/13%20Automated%20Tests-pytest-brightgreen)

**An end-to-end Sales & Operations Planning (S&OP) prototype for a beverage manufacturer: demand forecasting → production capacity planning → inventory & packaging risk, all validated against a SQLite analytical database.**

> **Note:** Southern Cross Beverages Pty Ltd is fictional and the dataset is simulated/synthetic (seed 42). All figures are illustrative and were generated locally — the dashboard is a portfolio demonstration of forecasting, planning and data-engineering methods, not a real company report.

![Executive overview](docs/screenshots/01-executive-overview.png)

**Figure:** Executive overview — KPIs, forward demand, capacity feasibility, stock alerts and inventory value in one weekly planning view.

## At a glance

| Metric | Verified value in this project |
|---|---|
| History | 156 weeks, Mon 6 Jul 2020 – Sun 2 Jul 2023 (Australian seasons, 3 financial years) |
| Sales history | 9,360 weekly SKU × region records · 8,486,981 cases · AUD 117.9m revenue |
| Product range | 12 SKUs · 6 categories · 4 production lines · 5 regions (NSW, VIC, QLD, WA, SA) |
| Forward forecast | Next 8 weeks (week starting 3 Jul – 21 Aug 2023): **394,215 cases** (~49,277/week) |
| Forecast quality | Best model per SKU chosen on a 13-week hold-out; winning **WAPE 4.6% – 9.5%** |
| Production feasibility | 394,215 cases required = 394,215 planned · **0 capacity shortfall** · tightest line peaks at 83% utilisation |
| Inventory snapshot (26 Jun 2023) | 70,647 cases · AUD 574,445 at cost · **2 Critical, 1 Low, 9 Healthy** SKUs |
| Data quality | 7 tables / 13,944 rows validated on every load (see Page 7) |
| Automated tests | **13 tests** (metrics, forecasting protocol, planning identities, data quality, DB rebuild) |

## For reviewers — the 5-minute tour

| If you have… | Look at… | Code to inspect |
|---|---|---|
| 1 minute | The 8 screenshots in *Dashboard tour* below | `app.py`, `pages/` |
| 3 minutes | Forecast winners + production & inventory findings in *Results* | `src/forecasting.py`, `src/production_planning.py`, `src/inventory_analysis.py` |
| 5 minutes | Methods, assumptions and limitations | `docs/methodology.md`, `docs/data_dictionary.md` |
| 10 minutes | Engineering rigor: validation, SQL layer, tests | `src/data_validation.py`, `src/data_loader.py`, `database/`, `tests/` |

**Skills demonstrated:** demand forecasting & model selection (no leakage) · S&OP / capacity planning · inventory & packaging feasibility · SQL + SQLite data modelling · data validation · Streamlit/Plotly dashboarding · reproducible builds · pytest.

---

## Dashboard tour

### 1 · Executive overview
One-screen weekly planning summary: demand and revenue KPIs, FY2022-23 demand, forward 8-week demand, capacity-shortfall check, stock-status counts, total inventory value and the alert list (e.g. Critical SKUs and packaging below reorder). Start here.

![Executive overview](docs/screenshots/01-executive-overview.png)

### 2 · Demand forecasting
Next 8 weeks by SKU using the **best backtested model for that SKU**, with an 80% hold-out interval (forecast ± 1.28 × hold-out RMSE). Includes the hold-out period chart so forecast vs actual can be inspected visually.

![Demand forecasting](docs/screenshots/02-demand-forecasting.png)

### 3 · Production planning
Converts the forecast into required cases and hours per line, caps planned production at net available hours (available − planned maintenance), and reports utilisation, spare hours and any capacity shortfall week by week.

![Production planning](docs/screenshots/03-production-planning.png)

### 4 · Inventory risk
Latest finished-goods snapshot classified against safety stock (Critical < 0.5×, Low < 1.0×, otherwise Healthy; Potential stockout at zero), weeks of cover (trailing 13-week demand), inventory value, 26-week stock trends, and packaging cover against the 8-week forecast.

![Inventory risk](docs/screenshots/04-inventory-risk.png)

### 5 · Operating review
Actuals over the three Australian financial years (July–June): demand cases and revenue by FY, average weekly demand by season, category mix over time, and production efficiency (yield = good/actual, reject rate, downtime by line).

![Operating review](docs/screenshots/05-operating-review.png)

### 6 · Model evaluation
Chronological 13-week hold-out scoring all four candidate methods per SKU (WAPE primary; MAE, RMSE and Bias alongside), plus an illustrative cost-of-error translation of forecast mistakes into AUD.

![Model evaluation](docs/screenshots/06-model-evaluation.png)

### 7 · Data & SQL
Reproducibility page: the validation report produced on every load (PASS/FAIL per check), the SQLite schema, data dictionary, and live queries run against the generated database. Every number on Pages 1–6 can be traced back here.

![Data and SQL validation report](docs/screenshots/07-data-and-sql.png)

![Data and SQL detail](docs/screenshots/08-data-and-sql-detail.png)

---

## How the S&OP flow works

```text
data/raw/*.csv  (7 tables, synthetic, seed 42)
      │
      ├─► src/data_validation.py ──► validation report (Page 7)
      │
      └─► src/data_loader.py ──► SQLite DB (data/processed/scbeverages.db, rebuilt on first load)
                                     │
                 src/data_transformations.py  (weekly demand, stock classification, capacity history)
                                     │
        ┌────────────────────────────┼────────────────────────────┐
        ▼                            ▼                            ▼
  src/forecasting.py        src/production_planning.py    src/inventory_analysis.py
  backtest 4 models/SKU     required vs planned hours     safety-stock status + alerts
  select winner → refit     per line × future week        packaging feasibility (8 wks)
        └────────────────────────────┬────────────────────────────┘
                                     ▼
                 src/dashboard_common.py (cached getters) ──► Streamlit app.py + pages 2–7
```

## Methods in detail

Full formulas, assumptions and limitations are documented in [`docs/methodology.md`](docs/methodology.md); field definitions are in [`docs/data_dictionary.md`](docs/data_dictionary.md). Summary:

### Forecasting (`src/forecasting.py`, `src/metrics.py`)

| Candidate | Method |
|---|---|
| Seasonal Naive | Repeat the same week last year (t − 52) |
| Moving Average (4wk) | Mean of the last 4 weeks, held flat |
| Holt-Winters | `statsmodels` Exponential Smoothing: additive damped trend, additive seasonality, 52-week period (falls back to Seasonal Naive if fitting fails) |
| Random Forest | `scikit-learn` (200 trees, max depth 8) on lags [1, 2, 4, 8, 13, 26, 52] + 4-week and 52-week means; recursive multi-step forecasting |

- **Level:** national weekly demand per SKU (regions summed). **Protocol (no leakage):** train on weeks 1–143, score all four models on held-out weeks 144–156, refit each SKU's winner on all 156 weeks and forecast 8 weeks ahead.
- **Selection metric:** WAPE = Σ|actual − forecast| / Σ|actual| (lowest wins per SKU). MAE, RMSE and Bias = Σ(forecast − actual)/Σactual are reported alongside.
- **80% interval:** forecast ± 1.28 × the selected model's hold-out RMSE. This is a planning band derived from residuals — explicitly documented as *not* a full predictive distribution, and it does not widen with horizon.
- **Cost of error (illustrative, Page 6):** under-forecast → lost margin (selling price − unit cost) per case; over-forecast → holding cost of AUD 0.06/case-week plus a 0.5%-of-unit-cost/week capital approximation.

### Production planning (`src/production_planning.py`)

- Required cases per line-week = Σ SKU forecasts on that line; **required hours = required cases ÷ ideal rate** (Line 1: 190, Line 2: 145, Line 3: 215, Line 4: 245 cases/hour).
- **Net available hours = available − planned maintenance** (96 h/week template per line from the most recent capacity week — a documented assumption). Planned hours = min(required, net available); planned cases = planned hours × rate.
- **Capacity shortfall = max(required − planned, 0)**; utilisation = required hours ÷ net available hours × 100% (>100% = over capacity). Historical utilisation uses actual cases ÷ maximum capacity cases.

### Inventory & packaging (`src/inventory_analysis.py`, thresholds in `src/config.py`)

- **Status:** Critical if closing stock < 0.5× safety stock; Low if < 1.0×; Potential stockout if ≤ 0; else Healthy. **Weeks of cover** = closing ÷ trailing-13-week average weekly demand. **Inventory value** = closing × unit cost.
- **Packaging:** required = cases × consumption per case (1 unit/case for all materials in this synthetic data) for 4 materials per SKU (container, closure, label, carton). Checks: peak single-week requirement ≤ available stock, and full 8-week requirement vs available stock; below-reorder materials raise alerts.

## Results & findings (synthetic dataset)

**Demand history.** Demand grew steadily: FY2020-21 2,690,653 cases (AUD 37.26m) → FY2021-22 2,821,803 cases (AUD 39.19m, +4.9%) → FY2022-23 2,974,526 cases (AUD 41.42m, +5.4% cases / +5.7% revenue) — about 8.49m cases and AUD 117.9m over the three years.

**Forecast winners by SKU** (13-week hold-out, lowest WAPE):

| Winning model | SKUs | SKUs | Winning WAPE range |
|---|---|---|---|
| Holt-Winters | 7 | SKU-001, 004, 005, 007, 008, 009, 011 | 4.6% – 8.3% |
| Random Forest | 4 | SKU-002, 006, 010, 012 | 6.1% – 9.5% |
| Seasonal Naive | 1 | SKU-003 | 5.1% |
| Moving Average (4wk) | 0 | — (never the hold-out winner) | — |

Seasonal methods dominate on this strongly seasonal synthetic series — exactly the kind of per-SKU selection behaviour a planner needs to see, rather than a single model forced on every product.

**Production feasibility (next 8 weeks).** Required = planned = 394,215 cases with **zero shortfall**. The plan needs 1,952.5 hours against 2,926.3 net available hours (973.9 spare). Headroom differs by line — worst-week utilisation peaks at **Line 4: 83.0%**, Line 3: 70.6%, Line 1: 66.5%, Line 2: 64.8% — so Line 4 (energy/sports drinks) is the constraint to watch if demand grows.

**Inventory risk (snapshot 26 Jun 2023).** 2 Critical SKUs — SKU-009 Volt Energy Drink 250 mL (0.5 weeks cover) and SKU-007 Orchard Apple Juice 1 L (0.6 weeks) — plus 1 Low (SKU-010, 1.1 weeks); the other 9 SKUs are Healthy. Total stock on hand: 70,647 cases worth AUD 574,445 at cost.

**Packaging.** All four SKU-009 materials fail the peak-single-week check and sit below reorder level (620 units available vs ~857–942 reorder points); three SKU-005 materials are also below reorder. 44 of 48 materials cover a peak single week, but none covers the full 8-week requirement from current stock alone — replenishment within supplier lead times (10–21 days) is assumed and flagged by the alerts (14 alerts in total on the snapshot).

## Data & validation

| Table (`data/raw/`) | Rows | Grain |
|---|---:|---|
| `products.csv` | 12 | SKU (category, line, unit cost, price, shelf life) |
| `sales.csv` | 9,360 | Week (Monday) × SKU × region, with promotion/discount/segment |
| `production.csv` | 1,872 | Week × SKU (planned/actual/good/rejected, hours, downtime) |
| `capacity.csv` | 624 | Week × production line (available hours, maintenance, ideal rate, max cases) |
| `inventory.csv` | 1,872 | Week × SKU, National warehouse (opening/received/dispatched/closing, safety stock, reorder) |
| `packaging.csv` | 48 | SKU × material (4 per SKU: container/closure/label/carton) |
| `calendar.csv` | 156 | Week (Australian FY, season, holiday/promotion flags) |

Every load is validated by `src/data_validation.py` — required columns, unique keys, no missing key fields, non-negative quantities/prices, calendar continuity (exactly the 156 Mondays of the history window) and referential integrity — and the same checks back `tests/test_data_quality.py`. The designed generator (`src/data_generator.py`, seed 42) uses weekly seasonality (day-of-week, regional and Australian seasonal terms, holiday lift/dip, promotions and per-category trend), so the patterns the dashboard finds are planted by construction and recoverable by the methods.

## Tech stack & code map

- **Dashboard:** Streamlit (`app.py` + `pages/2–7`) with Plotly charts and a custom CSS theme (`assets/style.css`, `.streamlit/config.toml`).
- **Analytics:** pandas / NumPy transformations; `statsmodels` Holt-Winters; `scikit-learn` Random Forest; single-source metrics in `src/metrics.py` so dashboard and tests always agree.
- **Data layer:** CSV → validation → SQLite (`database/schema.sql`, `database/queries.sql`) built by `src/data_loader.py`; Page 7 runs live SQL against it.
- **Testing:** pytest — 13 tests in 3 files (next section).

| Module | Responsibility |
|---|---|
| `src/config.py` | All business constants: products, lines/rates, holidays, thresholds, cost assumptions |
| `src/data_generator.py` | Synthetic data generator (seed 42) → `data/raw/*.csv` |
| `src/data_loader.py` | Load CSVs, (re)build SQLite DB, query helper |
| `src/data_validation.py` | `validate_frames()` checks → tidy PASS/FAIL report |
| `src/data_transformations.py` | Weekly demand aggregation, stock classification, capacity history |
| `src/forecasting.py` | 4 candidate models, backtest, per-SKU selection, 80% band, forward forecast |
| `src/metrics.py` | MAE / RMSE / WAPE / Bias / cost-of-error (single source of truth) |
| `src/production_planning.py` | Forecast → required/planned hours & cases, shortfall, utilisation |
| `src/inventory_analysis.py` | Stock snapshot, weeks of cover, packaging feasibility, alerts |
| `src/dashboard_common.py` | Cached data getters, theme, heroes/footers shared by all pages |

## Run it locally

```bash
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
.venv/bin/streamlit run app.py
# then open http://localhost:8501
```

On Windows, activate the venv with `.venv\Scripts\activate` and use `python -m streamlit run app.py`.

First load rebuilds `data/processed/scbeverages.db` from the CSVs in `data/raw/` (the `.db` file is git-ignored and regenerated as needed), validates every table, runs the 12-SKU × 4-model backtest and forward forecast, then caches everything in Streamlit — subsequent page loads are fast. To rebuild the database standalone:

```bash
.venv/bin/python -c "from src.data_loader import build_database; print(build_database())"
```

## Tests

```bash
.venv/bin/pytest tests/ -q
```

13 tests: `test_data_quality.py` (3 — all tables load, no missing keys, DB rebuild + query), `test_forecasting.py` (6 — metric identities, cost-of-error direction, model shapes/clipping, seasonal-naive repeat, backtest protocol, interval sanity), `test_production_inventory.py` (4 — historical utilisation, stock-classification thresholds, production-plan identities, inventory & packaging calculations).

## Project layout

```text
southern-cross-sop-dashboard/
├── app.py                  # navigation + Page 1 executive overview
├── pages/                  # Pages 2–7 (forecasting, production, inventory, FY review, evaluation, Data & SQL)
├── src/                    # config, generator, loader, validation, transformations,
│                           # metrics, forecasting, production_planning, inventory_analysis, dashboard_common
├── database/               # schema.sql, queries.sql
├── data/raw/*.csv          # 7 synthetic source tables (committed)
├── data/processed/         # generated SQLite DB (git-ignored, rebuilt on first load)
├── assets/style.css        # dashboard theme
├── .streamlit/config.toml
├── docs/                   # methodology.md, data_dictionary.md, screenshots/
└── tests/                  # 13 pytest tests
```

## Assumptions, limitations & next improvements

- **Synthetic data:** no weather, price-elasticity or competitor effects beyond the generator's seasonality/trend/promotion/holiday terms; inventory is National-only and packaging consumption is 1 unit/case for every material.
- **Forecasting:** the 80% band is a constant-width residual band (does not widen with horizon and is not a full predictive distribution); Holt-Winters can fall back to Seasonal Naive on convergence failure; Random Forest multi-step recursion can drift — the hold-out score per SKU decides what is actually used.
- **Planning:** forward capacity reuses the most recent week's available/maintenance hours as a repeating template; cost-of-error figures are illustrative and assume the error week is the stocking week.
- **Next steps I would take:** horizon-widening intervals (e.g. conformal or quantile methods), SKU × region forecasts reconciled to national, promotional uplift modelling, safety-stock optimisation from service-level targets, and scheduled (nightly/weekly) refits with drift monitoring.

## Disclaimer

Southern Cross Beverages Pty Ltd and all products, figures and alerts shown are fictional/synthetic and created for portfolio purposes. Methods and code are real and fully reproducible from the committed CSVs.

