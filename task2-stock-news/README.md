# Task 2: Stock News Lookup Automation

Single-input lookup tool that resolves any Indian stock name or NSE/BSE ticker (for example `TCS`, `Tata Consultancy`, `TCS.NS`, or `532540`) to its canonical company, fetches fresh news concurrently from **3 independent RSS sources**, removes noise and duplicates, sorts newest-first, tags sentiment, and generates a concise **"What's Going On"** brief.

## What Was Built

- **Canonical Stock Resolver** ([`app/resolver.py`](app/resolver.py)):
  - Curated NSE/BSE seed map ([`data/nse_bse_seed.json`](data/nse_bse_seed.json)) covering high-frequency stocks (`TCS`, `INFY`, `RELIANCE`, `HDFCBANK`, `ICICIBANK`, `WIPRO`, `TATAMOTORS`, `SBIN`, `ADANIENT`, `BHARTIARTL`, `ITC`, `LT`) and their aliases/BSE codes.
  - Fuzzy substring fallback for partial names plus live **Yahoo Finance autocomplete API** fallback for any other listed stock.
  - Clean `404` responses with friendly error messages for blank or invalid tickers (never crashes).
- **Concurrent 3-Source News Fetcher** ([`app/sources.py`](app/sources.py)):
  - Queries **Google News RSS** (India edition), **Yahoo Finance RSS**, and **Bing News RSS** concurrently via `httpx` + `asyncio.gather`.
  - Uses Python stdlib `xml.etree.ElementTree` + `BeautifulSoup` for HTML stripping (no extra RSS library dependency needed).
  - Filters out bare `"Share Price"` / `"Stock Price"` stub pages and obvious foreign-exchange ticker collisions (e.g., `TCS:CA`, `TSX:`, `NYSE:`).
  - Captures per-source errors cleanly in `warnings[]` without failing the entire lookup.
- **Deduplication & Recency Sorting** ([`app/dedup.py`](app/dedup.py)):
  - Canonicalizes URLs (strips `utm_*`, `ref`, `fbclid`, `gclid`, trailing slashes).
  - Cleans trailing `" - Source Name"` suffixes from headlines.
  - Collapses near-duplicate syndicated stories using headline token **Jaccard similarity** (`threshold=0.58`).
  - Drops stale items outside the chosen day window (`3`, `7`, or `14` days) and sorts strictly **newest-first**.
- **Sentiment Tagging & AI Synthesis** ([`app/sentiment.py`](app/sentiment.py)):
  - Labels each article `positive`, `negative`, or `neutral`.
  - Generates a 2–3 sentence **"What's Going On"** overview using local **Ollama (`llama3.2:3b`)** when online, or a clean deterministic extractive summary when offline.
- **Watchlist Digest (Bonus):**
  - Save/remove symbols in `data/watchlist.json` and generate a multi-stock news digest on demand (`/api/digest`).

## Project Structure

```text
task2-stock-news/
├── app/
│   ├── __init__.py
│   ├── dedup.py         # URL canonicalization, Jaccard dedup & recency sort
│   ├── main.py          # FastAPI server, lookup & watchlist digest routes
│   ├── models.py        # Pydantic schemas (ResolvedStock, NewsArticle, StockNewsResponse)
│   ├── resolver.py      # Seed map + Yahoo Finance search stock resolver
│   ├── sentiment.py     # Sentiment tagger + Ollama / extractive summary brief
│   └── sources.py       # Concurrent Google News, Yahoo Finance & Bing News RSS fetcher
├── data/
│   └── nse_bse_seed.json
├── frontend/
│   ├── index.html       # Single-input lookup + Watchlist Digest tabs
│   ├── styles.css
│   └── app.js
├── tests/
│   └── test_smoke.py    # Unit & API smoke tests
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Serves the web UI |
| `GET` | `/api/health` | API status, Ollama status, seeded symbols |
| `GET` | `/api/news?q=TCS&days=7` | Resolves query, fetches/dedups/tags news, returns AI brief |
| `GET` | `/api/watchlist` | Returns saved watchlist symbols |
| `POST` | `/api/watchlist` | Adds a symbol (`{"symbol": "INFY"}`) |
| `DELETE` | `/api/watchlist/{symbol}` | Removes a symbol from the watchlist |
| `GET` | `/api/digest?days=5` | Concurrent news brief across up to 8 watchlist symbols |

## Setup & Run

```powershell
cd task2-stock-news
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8002
```
Open `http://127.0.0.1:8002`.

## Verification

- **Automated tests:** `python tests/test_smoke.py` — **all passed** (alias resolution across `TCS`, `Tata Consultancy`, `TCS.NS`, `532540`; URL + headline deduplication; recency sorting; sentiment tags; RSS XML parsing; friendly `404` on empty/unknown queries).
- **Live multi-source probe (`TCS`, 7 days):** All 3 sources succeeded with **0 warnings** (`94` raw → `8` duplicates removed → top `40` unique stories from outlets including Moneycontrol and The Financial Express).
