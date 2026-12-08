from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src import config
from src.dashboard_common import apply_theme, hero, footer, note, get_frames, get_plan, get_history, style_fig, num, NAVY, TEAL, GOLD, DANGER, LINE_COLORS
from src.production_planning import line_summary

apply_theme()
hero("Production planning", "Can the four lines build the forecast? Required hours = forecast cases / ideal rate, capped by net available hours (available minus planned maintenance).")
frames = get_frames()
plan = get_plan()
hist = get_history()
summ = line_summary(plan, hist)
st.dataframe(summ, hide_index=True, width="stretch")
st.markdown("### Next 8 weeks by line (required vs planned cases)")
fig = go.Figure()
for line, g in plan.groupby("production_line"):
    fig.add_trace(go.Bar(x=g["date"].dt.strftime("%d %b"), y=g["required_cases"], name=line+" required", marker_color=LINE_COLORS[line]))
    fig.add_trace(go.Bar(x=g["date"].dt.strftime("%d %b"), y=g["planned_cases"], name=line+" planned", marker_color=LINE_COLORS[line], opacity=.45))
fig.update_layout(barmode="group")
st.plotly_chart(style_fig(fig, 420, "Required vs planned cases by week and line"), width="stretch")
st.markdown("### Utilisation: forward vs history")
fig2 = go.Figure()
for line, g in plan.groupby("production_line"):
    fig2.add_trace(go.Scatter(x=g["date"], y=g["utilisation_pct"], mode="lines+markers", name=line+" forecast", line=dict(color=LINE_COLORS[line], width=2)))
h = hist.groupby(["production_date","production_line"])["utilisation_pct"].mean().reset_index()
for line, g in h.groupby("production_line"):
    fig2.add_trace(go.Scatter(x=g["production_date"], y=g["utilisation_pct"], mode="lines", name=line+" history avg", line=dict(color=LINE_COLORS[line], width=1, dash="dot")))
fig2.add_hline(y=100, line_color=DANGER, line_dash="dash", annotation_text="100% = full net capacity")
st.plotly_chart(style_fig(fig2, 420, "Line utilisation % (required hours / net available hours)"), width="stretch")
short = plan[plan["capacity_shortfall_cases"] > 0]
if len(short):
    st.markdown("### Capacity shortfalls")
    st.dataframe(short[["date","production_line","required_cases","planned_cases","capacity_shortfall_cases","utilisation_pct"]].rename(columns={"required_cases":"Required","planned_cases":"Planned","capacity_shortfall_cases":"Shortfall"}).round(1), hide_index=True, width="stretch")
else:
    st.success("No capacity shortfall in the next 8 weeks at current ideal rates and maintenance.")
note("Forward capacity uses the most recent capacity week as the template (documented assumption). Recommended production = forecast demand; shortfall = required minus plannable. Historical utilisation = actual output / maximum capacity cases.")
footer()
