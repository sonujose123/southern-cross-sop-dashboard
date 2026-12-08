from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src import config
from src.dashboard_common import apply_theme, hero, footer, note, get_frames, get_inventory, style_fig, num, NAVY, TEAL, GOLD, DANGER, WARN, STATUS_COLORS
from src.inventory_analysis import stock_trend

apply_theme()
hero("Inventory risk", "Latest finished-goods snapshot vs safety stock, plus packaging cover against the 8-week forecast.")
frames = get_frames()
snap, pack, alerts = get_inventory()
st.markdown("### Alerts")
if alerts:
    for a in alerts:
        st.markdown("- " + a)
else:
    st.success("No alerts.")
st.markdown("### SKU status (latest snapshot)")
disp = snap[["product_id","product_name","warehouse_region","closing_stock_cases","safety_stock","reorder_level","cover_multiple","weeks_of_cover","status","below_reorder"]].copy()
disp["cover_multiple"] = disp["cover_multiple"].round(2)
disp["weeks_of_cover"] = disp["weeks_of_cover"].round(1)
st.dataframe(disp, hide_index=True, width="stretch", column_config={"status": st.column_config.SelectboxColumn(options=["Healthy","Low","Critical","Potential stockout"])})
fig = go.Figure(go.Bar(x=snap["product_id"], y=snap["cover_multiple"], marker_color=[STATUS_COLORS.get(s, NAVY) for s in snap["status"]]))
fig.add_hline(y=1.0, line_color=WARN, line_dash="dash", annotation_text="1.0x safety stock (Low)")
fig.add_hline(y=0.5, line_color=DANGER, line_dash="dash", annotation_text="0.5x (Critical)")
st.plotly_chart(style_fig(fig, 380, "Cover multiple = closing stock / safety stock"), width="stretch")
sel = st.selectbox("SKU trend", sorted(snap["product_id"].unique()))
tr = stock_trend(frames, sel, 26)
fig2 = go.Figure()
fig2.add_trace(go.Scatter(x=tr["snapshot_date"], y=tr["closing_stock_cases"], mode="lines+markers", name="Closing stock", line=dict(color=NAVY, width=2)))
fig2.add_trace(go.Scatter(x=tr["snapshot_date"], y=tr["safety_stock"], mode="lines", name="Safety stock", line=dict(color=DANGER, width=2, dash="dash")))
fig2.add_trace(go.Scatter(x=tr["snapshot_date"], y=tr["reorder_level"], mode="lines", name="Reorder level", line=dict(color=GOLD, width=2, dash="dot")))
st.plotly_chart(style_fig(fig2, 360, f"Stock trend (26 weeks) - {sel}"), width="stretch")
st.markdown("### Packaging feasibility (8-week forecast)")
pdisp = pack[["packaging_material_id","product_id","available_quantity","reorder_level","weeks_of_packaging","required_peak_week","single_week_feasible","eight_week_cover_sufficient","below_reorder"]].copy()
pdisp["weeks_of_packaging"] = pdisp["weeks_of_packaging"].round(1)
st.dataframe(pdisp, hide_index=True, width="stretch")
fig3 = go.Figure(go.Bar(x=pack["packaging_material_id"], y=pack["weeks_of_packaging"], marker_color=[DANGER if w < 1 else (WARN if w < 8 else TEAL) for w in pack["weeks_of_packaging"]]))
fig3.add_hline(y=1, line_color=DANGER, line_dash="dash", annotation_text="1 week")
fig3.add_hline(y=8, line_color=NAVY, line_dash="dash", annotation_text="8 weeks (plan horizon)")
st.plotly_chart(style_fig(fig3, 420, "Weeks of packaging cover at trailing demand"), width="stretch")
note("Status thresholds: Critical below 0.5x safety stock, Low below 1.0x. Packaging covenant: each forecast week requirement must fit available stock; single_week_feasible flags breaches. Weeks of cover uses trailing 13-week average demand.")
footer()
