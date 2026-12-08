"""Load raw CSVs, parse dates, and build the SQLite analytical database."""
from __future__ import annotations

import sqlite3
from pathlib import Path

import pandas as pd

PROJECT_ROOT = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_ROOT / "data" / "raw"
DB_PATH = PROJECT_ROOT / "data" / "processed" / "scbeverages.db"
SCHEMA_PATH = PROJECT_ROOT / "database" / "schema.sql"
TABLES = ["products", "sales", "production", "capacity", "inventory", "packaging", "calendar"]
DATE_COLUMNS = {
    "sales": ["sales_date"],
    "production": ["production_date"],
    "capacity": ["production_date"],
    "inventory": ["snapshot_date"],
    "calendar": ["calendar_date", "week_start", "week_end"],
}


def load_raw() -> dict[str, pd.DataFrame]:
    frames: dict[str, pd.DataFrame] = {}
    for name in TABLES:
        df = pd.read_csv(RAW_DIR / f"{name}.csv")
        for col in DATE_COLUMNS.get(name, []):
            if col in df.columns:
                df[col] = pd.to_datetime(df[col])
        frames[name] = df
    return frames


def build_database(frames: dict[str, pd.DataFrame] | None = None, db_path: Path = DB_PATH) -> Path:
    if frames is None:
        frames = load_raw()
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_PATH.read_text(encoding="utf-8"))
    for name in TABLES:
        df = frames[name].copy()
        for col in DATE_COLUMNS.get(name, []):
            if col in df.columns:
                df[col] = df[col].dt.strftime("%Y-%m-%d")
        df.to_sql(name, conn, if_exists="append", index=False)
    conn.commit()
    conn.close()
    return db_path


def connect(db_path: Path = DB_PATH) -> sqlite3.Connection:
    if not db_path.exists():
        build_database()
    return sqlite3.connect(db_path)


def query(sql: str, params: tuple = ()) -> pd.DataFrame:
    conn = connect()
    try:
        return pd.read_sql_query(sql, conn, params=params)
    finally:
        conn.close()
