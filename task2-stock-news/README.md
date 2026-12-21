# Task 2: Stock News Lookup Automation

Single-input lookup tool that resolves any Indian stock name or NSE/BSE ticker (`TCS`, `Tata Consultancy`, `TCS.NS`, `532540`) to its canonical company, fetches fresh news concurrently from **3 independent sources** (Google News RSS, Yahoo Finance RSS, Bing News RSS), deduplicates stories, sorts newest-first, tags sentiment, and generates a **"What's going on?"** summary via local **Ollama (`llama3.2:3b`)** (with automatic extractive fallback).

## Features
- **Smart canonical resolution:** Seed map covering major NSE/BSE stocks + live Yahoo Finance autocomplete fallback.
- **Multi-source concurrent fetching:** Parallel RSS pulls with clean per-source timeout & warning handling.
- **Deduplication:** Canonical URL stripping (UTM/tracking params) + headline token Jaccard similarity.
- **Recency & UX:** Strict newest-first sorting, relative timestamps, sentiment pills (`positive` / `negative` / `neutral`), and **Watchlist Digest** bonus.

## Run Locally
```powershell
cd d:\Projecttask\task2-stock-news
uvicorn app.main:app --reload --port 8002
```
Open `http://localhost:8002`.
