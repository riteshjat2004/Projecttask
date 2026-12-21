# Task 2: Stock News Lookup Automation

Single-input lookup tool that resolves any Indian stock name or ticker (e.g., `TCS`, `Tata Consultancy`, `TCS.NS`, `532540.BO`) to its canonical company, fetches fresh news from **2+ sources**, deduplicates syndicated stories, sorts newest-first, and handles unknown/empty queries gracefully.

## Planned Architecture
- `data/nse_bse_seed.json` — Curated high-frequency NSE/BSE symbol → company alias map (fallback autocomplete via Yahoo Finance search API).
- `app/resolver.py` — Canonical stock/ticker resolver.
- `app/sources.py` — Async multi-source news fetchers (Google News RSS, Yahoo Finance RSS, Indian market RSS feeds).
- `app/dedup.py` — URL canonicalization + headline similarity deduplication + recency sorting.
- `app/sentiment.py` — Lightweight sentiment tagger + optional LLM "What's going on" synthesis.
- `app/main.py` — FastAPI server + single-input UI + optional watchlist digest endpoint.

## Setup
```bash
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```
