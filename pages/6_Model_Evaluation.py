from __future__ import annotations
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
from src import config
from src.dashboard_common import apply_theme, hero, footer, note, get_frames, get_forecasts, style_fig, num, NAVY, TEAL, GOLD, DANGER, WARN
from src.metrics import cost_of_error

apply_theme()
hero("Model evaluation", "Chronological 13-week hold-out: four methods scored per SKU. WAPE is primary; MAE, RMSE and bias are shown alongside.")
frames = get_frames()
metrics, forward, holdout = get_forecasts()
avg = metrics.groupby("Model", as_index=False).agg(WAPE=("WAPE","mean"), MAE=("MAE","mean"), RMSE=("RMSE","mean"), Bias=("Bias","mean"))
avg = avg.sort_values("WAPE")
st.dataframe(avg.round(3), hide_index=True, width="stretch")
fig = go.Figure(go.Bar(x=avg["Model"], y=avg["WAPE"]*100, marker_color=[TEAL if i==0 else NAVY for i in range(len(avg))], name="Mean WAPE %"))
st.plotly_chart(style_fig(fig, 380, "Mean hold-out WAPE by model (%)"), width="stretch")
st.markdown("### Per-SKU WAPE")
piv = metrics.pivot_table(index="product_id", columns="Model", values="WAPE", aggfunc="first")
st.dataframe((piv*100).round(1), width="stretch")
st.caption("Best model per SKU (lowest WAPE) drives the Page 2 forward forecast.")
st.markdown("### What forecast error costs (illustrative, hold-out)")
prod = frames["products"].set_index("product_id")
rows = []
ho = holdout[holdout["is_best"]] if "is_best" in holdout.columns else holdout
for pid, g in ho.groupby("product_id"):
    uc = float(prod.loc[pid, "unit_cost"]); sp = float(prod.loc[pid, "selling_price"])
    g = g.sort_values("date")
    c = cost_of_error(g["actual"].values, g["forecast"].values, uc, sp)
    rows.append({"product_id": pid, "model": str(g["model"].iloc[0]) if len(g) else "",
                 "Lost margin (under-forecast)": c["Lost margin (under-forecast)"],
                 "Holding cost (over-forecast)": c["Holding cost (over-forecast)"],
                 "Total illustrative cost": c["Total illustrative cost"]})
cost = pd.DataFrame(rows)
st.dataframe(cost.round(0), hide_index=True, width="stretch")
tot = cost["Total illustrative cost"].sum() if len(cost) else 0
st.metric("Total hold-out cost (best models)", num(tot, 0), "AUD, 13 weeks x 12 SKUs")
fig2 = go.Figure()
fig2.add_trace(go.Bar(x=cost["product_id"], y=cost["Lost margin (under-forecast)"], name="Lost margin", marker_color=DANGER))
fig2.add_trace(go.Bar(x=cost["product_id"], y=cost["Holding cost (over-forecast)"], name="Holding", marker_color=GOLD))
fig2.update_layout(barmode="stack")
st.plotly_chart(style_fig(fig2, 380, "Illustrative cost of error by SKU (AUD)"), width="stretch")
note("Missed cases (actual > forecast) are valued at lost unit margin (price - cost). Excess cases (forecast > actual) carry holding cost per case-week plus a capital approximation. Illustrative only - see docs/methodology.md.")
footer()
