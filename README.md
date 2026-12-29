# Cocoa Desk

An automated cocoa market dashboard and, later, a paper-trading desk for practising
hedging and P&L attribution.

**Status: weeks 1–2 of 8.** Prices, FX and CFTC fund positioning, updated daily by
GitHub Actions and shown in a Streamlit dashboard.

> Personal learning project. Analysis only, not investment advice. Paper trading only.

## What it shows

- **Headline numbers:** last ICE New York cocoa price, 1-day / 1-month / 1-year change,
  52-week range, trend vs 50- and 200-day averages, price converted to GBP.
- **Price chart** with moving averages and selectable range.
- **Fund positioning:** managed-money net long/short (CFTC), share of open interest,
  a 3-year z-score showing how extreme positioning is.
- **"What moved price?" table:** each week labelled as short covering, new buying,
  long liquidation or new selling, from the change in price, open interest and fund net position.

## Run it locally

```bash
python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python -m cocoa_desk.update        # fetch data into data/*.csv
streamlit run app.py               # open the dashboard
python -m pytest -q                # run the tests
```

Before the first update, the dashboard shows clearly labelled **simulated** data.

## Put it on GitHub and keep it updated

1. Create a new GitHub repository (e.g. `cocoa-desk`) and push this folder.
2. In the repo: **Settings → Actions → General → Workflow permissions → Read and write**.
3. Go to **Actions → Update data → Run workflow** to load the history the first time.
   After that it runs every weekday evening and commits fresh CSVs.

## Deploy the dashboard (free)

1. Go to share.streamlit.io and sign in with GitHub.
2. **New app** → choose your repo → main file `app.py` → Deploy.
3. Add the link to your CV and LinkedIn.

## Data sources

| Data | Source | Notes |
|---|---|---|
| NY cocoa futures | Yahoo Finance `CC=F` | Continuous front month; jumps at contract rolls |
| GBP/USD | Yahoo Finance `GBPUSD=X` | For GBP conversion and FX P&L later |
| Fund positioning | CFTC Disaggregated COT, futures only, code `073732` | Weekly, positions as of Tuesday, published Friday |
| Ivorian arrivals | `data/manual/arrivals.csv` | Typed in weekly from news (dashboard view comes in week 3) |

London cocoa (ICE Europe) has no reliable free feed, so the app starts with New York.
If the CFTC changes its field names, update `FIELDS` in `cocoa_desk/cot.py`.

## Project structure

```
app.py                    Streamlit dashboard
cocoa_desk/config.py      Tickers, URLs, file paths
cocoa_desk/prices.py      Price fetch, headline stats, moving averages, trend
cocoa_desk/cot.py         CFTC fetch, net positions, z-score, short-covering flags
cocoa_desk/storage.py     CSV upsert/save, DuckDB queries
cocoa_desk/update.py      Daily update entry point
cocoa_desk/sample_data.py Simulated data for first run and tests
data/                     Stored data (CSV)
tests/                    Unit tests + dashboard smoke test
.github/workflows/        Daily data update
```

## Roadmap

- [x] Week 1: prices, FX, storage, dashboard
- [x] Week 2: CFTC positioning and short-covering read
- [ ] Week 3: West African weather (Open-Meteo), rainfall vs normal; arrivals chart
- [ ] Week 4: news digest (RSS, tagged by driver, morning email)
- [ ] Week 5: paper futures book (positions, mark-to-market, margin, trade journal)
- [ ] Week 6: physical book (futures + differential, hedges, PTBF fixings, P&L explain)
- [ ] Week 7: signal panel, automation
- [ ] Week 8: polish, write-up

## Weekly routine (Mondays, 30 minutes)

1. Update `data/manual/arrivals.csv` from the latest Ivory Coast arrivals news.
2. Check the dashboard: price trend, fund positioning, last week's "Read".
3. Write a one-paragraph market view.
4. (From week 5) make one paper trade or hedge decision, with a reason.
