"""Shared test setup: import path, mocked yfinance, and an in-memory favorites store."""
import sys
from pathlib import Path

import pandas as pd
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import favorites  # noqa: E402
import metrics  # noqa: E402
from app import app, get_store  # noqa: E402


class FakeTicker:
    def __init__(self, income_stmt, info):
        self.income_stmt = income_stmt
        self.info = info


def make_income_stmt(latest, previous):
    cols = [pd.Timestamp("2025-09-30"), pd.Timestamp("2024-09-30")]
    return pd.DataFrame([[latest, previous]], index=["Net Income"], columns=cols)


def fake_stock(latest, previous, pe, sector=None, name=None, industry=None):
    return FakeTicker(
        make_income_stmt(latest=latest, previous=previous),
        {"trailingPE": pe, "sector": sector, "longName": name, "industry": industry},
    )


@pytest.fixture
def fake_yf(monkeypatch):
    """Route yf.Ticker(symbol) to a dict of fake tickers; unknown symbols get empty data."""
    registry = {}

    def factory(symbol):
        return registry.get(symbol, FakeTicker(pd.DataFrame(), {}))

    monkeypatch.setattr(metrics.yf, "Ticker", factory)
    return registry


@pytest.fixture(autouse=True)
def memory_store():
    """Every API test gets a fresh in-memory store instead of real DynamoDB."""
    store = favorites.MemoryFavoritesStore()
    app.dependency_overrides[get_store] = lambda: store
    yield store
    app.dependency_overrides.clear()
