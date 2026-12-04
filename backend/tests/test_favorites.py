"""Tests for favorites: the DynamoDB store (mocked with moto) and the favorites API."""
import os

import boto3
import pytest
from fastapi.testclient import TestClient
from moto import mock_aws

import favorites
from app import app
from conftest import fake_stock


# ---------- DynamoDB store (moto fakes AWS locally) ----------

@pytest.fixture
def dynamo_store(monkeypatch):
    for key, value in {
        "AWS_ACCESS_KEY_ID": "testing",
        "AWS_SECRET_ACCESS_KEY": "testing",
        "AWS_DEFAULT_REGION": "us-east-1",
    }.items():
        monkeypatch.setenv(key, value)
    monkeypatch.delenv("DYNAMODB_ENDPOINT", raising=False)
    with mock_aws():
        resource = boto3.resource("dynamodb", region_name="us-east-1")
        store = favorites.DynamoFavoritesStore(table_name="TestFavorites", resource=resource)
        store.ensure_table()
        yield store


def item(ticker, sector):
    return favorites.make_item({"ticker": ticker, "name": ticker, "sector": sector})


def test_ensure_table_creates_sector_gsi(dynamo_store):
    indexes = dynamo_store.table.global_secondary_indexes
    assert [i["IndexName"] for i in indexes] == [favorites.SECTOR_INDEX]


def test_ensure_table_is_safe_to_call_twice(dynamo_store):
    dynamo_store.ensure_table()
    assert dynamo_store.table.table_status == "ACTIVE"


def test_dynamo_add_get_remove(dynamo_store):
    dynamo_store.add(item("AAPL", "Technology"))
    assert dynamo_store.get("AAPL")["sector"] == "Technology"
    assert dynamo_store.remove("AAPL") is True
    assert dynamo_store.get("AAPL") is None
    assert dynamo_store.remove("AAPL") is False


def test_dynamo_list_filters_by_sector_with_gsi(dynamo_store):
    dynamo_store.add(item("MSFT", "Technology"))
    dynamo_store.add(item("AAPL", "Technology"))
    dynamo_store.add(item("JNJ", "Healthcare"))
    assert [i["ticker"] for i in dynamo_store.list()] == ["AAPL", "JNJ", "MSFT"]
    assert [i["ticker"] for i in dynamo_store.list(sector="Technology")] == ["AAPL", "MSFT"]
    assert dynamo_store.list(sector="Energy") == []


def test_make_item_defaults_missing_sector():
    assert favorites.make_item({"ticker": "XYZ"})["sector"] == favorites.UNKNOWN_SECTOR


def test_create_store_memory_backend(monkeypatch):
    monkeypatch.setenv("FAVORITES_BACKEND", "memory")
    assert isinstance(favorites.create_store(), favorites.MemoryFavoritesStore)


# ---------- Favorites API ----------

@pytest.fixture
def client(fake_yf):
    fake_yf["AAPL"] = fake_stock(112, 100, 24.0, sector="Technology", name="Apple Inc.")
    fake_yf["MSFT"] = fake_stock(150, 100, 30.0, sector="Technology")
    fake_yf["JNJ"] = fake_stock(108, 100, 15.0, sector="Healthcare")
    return TestClient(app)


def test_add_favorite_stores_sector(client, memory_store):
    response = client.post("/api/favorites/aapl")
    assert response.status_code == 201
    assert memory_store.get("AAPL")["sector"] == "Technology"


def test_add_unknown_ticker_returns_404(client):
    assert client.post("/api/favorites/ZZZZ").status_code == 404


def test_stock_lookup_reports_favorite_status(client):
    assert client.get("/api/stock/AAPL").json()["is_favorite"] is False
    client.post("/api/favorites/AAPL")
    assert client.get("/api/stock/AAPL").json()["is_favorite"] is True


def test_list_favorites_includes_live_metrics(client):
    client.post("/api/favorites/AAPL")
    rows = client.get("/api/favorites").json()
    assert len(rows) == 1
    assert rows[0]["growth_rate"] == 12.0
    assert rows[0]["peg_ratio"] == 2.0


def test_list_favorites_filters_by_sector(client):
    for t in ("AAPL", "MSFT", "JNJ"):
        client.post(f"/api/favorites/{t}")
    tech = client.get("/api/favorites", params={"sector": "Technology"}).json()
    assert [r["ticker"] for r in tech] == ["AAPL", "MSFT"]
    assert client.get("/api/sectors").json() == ["Healthcare", "Technology"]


def test_remove_favorite(client):
    client.post("/api/favorites/AAPL")
    assert client.delete("/api/favorites/AAPL").status_code == 200
    assert client.get("/api/favorites").json() == []
    assert client.delete("/api/favorites/AAPL").status_code == 404
