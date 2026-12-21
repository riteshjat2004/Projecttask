"""Canonical NSE/BSE stock & ticker resolver (seed map + Yahoo Finance autocomplete fallback)."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import httpx

from .models import ResolvedStock

SEED_PATH = Path(__file__).resolve().parent.parent / "data" / "nse_bse_seed.json"
TICKER_SUFFIX_RE = re.compile(r"\.(NS|BO|NSE|BSE)$", re.IGNORECASE)
NON_ALNUM_RE = re.compile(r"[^a-z0-9]+")


def _norm(text: str) -> str:
    return NON_ALNUM_RE.sub(" ", text.strip().lower()).strip()


def _load_seed() -> list[dict[str, Any]]:
    if not SEED_PATH.exists():
        return []
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


SEED_STOCKS = _load_seed()


class StockNotFoundError(LookupError):
    """Raised when a user query cannot be mapped to a known stock/company."""


def _match_seed(raw_query: str) -> ResolvedStock | None:
    stripped = raw_query.strip()
    base = TICKER_SUFFIX_RE.sub("", stripped)
    q_norm = _norm(stripped)
    b_norm = _norm(base)

    for row in SEED_STOCKS:
        candidates = {
            _norm(row["symbol"]),
            _norm(row["nse"]),
            _norm(row["bse"]),
            _norm(row["name"]),
            *(_norm(a) for a in row.get("aliases", [])),
        }
        if q_norm in candidates or b_norm in candidates:
            return ResolvedStock(
                query=stripped,
                symbol=row["symbol"],
                name=row["name"],
                nse_ticker=row.get("nse"),
                bse_ticker=row.get("bse"),
                resolved_via="seed_map",
            )

    # Soft prefix/substring match for queries like "Tata Consult" or "Reliance Ind"
    if len(b_norm) >= 4:
        for row in SEED_STOCKS:
            name_norm = _norm(row["name"])
            if b_norm in name_norm or any(b_norm in _norm(a) for a in row.get("aliases", [])):
                return ResolvedStock(
                    query=stripped,
                    symbol=row["symbol"],
                    name=row["name"],
                    nse_ticker=row.get("nse"),
                    bse_ticker=row.get("bse"),
                    resolved_via="seed_fuzzy",
                )
    return None


async def _match_yahoo_search(raw_query: str, timeout: float = 5.0) -> ResolvedStock | None:
    url = "https://query1.finance.yahoo.com/v1/finance/search"
    params = {"q": raw_query.strip(), "quotesCount": 8, "newsCount": 0, "enableFuzzyQuery": "true"}
    headers = {"User-Agent": "Mozilla/5.0"}
    try:
        async with httpx.AsyncClient(timeout=timeout, headers=headers) as client:
            resp = await client.get(url, params=params)
            if resp.status_code != 200:
                return None
            quotes = resp.json().get("quotes") or []
    except (httpx.HTTPError, ValueError):
        return None

    equities = [q for q in quotes if q.get("quoteType") in {"EQUITY", "ETF"} and q.get("symbol")]
    if not equities:
        return None

    # Prefer NSE (.NS), then BSE (.BO), then first equity match
    preferred = (
        next((q for q in equities if str(q["symbol"]).endswith(".NS")), None)
        or next((q for q in equities if str(q["symbol"]).endswith(".BO")), None)
        or equities[0]
    )
    full_sym = str(preferred["symbol"])
    base_sym = TICKER_SUFFIX_RE.sub("", full_sym)
    name = preferred.get("longname") or preferred.get("shortname") or base_sym
    nse_ticker = full_sym if full_sym.endswith(".NS") else f"{base_sym}.NS" if preferred.get("exchange") in {"NSI", "NSE"} else None
    bse_ticker = full_sym if full_sym.endswith(".BO") else f"{base_sym}.BO" if preferred.get("exchange") in {"BSE", "BOM"} else None
    if not nse_ticker and not bse_ticker and full_sym.endswith(".NS"):
        nse_ticker = full_sym

    return ResolvedStock(
        query=raw_query.strip(),
        symbol=base_sym,
        name=name,
        nse_ticker=nse_ticker or (full_sym if not full_sym.endswith(".BO") else None),
        bse_ticker=bse_ticker,
        resolved_via="yahoo_search",
    )


async def resolve_stock(query: str) -> ResolvedStock:
    cleaned = query.strip()
    if not cleaned:
        raise StockNotFoundError("Please enter a stock name or ticker symbol (e.g., TCS, Infosys, RELIANCE.NS).")

    seed_hit = _match_seed(cleaned)
    if seed_hit:
        return seed_hit

    yahoo_hit = await _match_yahoo_search(cleaned)
    if yahoo_hit:
        return yahoo_hit

    # Reject clearly bogus strings instead of searching garbage
    raise StockNotFoundError(
        f"Could not find a matching stock for '{cleaned}'. Try a known name or NSE/BSE ticker like TCS, INFY, HDFCBANK.NS, or Tata Motors."
    )
