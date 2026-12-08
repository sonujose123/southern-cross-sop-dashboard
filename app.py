from __future__ import annotations
import pandas as pd
import streamlit as st
from src import config
from src.dashboard_common import (apply_theme, hero, footer, get_frames, get_forecasts, get_plan, get_inventory, num)
from src.data_transformations import weekly_sales_by_product, add_product_info

apply_theme()

def home() -> None:
    frames = get_frames()
    _, forward, _ = get_forecasts()
    plan = get_plan()
    snap, pack, alerts = get_inventory()
    hero("Executive overview", config.COMPANY_TAGLINE + " - weekly demand, production capacity and finished-goods inventory across 12 SKUs, 4 lines and 5 regions.")
    weekly = weekly_sales_by_product(frames)
    last_date = weekly["sales_date"].max()
    recent = weekly[weekly["sales_date"] > last_date - pd.Timedelta(weeks=13)]
    prod = frames["products"]
    crit = int((snap["status"] == "Critical").sum())
    low = int((snap["status"] == "Low").sum())
    ot_stock = int((snap["status"] == "Potential stockout").sum())
    shortfall_8wk = float(plan["capacity_shortfall_cases"].sum())
    lines_over = int((plan.groupby("production_line")["utilisation_pct"].max() > 100).sum())
    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("13-week demand", num(recent["demand_cases"].sum()), "cases, actual")
    c2.metric("Next 8 weeks (forecast)", num(forward["forecast_demand_cases"].sum()), "cases, best model / SKU")
    c3.metric("Lines over capacity", num(lines_over), "of 4 lines, peak week")
    c4.metric("SKUs at risk", str(crit + low + ot_stock), str(crit) + " critical / " + str(low) + " low / " + str(ot_stock) + " stockout")
    c5.metric("8-week capacity shortfall", num(shortfall_8wk), "cases (see Page 3)")
    pack_block = int((~pack["single_week_feasible"]).sum())
    st.markdown("## What needs attention")
    if alerts:
        for a in alerts[:8]:
            icon = "🔴" if ("CRITICAL" in a or "stockout" in a) else ("🟠" if "LOW" in a else "🟡")
            st.markdown(icon + " " + a)
        if len(alerts) > 8:
            st.caption("...and " + str(len(alerts) - 8) + " more alerts on Page 4 (Inventory risk).")
    else:
        st.success("No critical inventory or packaging alerts at the latest snapshot.")
    if pack_block:
        st.caption("Packaging that cannot cover even one peak forecast week: " + str(pack_block) + " materials (Page 4).")
    st.markdown("## Demand picture")
    st.markdown("<div class='scb-note'>Weekly buckets run Monday-Sunday. Australian summer peaks (Dec-Feb) drive bottled water, sports and energy drinks; juice is steadier. Forward bars use the best backtested model per SKU with an 80% hold-out interval.</div>", unsafe_allow_html=True)
    top = weekly.groupby("product_id", as_index=False)["demand_cases"].sum().sort_values("demand_cases", ascending=False).head(8)
    top = add_product_info(top, frames)
    left, right = st.columns([3, 2])
    with left:
        st.dataframe(top[["product_id", "product_name", "product_category", "demand_cases"]].rename(columns={"demand_cases": "3-year cases"}), hide_index=True, width="stretch")
    with right:
        st.dataframe(prod[["product_id", "product_category", "production_line", "unit_cost", "selling_price"]].rename(columns={"unit_cost": "Cost/case", "selling_price": "Price/case"}), hide_index=True, width="stretch")
    st.markdown("## How to use this dashboard")
    st.markdown("Page 2 Demand forecasting / Page 3 Production planning / Page 4 Inventory risk / Page 5 Operating review / Page 6 Model evaluation / Page 7 Data and SQL - see sidebar.")
    st.markdown("<div class='scb-note'>Forecast = best of Seasonal Naive / 4-week Moving Average / Holt-Winters / Random Forest by 13-week hold-out WAPE per SKU. Production hours = forecast cases / ideal rate. Inventory status vs safety stock (Critical below 0.5x, Low below 1.0x).</div>", unsafe_allow_html=True)
    footer()

pages = [
    st.Page(home, title="Executive overview", icon=":material/home:", default=True),
    st.Page("pages/2_Demand_Forecasting.py", title="Demand forecasting", icon=":material/trending_up:"),
    st.Page("pages/3_Production_Planning.py", title="Production planning", icon=":material/factory:"),
    st.Page("pages/4_Inventory_Risk.py", title="Inventory risk", icon=":material/inventory_2:"),
    st.Page("pages/5_Operating_Review.py", title="Operating review", icon=":material/bar_chart:"),
    st.Page("pages/6_Model_Evaluation.py", title="Model evaluation", icon=":material/leaderboard:"),
    st.Page("pages/7_Data_and_SQL.py", title="Data & SQL", icon=":material/table:"),
]
st.navigation(pages, position="sidebar").run()
