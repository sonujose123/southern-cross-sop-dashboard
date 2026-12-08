from __future__ import annotations
import pandas as pd
import streamlit as st
from src import config
from src.dashboard_common import apply_theme, hero, footer, note, get_frames, get_validation, num, NAVY
from src.data_loader import query

apply_theme()
hero("Data & SQL", "Every number on Pages 1-6 can be reproduced from the SQLite database. Validation status, schema and live queries.")
frames = get_frames()
rep = get_validation()
st.markdown("### Data quality")
npass = int((rep["status"]=="PASS").sum()); nfail = int((rep["status"]=="FAIL").sum())
c1, c2, c3 = st.columns(3)
c1.metric("Checks passed", str(npass)); c2.metric("Checks failed", str(nfail)); c3.metric("Tables", "7")
if nfail:
    st.dataframe(rep[rep["status"]=="FAIL"], hide_index=True, width="stretch")
with st.expander("Full validation report"):
    st.dataframe(rep, hide_index=True, width="stretch")
st.markdown("### Row counts")
counts = {k: len(v) for k, v in frames.items()}
st.dataframe(pd.DataFrame({"table": list(counts), "rows": list(counts.values())}), hide_index=True, width="stretch")
st.markdown("### Live SQL (read-only)")
preset = {
 "Weekly demand by SKU (latest 8 weeks)": "SELECT sales_date, product_id, SUM(sales_quantity_cases) AS cases FROM sales GROUP BY sales_date, product_id ORDER BY sales_date DESC, product_id LIMIT 40",
 "Inventory status snapshot": "SELECT product_id, warehouse_region, closing_stock_cases, safety_stock, reorder_level FROM inventory WHERE snapshot_date = (SELECT MAX(snapshot_date) FROM inventory) ORDER BY closing_stock_cases",
 "Line capacity latest week": "SELECT production_line, MAX(production_date) AS week, ROUND(AVG(maximum_capacity_cases),0) AS max_cases, ROUND(AVG(available_hours),1) AS avail_hours FROM capacity GROUP BY production_line",
}
choice = st.selectbox("Preset query", list(preset))
st.code(preset[choice], language="sql")
try:
    df = query(preset[choice])
    st.dataframe(df, hide_index=True, width="stretch")
except Exception as e:
    st.error(str(e))
st.markdown("### Schema")
st.code(open("database/schema.sql", encoding="utf-8").read(), language="sql")
st.markdown("### Data dictionary (summary)")
dd = pd.DataFrame([
 ("sales","sales_date / product_id / region","Weekly grain, Mon-Sun bucket; region in NSW/VIC/QLD/WA/SA"),
 ("sales","sales_quantity_cases / sales_revenue","Demand cases; revenue AUD"),
 ("production","planned/actual/good/rejected_quantity","Line x SKU x week; hours + downtime"),
 ("capacity","available_hours / ideal_production_rate / maximum_capacity_cases","Net hours drives planning"),
 ("inventory","closing_stock_cases / safety_stock / reorder_level","Status = closing vs safety stock"),
 ("packaging","available_quantity / consumption_per_case","Feasibility vs forecast cases"),
 ("products","unit_cost / selling_price / production_line","Margin and line assignment"),
 ("calendar","week_start / week_end / financial_year / season","156 weeks, FY2020-21..FY2022-23"),
], columns=["Table","Key columns","Meaning"])
st.dataframe(dd, hide_index=True, width="stretch")
note("Full dictionary: docs/data_dictionary.md. Database file: data/processed/scbeverages.db (rebuilt from CSVs on load).")
footer()
