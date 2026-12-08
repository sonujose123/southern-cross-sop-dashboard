from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src import config
from src.dashboard_common import apply_theme, hero, footer, note, get_frames, style_fig, num, NAVY, TEAL, GOLD, DANGER, CATEGORY_COLORS
from src.data_transformations import weekly_sales_by_product, add_product_info

apply_theme()
hero("Operating review", "Three financial years (FY2020-21 to FY2022-23) of actual demand, revenue and production efficiency.")
frames = get_frames()
weekly = weekly_sales_by_product(frames)
cal = frames["calendar"].copy()
weekly = weekly.merge(cal[["week_start","financial_year","season","month"]], left_on="sales_date", right_on="week_start", how="left")
fy = weekly.groupby("financial_year", as_index=False).agg(demand_cases=("demand_cases","sum"), revenue_aud=("revenue_aud","sum"))
st.dataframe(fy.round(0), hide_index=True, width="stretch")
c1, c2 = st.columns(2)
with c1:
    fig = go.Figure(go.Bar(x=fy["financial_year"], y=fy["demand_cases"], marker_color=TEAL, name="Cases"))
    st.plotly_chart(style_fig(fig, 340, "Demand cases by financial year"), width="stretch")
with c2:
    fig = go.Figure(go.Bar(x=fy["financial_year"], y=fy["revenue_aud"], marker_color=GOLD, name="Revenue"))
    st.plotly_chart(style_fig(fig, 340, "Revenue (AUD) by financial year"), width="stretch")
st.markdown("### Seasonality (average weekly cases)")
sea = weekly.groupby("season", as_index=False)["demand_cases"].mean()
fig = go.Figure(go.Bar(x=sea["season"], y=sea["demand_cases"], marker_color=NAVY))
st.plotly_chart(style_fig(fig, 340, "Mean weekly cases by season"), width="stretch")
st.markdown("### Category mix over time")
cat = add_product_info(weekly, frames)
piv = cat.pivot_table(index="sales_date", columns="product_category", values="demand_cases", aggfunc="sum").fillna(0)
fig = go.Figure()
for cname in piv.columns:
    fig.add_trace(go.Scatter(x=piv.index, y=piv[cname], mode="lines", name=cname, stackgroup="one", line=dict(color=CATEGORY_COLORS.get(cname, NAVY), width=1)))
st.plotly_chart(style_fig(fig, 400, "Weekly cases stacked by category"), width="stretch")
st.markdown("### Production efficiency")
prod = frames["production"].copy()
prod["yield_pct"] = prod["good_quantity"] / prod["actual_quantity"] * 100
eff = prod.groupby("production_line", as_index=False).agg(yield_pct=("yield_pct","mean"), downtime_hours=("downtime_hours","sum"), reject_rate=("rejected_quantity", lambda s: 0))
eff_rate = (prod.groupby("production_line").apply(lambda d: d["rejected_quantity"].sum()/d["actual_quantity"].sum()*100, include_groups=False)).reset_index(name="reject_pct")
eff = eff.merge(eff_rate, on="production_line")
st.dataframe(eff[["production_line","yield_pct","reject_pct","downtime_hours"]].round(1), hide_index=True, width="stretch")
note("Financial year = Australian FY (July-June) from the calendar table. Efficiency: yield = good / actual quantity; reject rate = rejected / actual.")
footer()
