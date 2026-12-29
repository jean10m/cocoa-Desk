"""Central settings for Cocoa Desk."""
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
MANUAL_DIR = DATA_DIR / "manual"

# Yahoo Finance tickers
PRICE_TICKERS = {
    "cocoa_ny": "CC=F",    # ICE New York cocoa, continuous front month, USD per tonne
    "gbpusd": "GBPUSD=X",  # used to convert London (GBP) prices and for FX P&L later
}

# How far back to load on the first run
HISTORY_START = "2018-01-01"

# CFTC Commitments of Traders: Disaggregated, futures only (Socrata dataset)
COT_URL = "https://publicreporting.cftc.gov/resource/72hh-3qpy.json"
COT_COCOA_CODE = "073732"  # ICE Futures U.S. cocoa
COT_START = "2018-01-01"

# Contract size, used by the paper-trading desk later
TONNES_PER_LOT = 10

# Output files (CSV keeps the data readable and diff-able on GitHub)
PRICES_CSV = DATA_DIR / "prices.csv"
COT_CSV = DATA_DIR / "cot.csv"
