"""FastAPI server for Task 2: Stock News Lookup Automation + Watchlist Digest."""

from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.config import load_root_env
from shared.ollama_client import OllamaClient

from .dedup import deduplicate_and_sort
from .models import StockNewsResponse
from .resolver import SEED_STOCKS, StockNotFoundError, resolve_stock
from .sentiment import synthesize_overview, tag_sentiment
from .sources import fetch_multi_source_news

load_root_env()

APP_DIR = Path(__file__).resolve().parent
FRONTEND_DIR = APP_DIR.parent / "frontend"
WATCHLIST_PATH = APP_DIR.parent / "data" / "watchlist.json"

DEFAULT_WATCHLIST = ["TCS", "INFY", "RELIANCE", "HDFCBANK"]

ollama = OllamaClient()
app = FastAPI(title="Stock News Lookup Automation", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


def _load_watchlist() -> list[str]:
    if not WATCHLIST_PATH.exists():
        return list(DEFAULT_WATCHLIST)
    try:
        data = json.loads(WATCHLIST_PATH.read_text(encoding="utf-8"))
        return [str(x).upper() for x in data if str(x).strip()]
    except (ValueError, OSError):
        return list(DEFAULT_WATCHLIST)


def _save_watchlist(symbols: list[str]) -> None:
    WATCHLIST_PATH.parent.mkdir(parents=True, exist_ok=True)
    clean = list(dict.fromkeys(s.strip().upper() for s in symbols if s.strip()))
    WATCHLIST_PATH.write_text(json.dumps(clean, indent=2), encoding="utf-8")


async def lookup_stock_news(query: str, days: int = 7, include_summary: bool = True) -> tuple[StockNewsResponse, str]:
    stock = await resolve_stock(query)
    raw_articles, sources_queried, warnings = await fetch_multi_source_news(stock, days=days)
    deduped, dup_count = deduplicate_and_sort(raw_articles, max_age_days=days)

    tagged = [
        art.model_copy(update={"sentiment": tag_sentiment(f"{art.title} {art.summary}")})
        for art in deduped[:40]
    ]

    summary_text: str | None = None
    summary_mode = "none"
    if include_summary:
        summary_text, summary_mode = synthesize_overview(stock, tagged, ollama=ollama)

    if not tagged and not warnings:
        warnings.append(f"No articles found for {stock.name} ({stock.symbol}) in the last {days} days.")

    return (
        StockNewsResponse(
            stock=stock,
            articles=tagged,
            total_raw=len(raw_articles),
            duplicates_removed=dup_count,
            sources_queried=sources_queried,
            overall_summary=summary_text,
            warnings=warnings,
        ),
        summary_mode,
    )


class WatchlistUpdate(BaseModel):
    symbol: str = Field(min_length=1, max_length=32)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "ollama_online": ollama.is_available(timeout=1.2),
        "ollama_model": ollama.model,
        "seed_symbols": [s["symbol"] for s in SEED_STOCKS],
    }


@app.get("/api/news")
async def get_news(
    q: str = Query(..., description="Stock name or NSE/BSE ticker (e.g., TCS, Tata Consultancy, TCS.NS)"),
    days: int = Query(7, ge=1, le=30),
) -> dict[str, Any]:
    try:
        result, summary_mode = await lookup_stock_news(q, days=days, include_summary=True)
    except StockNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    payload = result.model_dump(mode="json")
    payload["summary_mode"] = summary_mode
    return payload


@app.get("/api/watchlist")
def get_watchlist() -> dict[str, Any]:
    return {"symbols": _load_watchlist()}


@app.post("/api/watchlist")
def add_watchlist(body: WatchlistUpdate) -> dict[str, Any]:
    items = _load_watchlist()
    sym = body.symbol.strip().upper()
    if sym not in items:
        items.append(sym)
        _save_watchlist(items)
    return {"symbols": items}


@app.delete("/api/watchlist/{symbol}")
def remove_watchlist(symbol: str) -> dict[str, Any]:
    target = symbol.strip().upper()
    items = [s for s in _load_watchlist() if s != target]
    _save_watchlist(items)
    return {"symbols": items}


@app.get("/api/digest")
async def watchlist_digest(days: int = Query(3, ge=1, le=14)) -> dict[str, Any]:
    symbols = _load_watchlist()[:8]

    async def _one(sym: str) -> dict[str, Any]:
        try:
            res, mode = await lookup_stock_news(sym, days=days, include_summary=True)
            return {
                "symbol": res.stock.symbol,
                "name": res.stock.name,
                "article_count": len(res.articles),
                "summary": res.overall_summary,
                "summary_mode": mode,
                "top_articles": [a.model_dump(mode="json") for a in res.articles[:3]],
            }
        except StockNotFoundError as exc:
            return {"symbol": sym, "error": str(exc), "article_count": 0, "top_articles": []}

    entries = await asyncio.gather(*(_one(s) for s in symbols))
    return {"days": days, "items": entries}


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    index_file = FRONTEND_DIR / "index.html"
    if not index_file.exists():
        raise HTTPException(status_code=404, detail="Frontend missing")
    return FileResponse(index_file)
