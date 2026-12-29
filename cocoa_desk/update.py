"""Fetch the latest data and save it to data/*.csv.

Run:  python -m cocoa_desk.update
"""
from __future__ import annotations

import sys

from . import config, cot, prices, storage


def update_prices() -> None:
    print("Updating prices...")
    existing = storage.load_csv(config.PRICES_CSV)
    new = prices.fetch_prices()
    merged = storage.upsert(existing, new, keys=["symbol", "date"])
    storage.save_csv(merged, config.PRICES_CSV)
    print(f"  {len(new)} rows fetched, {len(merged)} rows stored")


def update_cot() -> None:
    print("Updating CFTC positioning...")
    existing = storage.load_csv(config.COT_CSV)
    new = cot.parse_cot(cot.fetch_cot())
    merged = storage.upsert(existing, new, keys=["date"])
    storage.save_csv(merged, config.COT_CSV)
    print(f"  {len(new)} weeks fetched, {len(merged)} weeks stored")


def main() -> int:
    failures = 0
    for step in (update_prices, update_cot):
        try:
            step()
        except Exception as exc:  # keep going so one source can't block the other
            failures += 1
            print(f"  ! {step.__name__} failed: {exc}")
    return 1 if failures == 2 else 0


if __name__ == "__main__":
    sys.exit(main())
