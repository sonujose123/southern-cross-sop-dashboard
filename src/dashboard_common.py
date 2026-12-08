"""Shared Streamlit helpers: cached data, theme, chart defaults, page chrome."""
from __future__ import annotations

from pathlib import Path

import plotly.graph_objects as go
import streamlit as st

from src import config
from src.data_loader import load_raw, build_database
from src.data_transformations import weekly_sales_by_product
from src.forecasting import build_forecast_tables
from src.inventory_analysis import inventory_snapshot, packaging_feasibility, inventory_alerts
from src.production_planning import build_production_plan, line_utilisation_history, line_summary
from src.data_validation import validate_frames

PROJECT_ROOT = Path(__file__).resolve().parent.parent

NAVY = "#0f2b46"
TEAL = "#0e7c7b"
GOLD = "#d9a441"
SAND = "#f7f4ee"
DANGER = "#c0392b"
WARN = "#e67e22"
OK = "#1e8449"
MUTED = "#5b6b7a"
CATEGORY_COLORS = {
    "Bottled water": "#2471a3", "Flavoured water": "#17a589",
    "Orange juice": "#e67e22", "Apple juice": "#ca6f1e",
    "Energy drinks": "#7d3c98", "Sports drinks": "#2e86c1",
}
LINE_COLORS = {"Line 1": "#2471a3", "Line 2": "#17a589", "Line 3": "#e67e22", "Line 4": "#7d3c98"}
STATUS_COLORS = {"Healthy": OK, "Low": WARN, "Critical": DANGER, "Potential stockout": "#641e16"}


def apply_theme() -> None:
    try:
        st.set_page_config(page_title=config.COMPANY_NAME, layout='wide', initial_sidebar_state='expanded')
    except Exception:
        pass
    css_path = PROJECT_ROOT / "assets" / "style.css"
    if css_path.exists():
        st.markdown(f"<style>{css_path.read_text(encoding='utf-8')}</style>", unsafe_allow_html=True)


def hero(title: str, subtitle: str, kicker: str = "Southern Cross Beverages · Supply & Demand Planning") -> None:
    st.markdown(f"""<div class="scb-hero"><div class="scb-kicker">{kicker}</div>
<h1>{title}</h1><p>{subtitle}</p></div>""", unsafe_allow_html=True)


def note(text: str) -> None:
    st.markdown(f'<div class="scb-note">{text}</div>', unsafe_allow_html=True)


def footer() -> None:
    st.markdown(f"""<div class="scb-foot">{config.COMPANY_NAME} · {config.DATA_NOTE}
<br>History: 156 weeks ({config.HISTORY_START:%d %b %Y} – {config.HISTORY_END:%d %b %Y}) · 12 SKUs · 4 production lines · 5 regions. All figures AUD, cases unless stated.</div>""", unsafe_allow_html=True)


@st.cache_data(show_spinner="Loading data…")
def get_frames():
    frames = load_raw()
    build_database(frames)
    return frames


@st.cache_data(show_spinner="Running forecasts (seasonal naive, moving average, Holt-Winters, random forest)…")
def get_forecasts():
    frames = get_frames()
    weekly = weekly_sales_by_product(frames)
    return build_forecast_tables(weekly)


@st.cache_data(show_spinner="Building production plan…")
def get_plan():
    frames = get_frames()
    _, forward, _ = get_forecasts()
    return build_production_plan(forward, frames)


@st.cache_data(show_spinner="Analysing inventory and packaging…")
def get_inventory():
    frames = get_frames()
    _, forward, _ = get_forecasts()
    snap = inventory_snapshot(frames)
    pack = packaging_feasibility(frames, forward)
    return snap, pack, inventory_alerts(snap, pack)


@st.cache_data(show_spinner="Validating data quality…")
def get_validation():
    return validate_frames(get_frames())


@st.cache_data(show_spinner=False)
def get_history():
    return line_utilisation_history(get_frames())


def product_labels(frames) -> dict[str, str]:
    return {r.product_id: f"{r.product_id} — {r.product_name}" for r in frames["products"].itertuples()}


def style_fig(fig: go.Figure, height: int = 380, title: str | None = None) -> go.Figure:
    fig.update_layout(height=height, template="plotly_white",
                      title=dict(text=title, font=dict(color=NAVY, size=15)) if title else None,
                      font=dict(color="#1a2b3c", size=12), paper_bgcolor="white",
                      plot_bgcolor="white", margin=dict(l=50, r=20, t=50 if title else 20, b=45),
                      legend=dict(orientation="h", y=1.12, x=0, font=dict(size=11)))
    fig.update_xaxes(gridcolor="#e8e2d4", zerolinecolor="#cfc7b0")
    fig.update_yaxes(gridcolor="#e8e2d4", zerolinecolor="#cfc7b0")
    return fig


def money(v: float) -> str:
    return f"A${v:,.0f}"


def num(v: float, dec: int = 0) -> str:
    return f"{v:,.{dec}f}"
