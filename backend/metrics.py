"""Peter Lynch stock metrics: growth rate, P/E, and PEG.

Data comes from yfinance (unofficial Yahoo Finance API).
"""
import re

import yfinance as yf

NET_INCOME_ROWS = ("Net Income", "Net Income Common Stockholders")
TICKER_PATTERN = re.compile(r"^[A-Z][A-Z.\-]{0,9}$")


class TickerNotFound(Exception):
    """Raised when a ticker is invalid or has no usable financial data."""


def growth_rate(beginning, ending):
    """1-year growth rate in percent: (ending - beginning) / |beginning| * 100.

    abs() on the beginning value keeps the sign meaningful when the company
    had a loss the year before. Returns None if beginning is 0.
    """
    if beginning is None or ending is None or beginning == 0:
        return None
    return (ending - beginning) / abs(beginning) * 100


def peg_ratio(pe, growth):
    """PEG = P/E divided by growth rate.

    Lynch's rule: growth should beat P/E, i.e. PEG below 1.
    Undefined (None) when P/E is missing/negative or growth is zero/negative.
    """
    if pe is None or growth is None or pe <= 0 or growth <= 0:
        return None
    return pe / growth


def latest_two_net_incomes(income_stmt):
    """Return (previous_year, latest_year) net income from a yfinance income statement."""
    if income_stmt is None or income_stmt.empty:
        return None
    for row in NET_INCOME_ROWS:
        if row in income_stmt.index:
            values = income_stmt.loc[row].dropna().sort_index(ascending=False)
            if len(values) >= 2:
                return float(values.iloc[1]), float(values.iloc[0])
    return None


def get_stock_metrics(symbol):
    """Look up a ticker and return its Lynch metrics as a dict.

    Raises TickerNotFound if the symbol is malformed or has no income data.
    """
    symbol = (symbol or "").strip().upper()
    if not TICKER_PATTERN.match(symbol):
        raise TickerNotFound(symbol)

    ticker = yf.Ticker(symbol)
    try:
        income_stmt = ticker.income_stmt
    except Exception:
        income_stmt = None

    incomes = latest_two_net_incomes(income_stmt)
    if incomes is None:
        raise TickerNotFound(symbol)

    try:
        info = ticker.info or {}
    except Exception:
        info = {}

    previous, latest = incomes
    growth = growth_rate(previous, latest)
    pe = info.get("trailingPE")
    peg = peg_ratio(pe, growth)

    return {
        "ticker": symbol,
        "name": info.get("longName") or info.get("shortName") or symbol,
        "sector": info.get("sector"),
        "industry": info.get("industry"),
        "net_income_previous": previous,
        "net_income_latest": latest,
        "growth_rate": round(growth, 2) if growth is not None else None,
        "pe_ratio": round(pe, 2) if pe is not None else None,
        "peg_ratio": round(peg, 2) if peg is not None else None,
        "meets_lynch_target": peg is not None and peg < 1,
    }
