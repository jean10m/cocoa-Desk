"""CFTC Commitments of Traders for ICE New York cocoa.

Source: CFTC public reporting API (Disaggregated, futures only), published
every Friday for positions as of the previous Tuesday.
"""
from __future__ import annotations

import pandas as pd
import requests

from . import config

# Our column name -> candidate field names in the CFTC dataset
FIELDS = {
    "open_interest": ["open_interest_all"],
    "mm_long": ["m_money_positions_long_all", "m_money_positions_long"],
    "mm_short": ["m_money_positions_short_all", "m_money_positions_short"],
    "prod_long": ["prod_merc_positions_long", "prod_merc_positions_long_all"],
    "prod_short": ["prod_merc_positions_short", "prod_merc_positions_short_all"],
    "swap_long": ["swap_positions_long_all", "swap_positions_long"],
    "swap_short": ["swap__positions_short_all", "swap_positions_short_all", "swap_positions_short"],
}
DATE_FIELDS = ["report_date_as_yyyy_mm_dd", "report_date_as_yyyy_mm_dd_t"]


def fetch_cot(start: str = config.COT_START, timeout: int = 60) -> list[dict]:
    params = {
        "$where": (
            f"cftc_contract_market_code='{config.COT_COCOA_CODE}' "
            f"AND report_date_as_yyyy_mm_dd >= '{start}T00:00:00'"
        ),
        "$order": "report_date_as_yyyy_mm_dd",
        "$limit": 50000,
    }
    resp = requests.get(config.COT_URL, params=params, timeout=timeout)
    resp.raise_for_status()
    return resp.json()


def _first(record: dict, names: list[str]):
    for n in names:
        if n in record and record[n] not in (None, ""):
            return record[n]
    return None


def parse_cot(records: list[dict]) -> pd.DataFrame:
    """Turn raw CFTC records into a tidy weekly table with net positions."""
    rows = []
    for r in records:
        date = _first(r, DATE_FIELDS)
        if date is None:
            continue
        row = {"date": pd.to_datetime(date).normalize()}
        for col, names in FIELDS.items():
            val = _first(r, names)
            row[col] = float(val) if val is not None else None
        rows.append(row)

    df = pd.DataFrame(rows)
    if df.empty:
        return df
    df = df.sort_values("date").drop_duplicates("date", keep="last").reset_index(drop=True)
    df["mm_net"] = df["mm_long"] - df["mm_short"]
    df["prod_net"] = df["prod_long"] - df["prod_short"]
    df["mm_net_pct_oi"] = df["mm_net"] / df["open_interest"] * 100
    return df


def positioning_zscore(mm_net: pd.Series, window: int = 156) -> pd.Series:
    """How extreme fund positioning is vs. the last ~3 years (156 weeks)."""
    mean = mm_net.rolling(window, min_periods=26).mean()
    std = mm_net.rolling(window, min_periods=26).std()
    return (mm_net - mean) / std


def short_covering_flags(cot: pd.DataFrame, close: pd.Series) -> pd.DataFrame:
    """Tag each COT week with what moved price.

    - Short covering: price up, funds' net position up, open interest down
      (positions being closed, i.e. shorts buying back)
    - New buying: price up and open interest up
    - Long liquidation: price down, open interest down
    - New selling: price down and open interest up
    """
    if cot.empty or close.empty:
        return pd.DataFrame()
    weekly_close = close.reindex(cot["date"], method="ffill").to_numpy()
    out = cot[["date", "open_interest", "mm_net"]].copy()
    out["close"] = weekly_close
    out["price_chg"] = out["close"].diff()
    out["oi_chg"] = out["open_interest"].diff()
    out["mm_net_chg"] = out["mm_net"].diff()

    def label(row) -> str:
        if pd.isna(row.price_chg) or pd.isna(row.oi_chg):
            return ""
        if row.price_chg > 0 and row.oi_chg < 0 and row.mm_net_chg > 0:
            return "Short covering"
        if row.price_chg > 0 and row.oi_chg >= 0:
            return "New buying"
        if row.price_chg < 0 and row.oi_chg < 0:
            return "Long liquidation"
        if row.price_chg < 0 and row.oi_chg >= 0:
            return "New selling"
        return ""

    out["read"] = out.apply(label, axis=1)
    return out
