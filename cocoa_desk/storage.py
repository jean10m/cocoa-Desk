"""Read, merge and save the CSV tables, and query them with DuckDB."""
from __future__ import annotations

from pathlib import Path

import duckdb
import pandas as pd


def load_csv(path: Path, date_col: str = "date") -> pd.DataFrame:
    """Load a table, or return an empty frame if it doesn't exist yet."""
    if not Path(path).exists():
        return pd.DataFrame()
    df = pd.read_csv(path)
    if date_col in df.columns:
        df[date_col] = pd.to_datetime(df[date_col])
    return df


def upsert(existing: pd.DataFrame, new: pd.DataFrame, keys: list[str]) -> pd.DataFrame:
    """Merge new rows into existing ones. New rows win when keys match."""
    if existing.empty:
        combined = new.copy()
    elif new.empty:
        combined = existing.copy()
    else:
        combined = pd.concat([existing, new], ignore_index=True)
    combined = combined.drop_duplicates(subset=keys, keep="last")
    return combined.sort_values(keys).reset_index(drop=True)


def save_csv(df: pd.DataFrame, path: Path) -> None:
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    out = df.copy()
    if "date" in out.columns:
        out["date"] = pd.to_datetime(out["date"]).dt.strftime("%Y-%m-%d")
    out.to_csv(path, index=False)


def query(sql: str, **tables: pd.DataFrame) -> pd.DataFrame:
    """Run SQL over in-memory DataFrames, e.g. query("SELECT * FROM prices", prices=df)."""
    con = duckdb.connect()
    try:
        for name, frame in tables.items():
            con.register(name, frame)
        return con.execute(sql).df()
    finally:
        con.close()
