# Methodology — Southern Cross Beverages dashboard

## 1. Forecasting (Page 2 & 6)
- **Level:** national weekly demand per SKU (sum over regions). 156-week series.
- **Candidates:** (1) Seasonal Naive (t−52), (2) Moving Average (last 4 weeks, flat), (3) Holt-Winters exponential smoothing — additive trend, damped, additive seasonality with 52-week period, (4) Random Forest on lag features [1,2,4,8,13,26,52] + 4wk/52wk means, recursive multi-step.
- **Protocol (no leakage):** train on weeks 1–143, score all four on the held-out weeks 144–156 (13 weeks). Primary metric **WAPE** = Σ|actual−forecast| / Σ|actual|; also MAE, RMSE, Bias = Σ(forecast−actual)/Σactual.
- **Selection:** lowest hold-out WAPE per SKU. Winner refit on all 156 weeks → 8-week forward forecast.
- **80% band:** forecast ± 1.28 × hold-out RMSE of the chosen model (normal approx.). A planning band from residuals, *not* a full predictive distribution; it does not widen with horizon.
- **Limits:** Holt-Winters sometimes fails to converge and falls back to Seasonal Naive (documented in code). RF multi-step recursion can drift; its hold-out score decides whether it is used.

## 2. Production planning (Page 3)
For each line × future week:
- required_cases = Σ SKU forecasts on that line
- required_hours = required_cases / ideal_rate (cases/hour, from capacity template)
- net_available_hours = available_hours − planned_maintenance_hours (most recent capacity week used as forward template — documented assumption; capacity is weekly-recurrent in this synthetic data)
- planned_hours = min(required_hours, net_available_hours); planned_cases = planned_hours × rate
- capacity_shortfall_cases = max(required − planned, 0); utilisation_pct = required_hours / net_available_hours × 100 (>100% = over capacity)
- Historical utilisation = actual_cases / maximum_capacity_cases × 100.

## 3. Inventory & packaging (Page 4)
- **Status:** Critical if closing < 0.5 × safety_stock; Low if < 1.0 ×; Potential stockout if closing ≤ 0; else Healthy (`src/config.py` thresholds).
- **Weeks of cover** = closing / trailing-13-week average weekly demand. **Inventory value** = closing × unit_cost.
- **Packaging:** required = cases × consumption_per_case. Weeks of packaging = available / (avg weekly cases × consumption). Covenant check: peak-week requirement ≤ available (`single_week_feasible`) and 8-week total ≤ available. Breaches and below-reorder materials generate alerts.

## 4. Cost of error (Page 6, illustrative)
- Under-forecast case → lost margin (selling_price − unit_cost).
- Over-forecast case → holding cost 0.06 AUD/case-week + 0.5% of unit cost/week capital approximation.
- Illustrative only; assumes the error week is the stocking week.

## 5. Data quality (Page 7)
Every load is validated (`src/data_validation.py`): required columns, unique keys, no missing key fields, non-negative quantities/prices, calendar continuity (exactly 156 Mondays 2020-07-06…2023-06-19 week-starts), referential integrity, row counts (12/48/156). The same checks back `tests/test_data_quality.py`.

## 6. Known simplifications
Synthetic data: no weather, price elasticity or competitor effects beyond seasonality/trend/promo/holiday terms in the generator; capacity template assumption above; inventory snapshot is National only; packaging consumption = 1 unit/case for all materials.
