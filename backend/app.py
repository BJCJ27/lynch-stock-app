"""FastAPI server for the Lynch stock app.

Run from the backend folder:  uvicorn app:app --reload
API at http://localhost:8000/api. After `npm run build` in frontend/,
the React app is served at http://localhost:8000 too.
"""
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

import favorites
import metrics

app = FastAPI(title="Lynch Stock App")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "DELETE"],
    allow_headers=["*"],
)

METRIC_FIELDS = ("growth_rate", "pe_ratio", "peg_ratio", "meets_lynch_target")


@lru_cache
def get_store():
    """One favorites store for the life of the server (swapped out in tests)."""
    return favorites.create_store()


def not_found(symbol):
    return HTTPException(status_code=404, detail=f"Ticker '{symbol.upper()}' not found")


@app.get("/api/health")
def health():
    return {"status": "ok"}


@app.get("/api/stock/{symbol}")
def stock(symbol: str, store=Depends(get_store)):
    try:
        data = metrics.get_stock_metrics(symbol)
    except metrics.TickerNotFound:
        raise not_found(symbol)
    data["is_favorite"] = store.get(data["ticker"]) is not None
    return data


@app.post("/api/favorites/{symbol}", status_code=201)
def add_favorite(symbol: str, store=Depends(get_store)):
    """Look the ticker up (to validate it and get its sector), then save it."""
    try:
        data = metrics.get_stock_metrics(symbol)
    except metrics.TickerNotFound:
        raise not_found(symbol)
    return store.add(favorites.make_item(data))


@app.delete("/api/favorites/{symbol}")
def remove_favorite(symbol: str, store=Depends(get_store)):
    if not store.remove(symbol.strip().upper()):
        raise HTTPException(status_code=404, detail=f"'{symbol.upper()}' isn't in your favorites")
    return {"removed": symbol.upper()}


@app.get("/api/favorites")
def list_favorites(sector: str | None = None, store=Depends(get_store)):
    """Favorites with live metrics. ?sector=Technology filters via the DynamoDB GSI."""
    results = []
    for item in store.list(sector=sector):
        row = dict(item)
        try:
            live = metrics.get_stock_metrics(item["ticker"])
            row.update({k: live[k] for k in METRIC_FIELDS})
        except Exception:
            row.update({k: None for k in METRIC_FIELDS})
        results.append(row)
    return results


@app.get("/api/sectors")
def list_sectors(store=Depends(get_store)):
    """Distinct sectors among favorites, for the filter dropdown."""
    return sorted({item["sector"] for item in store.list()})


# Serve the built React app (run `npm run build` in frontend/ first).
FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend" / "dist"
if FRONTEND_DIR.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIR, html=True), name="frontend")
