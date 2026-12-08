import pandas as pd
from src.data_loader import load_raw, build_database, query
from src import config
from src.data_validation import validate_frames

def test_all_tables_load():
    frames = load_raw()
    assert set(frames) == {"products","sales","production","capacity","inventory","packaging","calendar"}
    assert len(frames["products"]) == 12
    assert len(frames["calendar"]) == 156

def test_no_missing_key_fields():
    frames = load_raw()
    rep = validate_frames(frames)
    fails = rep[rep["status"] == "FAIL"]
    assert fails.empty, fails.to_string()

def test_database_rebuild_and_query():
    p = build_database()
    assert p.exists()
    df = query("SELECT COUNT(*) AS n FROM sales")
    assert int(df["n"].iloc[0]) > 0
    ts = query("SELECT MIN(sales_date) AS mn, MAX(sales_date) AS mx FROM sales")
    assert str(ts["mn"].iloc[0]) == "2020-07-06"
