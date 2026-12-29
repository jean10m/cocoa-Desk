"""Daily prices from Yahoo Finance: NY cocoa futures and GBP/USD."""
from __future__ import annotations

import pandas as pd

from . import config


def fetch_prices(start: str = config.HISTORY_START) -> pd.DataFrame:
    """Return a long table: date, symbol, open, high, low, close, volume."""
    import yfinance as yf  # imported here so tests and the app run without it

    frames = []
    for symbol, ticker in config.PRICE_TICKERS.items():
        hist = yf.Ticker(ticker).history(start=start, auto_adjust=False)
        if hist.empty:
            print(f"  ! no data returned for {ticker}")
            continue
        hist = hist.reset_index()
        hist["Date"] = pd.to_datetime(hist["Date"]).dt.tz_localize(None).dt.normalize()
        frames.append(
            pd.DataFrame(
                {
                    "date": hist["Date"],
                    "symbol": symbol,
                    "open": hist["Open"],
                    "high": hist["High"],
                    "low": hist["Low"],
                    "close": hist["Close"],
                    "volume": hist.get("Volume", 0),
                }
            )
        )
    if not frames:
        return pd.DataFrame(columns=["date", "symbol", "open", "high", "low", "close", "volume"])
    return pd.concat(frames, ignore_index=True)


def price_series(prices: pd.DataFrame, symbol: str) -> pd.Series:
    """Closing prices for one symbol, indexed by date."""
    s = prices[prices["symbol"] == symbol].set_index("date")["close"].sort_index()
    return s.astype(float)


def summary_stats(close: pd.Series) -> dict:
    """Headline numbers like a market screen: last price and % changes."""
    close = close.dropna()
    if close.empty:
        return {}
    last_date = close.index[-1]
    last = float(close.iloc[-1])

    def pct_since(days: int) -> float | None:
        past = close[close.index <= last_date - pd.Timedelta(days=days)]
        if past.empty:
            return None
        return (last / float(past.iloc[-1]) - 1) * 100

    prev = float(close.iloc[-2]) if len(close) > 1 else None
    return {
        "date": last_date,
        "last": last,
        "daily_pct": (last / prev - 1) * 100 if prev else None,
        "monthly_pct": pct_since(30),
        "yearly_pct": pct_since(365),
        "high_52w": float(close[close.index > last_date - pd.Timedelta(days=365)].max()),
        "low_52w": float(close[close.index > last_date - pd.Timedelta(days=365)].min()),
    }


def add_moving_averages(close: pd.Series, windows: tuple[int, ...] = (50, 200)) -> pd.DataFrame:
    df = close.to_frame("close")
    for w in windows:
        df[f"ma{w}"] = close.rolling(w).mean()
    return df


def trend_signal(close: pd.Series) -> str:
    """Simple trend read: where the price sits against its 50- and 200-day averages."""
    df = add_moving_averages(close).dropna()
    if df.empty:
        return "Not enough data"
    row = df.iloc[-1]
    if row["close"] > row["ma50"] > row["ma200"]:
        return "Uptrend"
    if row["close"] < row["ma50"] < row["ma200"]:
        return "Downtrend"
    return "Mixed"
