import pandas as pd
import pytest

from cocoa_desk import cot, prices, storage
from cocoa_desk.sample_data import make_sample


def test_upsert_new_rows_win():
    old = pd.DataFrame({"date": pd.to_datetime(["2026-01-01", "2026-01-02"]), "symbol": "x", "close": [1.0, 2.0]})
    new = pd.DataFrame({"date": pd.to_datetime(["2026-01-02", "2026-01-03"]), "symbol": "x", "close": [20.0, 3.0]})
    out = storage.upsert(old, new, keys=["symbol", "date"])
    assert list(out["close"]) == [1.0, 20.0, 3.0]


def test_csv_roundtrip(tmp_path):
    df = pd.DataFrame({"date": pd.to_datetime(["2026-01-01"]), "symbol": "x", "close": [1.5]})
    path = tmp_path / "p.csv"
    storage.save_csv(df, path)
    back = storage.load_csv(path)
    assert back["date"].iloc[0] == pd.Timestamp("2026-01-01")
    assert back["close"].iloc[0] == 1.5


def test_duckdb_query():
    df = pd.DataFrame({"symbol": ["a", "a", "b"], "close": [1, 3, 5]})
    out = storage.query("SELECT symbol, AVG(close) AS avg FROM t GROUP BY symbol ORDER BY symbol", t=df)
    assert list(out["avg"]) == [2, 5]


def test_summary_stats():
    idx = pd.bdate_range("2025-01-01", periods=400)
    close = pd.Series(range(100, 500), index=idx, dtype=float)
    s = prices.summary_stats(close)
    assert s["last"] == 499
    assert s["daily_pct"] == pytest.approx((499 / 498 - 1) * 100)
    assert s["yearly_pct"] > 0
    assert prices.trend_signal(close) == "Uptrend"


def test_parse_cot_net_positions():
    records = [
        {"report_date_as_yyyy_mm_dd": "2026-11-24T00:00:00.000", "open_interest_all": "100000",
         "m_money_positions_long_all": "20000", "m_money_positions_short_all": "36000",
         "prod_merc_positions_long": "40000", "prod_merc_positions_short": "60000"},
        {"report_date_as_yyyy_mm_dd": "2026-11-17T00:00:00.000", "open_interest_all": "102000",
         "m_money_positions_long_all": "19000", "m_money_positions_short_all": "38000",
         "prod_merc_positions_long": "40000", "prod_merc_positions_short": "61000"},
    ]
    df = cot.parse_cot(records)
    assert list(df["date"]) == [pd.Timestamp("2026-11-17"), pd.Timestamp("2026-11-24")]  # sorted
    assert df["mm_net"].iloc[-1] == -16000
    assert df["mm_net_pct_oi"].iloc[-1] == pytest.approx(-16.0)


def test_short_covering_flag():
    dates = pd.to_datetime(["2026-11-10", "2026-11-17"])
    c = pd.DataFrame({"date": dates, "open_interest": [100_000, 95_000], "mm_net": [-20_000, -15_000]})
    close = pd.Series([5000.0, 5400.0], index=dates)
    flags = cot.short_covering_flags(c, close)
    assert flags["read"].iloc[-1] == "Short covering"


def test_sample_data_shapes():
    px, ct = make_sample()
    assert set(px["symbol"]) == {"cocoa_ny", "gbpusd"}
    assert {"mm_net", "open_interest"} <= set(ct.columns)
