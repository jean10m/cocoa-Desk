"""Cocoa Desk dashboard.

Run locally:  streamlit run app.py
"""
from __future__ import annotations

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from cocoa_desk import config, cot, prices, storage
from cocoa_desk.sample_data import make_sample

# Validated categorical slots (light mode), assigned in fixed order
SERIES = ["#257de0", "#f47230", "#00b894"]
GRID = "rgba(128,128,128,0.18)"

st.set_page_config(page_title="Cocoa Desk", layout="wide")


@st.cache_data(ttl=3600)
def load_data() -> tuple[pd.DataFrame, pd.DataFrame, bool]:
    px = storage.load_csv(config.PRICES_CSV)
    ct = storage.load_csv(config.COT_CSV)
    if px.empty or ct.empty:
        sample_px, sample_ct = make_sample()
        return (px if not px.empty else sample_px), (ct if not ct.empty else sample_ct), True
    return px, ct, False


def fmt_pct(x) -> str:
    return "n/a" if x is None or pd.isna(x) else f"{x:+.2f}%"


def base_layout(fig: go.Figure, y_title: str, height: int = 380) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(l=10, r=10, t=10, b=10),
        hovermode="x unified",
        legend=dict(orientation="h", y=1.08, x=0),
        yaxis=dict(title=y_title, gridcolor=GRID, zeroline=False),
        xaxis=dict(showgrid=False),
    )
    return fig


price_df, cot_df, is_sample = load_data()

st.title("Cocoa Desk")
st.caption("ICE New York cocoa futures (front month, USD per tonne) and CFTC fund positioning")

if is_sample:
    st.warning(
        "Showing SIMULATED sample data. Run `python -m cocoa_desk.update` "
        "(or let the GitHub Action run) to load real prices and positioning."
    )

# ---------- Headline numbers ----------
close = prices.price_series(price_df, "cocoa_ny")
stats = prices.summary_stats(close)
gbpusd = prices.price_series(price_df, "gbpusd")

if stats:
    c1, c2, c3, c4, c5, c6 = st.columns(6)
    c1.metric("Last (USD/t)", f"{stats['last']:,.0f}", fmt_pct(stats["daily_pct"]))
    c2.metric("1 month", fmt_pct(stats["monthly_pct"]))
    c3.metric("1 year", fmt_pct(stats["yearly_pct"]))
    c4.metric("52-week range", f"{stats['low_52w']:,.0f} – {stats['high_52w']:,.0f}")
    c5.metric("Trend (50/200-day)", prices.trend_signal(close))
    if not gbpusd.empty:
        c6.metric("In GBP/t", f"£{stats['last'] / gbpusd.iloc[-1]:,.0f}", help="NY price converted at the latest GBP/USD rate. Not the London contract.")
    st.caption(f"As of {stats['date']:%d %b %Y}")

# ---------- Price chart ----------
st.subheader("Price")
ranges = {"3M": 90, "6M": 182, "1Y": 365, "3Y": 1095, "All": None}
choice = st.radio("Range", list(ranges), index=2, horizontal=True, label_visibility="collapsed")

ma = prices.add_moving_averages(close)
if ranges[choice]:
    ma = ma[ma.index >= ma.index.max() - pd.Timedelta(days=ranges[choice])]

fig = go.Figure()
for col, name, color in [("close", "Price", SERIES[0]), ("ma50", "50-day avg", SERIES[1]), ("ma200", "200-day avg", SERIES[2])]:
    fig.add_trace(
        go.Scatter(
            x=ma.index, y=ma[col], name=name, mode="lines",
            line=dict(color=color, width=2),
            hovertemplate="%{y:,.0f}<extra>" + name + "</extra>",
        )
    )
st.plotly_chart(base_layout(fig, "USD per tonne"), use_container_width=True)

with st.expander("Price table"):
    st.dataframe(ma.sort_index(ascending=False).round(0), use_container_width=True)

# ---------- Fund positioning ----------
st.subheader("Fund positioning (managed money)")
st.caption(
    "Net position = long minus short contracts held by hedge funds and other speculators. "
    "Below zero means funds are betting on lower prices. A large net short is stored-up buying."
)

cot_view = cot_df.copy()
cot_view["zscore"] = cot.positioning_zscore(cot_view["mm_net"])
cot_view = cot_view[cot_view["date"] >= cot_view["date"].max() - pd.Timedelta(days=ranges[choice] or 10_000)]

if not cot_view.empty:
    latest = cot_view.iloc[-1]
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Net position (lots)", f"{latest['mm_net']:,.0f}",
              f"{latest['mm_net'] - cot_view['mm_net'].iloc[-2]:+,.0f} vs last week" if len(cot_view) > 1 else None)
    k2.metric("Share of open interest", f"{latest['mm_net_pct_oi']:.1f}%")
    k3.metric("Extremeness (3-yr z-score)", "n/a" if pd.isna(latest["zscore"]) else f"{latest['zscore']:+.1f}",
              help="Below -1.5: unusually short, so short-covering risk is high. Above +1.5: unusually long.")
    k4.metric("Report date", f"{latest['date']:%d %b %Y}")

    fig2 = go.Figure(
        go.Bar(
            x=cot_view["date"], y=cot_view["mm_net"], name="Net position",
            marker=dict(color=SERIES[0], line=dict(width=0)),
            hovertemplate="%{x|%d %b %Y}<br>Net: %{y:,.0f} lots<extra></extra>",
        )
    )
    fig2.add_hline(y=0, line_width=1, line_color="rgba(128,128,128,0.6)")
    st.plotly_chart(base_layout(fig2, "Contracts (net long +, net short −)", height=300), use_container_width=True)

    flags = cot.short_covering_flags(cot_df, close)
    if not flags.empty:
        st.markdown("**What moved price each week?**  "
                    "Short covering = price up while open interest falls and funds buy back.")
        show = flags.tail(12).sort_values("date", ascending=False)[
            ["date", "close", "price_chg", "open_interest", "oi_chg", "mm_net", "mm_net_chg", "read"]
        ]
        show["date"] = show["date"].dt.strftime("%d %b %Y")
        show.columns = ["Week", "Price", "Price chg", "Open interest", "OI chg", "Fund net", "Fund net chg", "Read"]
        st.dataframe(show.round({c: 0 for c in show.columns if c not in ("Week", "Read")}), use_container_width=True, hide_index=True)

with st.sidebar:
    st.header("About")
    st.write(
        "Personal learning project. Data: Yahoo Finance (prices), CFTC (positioning). "
        "Analysis only, not investment advice."
    )
    st.write("Coming next: West African weather, news digest, paper-trading desk.")
