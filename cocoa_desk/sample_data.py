"""Synthetic data so the dashboard and tests run before the first real update.

Clearly labelled as simulated wherever it is shown.
"""
from __future__ import annotations

import numpy as np
import pandas as pd


def make_sample(seed: int = 7, days: int = 900) -> tuple[pd.DataFrame, pd.DataFrame]:
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range(end=pd.Timestamp.today().normalize(), periods=days)

    # mean-reverting walk around $5,000 so the sample looks like a plausible cocoa range
    log_p = np.zeros(days)
    for i in range(1, days):
        log_p[i] = log_p[i - 1] * 0.995 + rng.normal(0, 0.02)
    cocoa = 5000 * np.exp(log_p)
    fx = 1.30 * np.exp(np.cumsum(rng.normal(0, 0.004, days)))

    def frame(symbol, close):
        return pd.DataFrame(
            {
                "date": dates,
                "symbol": symbol,
                "open": close,
                "high": close * 1.01,
                "low": close * 0.99,
                "close": close,
                "volume": rng.integers(5_000, 40_000, days),
            }
        )

    prices = pd.concat([frame("cocoa_ny", cocoa), frame("gbpusd", fx)], ignore_index=True)

    weeks = pd.date_range(end=dates[-1], periods=days // 5, freq="W-TUE")
    n = len(weeks)
    oi = 120_000 + np.cumsum(rng.normal(0, 2_000, n))
    mm_long = 30_000 + np.cumsum(rng.normal(0, 1_500, n))
    mm_short = 35_000 + np.cumsum(rng.normal(0, 1_500, n))
    cot = pd.DataFrame(
        {
            "date": weeks,
            "open_interest": oi,
            "mm_long": mm_long.clip(1_000),
            "mm_short": mm_short.clip(1_000),
            "prod_long": 50_000.0,
            "prod_short": 70_000.0,
            "swap_long": 10_000.0,
            "swap_short": 5_000.0,
        }
    )
    cot["mm_net"] = cot["mm_long"] - cot["mm_short"]
    cot["prod_net"] = cot["prod_long"] - cot["prod_short"]
    cot["mm_net_pct_oi"] = cot["mm_net"] / cot["open_interest"] * 100
    return prices, cot
