# Task 5: Grounded Chatbot on Indian Financial News (500 Articles)

End-to-end Retrieval-Augmented Generation (RAG) system combining a polite **`robots.txt`-checked Indian financial news scraper** (500 clean, deduplicated articles collected into SQLite) with a **hybrid search engine** (**Okapi BM25 + optional local Ollama `bge-m3:latest` embeddings fused via Reciprocal Rank Fusion**), strict inline clickable citations, metadata filters, follow-up rewriting, and an explicit `"I don't know"` abstention gate.

## What Was Built

### 1. Polite 500-Article Scraper ([`scraper/`](scraper/))
- [`robots_check.py`](scraper/robots_check.py) — caches and enforces per-domain `robots.txt` rules via `urllib.robotparser` before every request.
- [`crawl.py`](scraper/crawl.py) — dynamically discovers official public **Economic Times** financial RSS feeds (`rss.cms` — 183 feeds found) plus curated **Livemint** and **Moneycontrol** RSS feeds, strips HTML/ads/boilerplate, respects per-domain rate limits, and deduplicates by **canonical URL** and **SHA-256 content hash**.
- [`schema.py`](scraper/schema.py) — SQLite schema (`articles`, `chunks`) storing `article_id`, `url`, `canonical_url`, `source`, `title`, `author`, `published_at`, `body_text`, `content_hash`, `word_count`, and `scraped_at`.
- **Actual collected corpus (`data/news_corpus.db`, gitignored):**
  - **500 unique articles** (`492` Economic Times, `8` Livemint)
  - Date range: **`2026-11-06` → `2026-12-21`**
  - Crawl stats: **`0` errors**, **`0` robots blocks**, **`145` duplicates removed**, **`160` short stubs skipped**

### 2. Chunking & Indexing ([`indexing/chunk_and_index.py`](indexing/chunk_and_index.py))
- Splits articles into overlapping **200-word chunks** (`40`-word overlap), prepending article title for better retrieval context → **500 chunks indexed**.
- Supports optional dense vector embeddings via local **Ollama (`bge-m3:latest`)** stored in SQLite (`chunks.embedding_json`) and searched with NumPy cosine similarity—no external vector DB server required.

### 3. Grounded Hybrid RAG Engine ([`rag/engine.py`](rag/engine.py), [`rag/prompts.py`](rag/prompts.py))
- **Hybrid retrieval:** Combines pure-Python **Okapi BM25** keyword ranking with **Ollama `bge-m3` cosine similarity** (when embedded + online) via **Reciprocal Rank Fusion (RRF)**, keeping at most one top chunk per article for diverse citations.
- **Metadata filters:** Filter by `source`, `company` keyword, and `date_from`.
- **Multi-turn memory:** Lightweight follow-up query rewriting for pronoun/continuation queries (*"what about it?"*, *"more about that"*).
- **Groundedness & abstention gate:** Refuses out-of-archive or low-confidence questions (`bm25 < 2.2` / `overlap < 0.25` without strong vector match) with:
  > *"I don't know based on the current news archive."*
- **Strict citations:** Answers inline with `[S1]`, `[S2]` markers mapped to clickable source URLs. Uses local **Ollama (`llama3.2:3b`)** when running, or sentence-level cited extractive synthesis when offline.

### 4. Chat UI & Archive Browser ([`frontend/`](frontend/))
- Clean emerald/obsidian workspace showing live corpus stats, source breakdown, Ollama status pill, inline clickable citation badges, right-hand **Retrieved Sources** excerpt & score inspector (`BM25` + `vec`), quick-test prompt chips, and a **Browse Archive** full-text search tab.

## Project Structure

```text
task5-news-rag/
├── app/
│   └── main.py              # FastAPI server (/api/ask, /api/articles, /api/health, /api/reload)
├── data/
│   ├── news_corpus.db       # Local SQLite corpus (500 articles + chunks, gitignored)
│   ├── raw/.gitkeep
│   └── chroma/.gitkeep
├── eval/
│   └── run_eval.py          # Groundedness, citation & abstention evaluation harness
├── frontend/
│   ├── index.html           # Grounded chat + Browse Archive UI
│   ├── styles.css
│   └── app.js
├── indexing/
│   └── chunk_and_index.py   # Overlapping chunker & optional Ollama bge-m3 embedder
├── rag/
│   ├── __init__.py
│   ├── engine.py            # Hybrid BM25 + vector RRF retriever & answer synthesizer
│   └── prompts.py           # Strict grounding, citation & abstention prompts
├── scraper/
│   ├── __init__.py
│   ├── crawl.py             # Polite RSS crawler (robots.txt + rate limit + dedup)
│   ├── robots_check.py      # Cached robots.txt checker
│   └── schema.py            # SQLite schema & connection helper
├── requirements.txt
└── README.md
```

## API Endpoints

| Method | Path | Purpose |
|--------|------|---------|
| `GET` | `/` | Serves the chat & archive UI |
| `GET` | `/api/health` | Corpus stats, source counts, date range & Ollama status |
| `POST` | `/api/ask` | Grounded RAG query with optional `history`, `source`, `company`, `date_from`, `top_k` |
| `GET` | `/api/articles?q=&source=&limit=30` | Search/browse stored articles |
| `POST` | `/api/reload` | Reloads in-memory BM25 + vector index from SQLite |

## Setup & Run

```powershell
cd task5-news-rag
pip install -r requirements.txt

# 1. Scrape 500 clean, deduplicated articles
python -m scraper.crawl --target 500 --delay 0.35

# 2. Build chunks (add --embed when Ollama is running to compute bge-m3 vectors)
python -m indexing.chunk_and_index
# python -m indexing.chunk_and_index --embed

# 3. Run the evaluation harness
python eval/run_eval.py

# 4. Launch the chatbot UI
uvicorn app.main:app --reload --port 8005
```
Open `http://127.0.0.1:8005`.

## Verification & Evaluation

- **`python eval/run_eval.py` — `4/4` PASSED:**
  - *"What is the latest on Nifty or Sensex market movement?"* → grounded, `5` citations (`abstained=False`)
  - *"What did RBI announce regarding interest rates or policy?"* → grounded, `5` citations (`abstained=False`)
  - *"Who won the 2099 FIFA World Cup on Mars?"* → `abstained=True`, `"I don't know based on the current news archive."`
  - *"What is the secret recipe for chocolate lava cake?"* → `abstained=True`, `"I don't know based on the current news archive."`
- **FastAPI `TestClient` smoke test:** Passed UI serving, `/api/health` (`500` articles), `/api/ask` grounded + out-of-domain abstention, and `/api/articles` (`total=500`).
