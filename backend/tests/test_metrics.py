"""Unit tests for the Lynch metrics and API. yfinance is mocked, so no network is needed."""
import pandas as pd
import pytest
from fastapi.testclient import TestClient

import metrics
from app import app
from conftest import FakeTicker, make_income_stmt


# ---------- growth_rate ----------

def test_growth_rate_positive():
    assert metrics.growth_rate(100, 112) == pytest.approx(12.0)


def test_growth_rate_decline():
    assert metrics.growth_rate(100, 80) == pytest.approx(-20.0)


def test_growth_rate_from_loss_to_profit_is_positive():
    assert metrics.growth_rate(-50, 50) == pytest.approx(200.0)


def test_growth_rate_zero_beginning_is_none():
    assert metrics.growth_rate(0, 100) is None


# ---------- peg_ratio ----------

def test_peg_ratio_basic():
    assert metrics.peg_ratio(24, 12) == pytest.approx(2.0)


def test_peg_ratio_below_one_when_growth_beats_pe():
    assert metrics.peg_ratio(10, 20) == pytest.approx(0.5)


@pytest.mark.parametrize("pe, growth", [(20, 0), (20, -5), (None, 10), (-3, 10), (20, None)])
def test_peg_ratio_undefined_cases(pe, growth):
    assert metrics.peg_ratio(pe, growth) is None


# ---------- latest_two_net_incomes ----------

def test_latest_two_net_incomes_orders_by_date():
    stmt = make_income_stmt(latest=120, previous=100)
    stmt = stmt[stmt.columns[::-1]]  # shuffle column order
    assert metrics.latest_two_net_incomes(stmt) == (100.0, 120.0)


def test_latest_two_net_incomes_empty():
    assert metrics.latest_two_net_incomes(pd.DataFrame()) is None


# ---------- get_stock_metrics ----------

def test_get_stock_metrics_full(fake_yf):
    fake_yf["XYZ"] = FakeTicker(
        make_income_stmt(latest=112, previous=100),
        {"trailingPE": 24.0, "longName": "XYZ Corp", "sector": "Technology", "industry": "Software"},
    )
    result = metrics.get_stock_metrics("xyz")
    assert result["ticker"] == "XYZ"
    assert result["growth_rate"] == 12.0
    assert result["pe_ratio"] == 24.0
    assert result["peg_ratio"] == 2.0
    assert result["meets_lynch_target"] is False
    assert result["sector"] == "Technology"


def test_get_stock_metrics_passes_lynch_target(fake_yf):
    fake_yf["GRO"] = FakeTicker(make_income_stmt(latest=150, previous=100), {"trailingPE": 10.0})
    result = metrics.get_stock_metrics("GRO")
    assert result["peg_ratio"] == 0.2
    assert result["meets_lynch_target"] is True


def test_get_stock_metrics_unknown_ticker_raises(fake_yf):
    with pytest.raises(metrics.TickerNotFound):
        metrics.get_stock_metrics("ZZZZ")


@pytest.mark.parametrize("bad", ["", "123", "TOOLONGTICKER", "A B"])
def test_get_stock_metrics_malformed_ticker_raises(fake_yf, bad):
    with pytest.raises(metrics.TickerNotFound):
        metrics.get_stock_metrics(bad)


# ---------- API ----------

def test_api_returns_metrics(fake_yf):
    fake_yf["XYZ"] = FakeTicker(make_income_stmt(latest=112, previous=100), {"trailingPE": 24.0})
    response = TestClient(app).get("/api/stock/XYZ")
    assert response.status_code == 200
    assert response.json()["peg_ratio"] == 2.0


def test_api_unknown_ticker_returns_404(fake_yf):
    response = TestClient(app).get("/api/stock/ZZZZ")
    assert response.status_code == 404
    assert "not found" in response.json()["detail"]
