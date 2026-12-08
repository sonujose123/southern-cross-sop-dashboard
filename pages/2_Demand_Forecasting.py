from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src import config
from src.dashboard_common import apply_theme, hero, footer, note, get_frames, get_forecasts, style_fig, num, NAVY, TEAL, GOLD, DANGER
from src.data_transformations import weekly_sales_by_product, add_product_info

apply_theme()
hero("Demand forecasting", "Next 8 weeks by SKU: best backtested model per SKU, with an 80% hold-out interval. History is 156 weeks of Monday-Sunday demand.")
frames = get_frames()
metrics, forward, holdout = get_forecasts()
weekly = weekly_sales_by_product(frames)
labels = {r.product_id: f"{r.product_id} - {r.product_name}" for r in frames["products"].itertuples()}
best = metrics.sort_values("WAPE").groupby("product_id").first().reset_index()
sel = st.selectbox("SKU", sorted(labels), format_func=lambda x: labels[x])
ch1, ch2, ch3 = st.columns(3)
row = forward[forward["product_id"] == sel]
brow = best[best["product_id"] == sel].iloc[0]
last4 = float(weekly[weekly["product_id"] == sel].sort_values("sales_date")["demand_cases"].tail(4).mean())
ch1.metric("8-week forecast", num(row["forecast_demand_cases"].sum()), "cases")
ch2.metric("Best model (hold-out)", str(brow["Model"]), f"WAPE {brow['WAPE']*100:.1f}%")
ch3.metric("Avg vs last 4 weeks", f"{(row['forecast_demand_cases'].mean()-last4)/last4*100:+.1f}%", "per week")
fig = go.Figure()
h = weekly[weekly["product_id"] == sel].sort_values("sales_date")
fig.add_trace(go.Scatter(x=h["sales_date"], y=h["demand_cases"], mode="lines", name="Actual", line=dict(color=NAVY, width=2)))
f = row.sort_values("date")
fig.add_trace(go.Scatter(x=f["date"], y=f["forecast_demand_cases"], mode="lines+markers", name="Forecast", line=dict(color=TEAL, width=2, dash="dash")))
fig.add_trace(go.Scatter(x=list(f["date"])+list(f["date"][::-1]), y=list(f["upper_80"])+list(f["lower_80"][::-1]), fill="toself", fillcolor="rgba(14,124,123,.15)", line=dict(width=0), name="80% interval"))
st.plotly_chart(style_fig(fig, 420, f"Weekly demand and 8-week forecast - {labels[sel]}"), width="stretch")
st.markdown("### All SKUs: next 8 weeks")
fw = forward.copy()
fw["SKU"] = fw["product_id"].map(labels)
piv = fw.pivot_table(index="SKU", columns="date", values="forecast_demand_cases", aggfunc="sum")
st.dataframe(piv.round(0), width="stretch")
st.markdown("### Hold-out check (last 13 weeks, best model)")
fig2 = go.Figure()
hh = holdout[(holdout["product_id"] == sel) & (holdout["is_best"])].sort_values("date")
fig2.add_trace(go.Scatter(x=hh["date"], y=hh["actual"], mode="lines+markers", name="Actual", line=dict(color=NAVY, width=2)))
fig2.add_trace(go.Scatter(x=hh["date"], y=hh["forecast"], mode="lines+markers", name="Forecast", line=dict(color=DANGER, width=2, dash="dash")))
st.plotly_chart(style_fig(fig2, 340, "Hold-out: actual vs best-model forecast"), width="stretch")
note("Interval = forecast +/- 1.28 x hold-out RMSE (approx. 80%). It is a planning band derived from residuals, not a full predictive distribution. Models and protocol: docs/methodology.md; scoring detail: Page 6.")
st.dataframe(forward[["date","product_id","forecast_demand_cases","lower_80","upper_80","model","change_vs_last4_pct"]].rename(columns={"forecast_demand_cases":"Forecast cases","lower_80":"Lower 80%","upper_80":"Upper 80%","change_vs_last4_pct":"Change vs last 4wk %"}), hide_index=True, width="stretch")
footer()
