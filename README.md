# AI Native Innovator Interview — 5-Task Monorepo

A complete, modular workspace containing all **5 interview tasks**, built to run locally with **zero cloud API keys** and **no external database clusters**. All persistence uses local **SQLite** or atomic **JSON + disk storage**, and LLM/embedding features use **local Ollama** (`llama3.2:3b` for chat/tool calling, `bge-m3:latest` for RAG embeddings) with automatic deterministic fallbacks whenever Ollama is stopped.

## Repository Overview

| # | Task | Directory | Stack | Default Port | Status |
|---|------|-----------|-------|--------------|--------|
| 1 | Customer Support Agent with Ticketing | [`task1-support-agent/`](task1-support-agent/) | FastAPI · SQLite · Ollama Tool Calling · Web Speech API | `8001` *(or `8011`)* | Complete & E2E Tested (8/8 flows) |
| 2 | Stock News Lookup Automation | [`task2-stock-news/`](task2-stock-news/) | FastAPI · 3-Source RSS · Dedup · Sentiment · Watchlist Digest | `8002` | Complete & Live-Verified |
| 3 | Motion Design for Avatar Voiceover Video | [`task3-motion-video/`](task3-motion-video/) | Remotion (React) · `faster-whisper` · FFmpeg | — | `16:9` MP4 Complete & Verified · `9:16` Pipeline Ready |
| 4 | Hiring Landing Page with Interest Form | [`task4-hiring-page/`](task4-hiring-page/) | FastAPI · Responsive Editorial UI · Resume Upload · `/admin` | `3004` | Complete & Smoke Tested |
| 5 | Grounded Chatbot on Indian Financial News | [`task5-news-rag/`](task5-news-rag/) | Polite RSS Scraper (500 Articles) · Hybrid BM25/`bge-m3` RAG | `8005` | Complete (500 articles · 4/4 eval) |

## Repository Structure

```text
.
├── .env.example                 # Root configuration template (Ollama, ports, paths, tokens)
├── README.md                    # This global guide
├── scripts/
│   └── check_env.py             # Checks runtimes (Python, Node, FFmpeg, Ollama) & task layout
├── shared/
│   ├── config.py                # Minimal dependency-free .env loader & LLMConfig dataclass
│   └── ollama_client.py         # Stdlib-only Ollama HTTP client (chat, tools, embeddings)
├── task1-support-agent/         # AI support chat, ticketing DB, guardrails, voice & dashboard
├── task2-stock-news/            # NSE/BSE resolver, 3-source news aggregator & watchlist digest
├── task3-motion-video/          # Remotion motion graphics pipeline & exported 1080p MP4
├── task4-hiring-page/           # AI Native Innovator landing page, form & admin console
└── task5-news-rag/              # 500-article news scraper, chunker, hybrid RAG & eval harness
```

## Prerequisites

- **Python** 3.12+ (`fastapi`, `uvicorn`, `pydantic`, `httpx`, `beautifulsoup4`, `python-dateutil`, `python-multipart`, `numpy`, `faster-whisper`)
- **Node.js** 22+ & `npm` (for Task 3 Remotion)
- **FFmpeg** & **FFprobe** (for Task 3 audio extraction & output verification)
- **Ollama** (optional for live local LLM/embedding inference):
  - Chat & tool calling: `llama3.2:3b`
  - Embeddings (Task 5): `bge-m3:latest`

Check your local environment at any time:
```powershell
python scripts/check_env.py
```

## Quick Start

1. **(Optional) Start Ollama** for live local AI responses:
   ```powershell
   ollama serve
   ```
   *(All tasks still work cleanly in deterministic fallback mode if Ollama is stopped.)*

2. **Copy `.env.example` to `.env`** if you want to customize models, brand names, ports, or admin tokens.

3. **Run any task independently:**
   ```powershell
   # Task 1 — Customer Support Agent & Ticketing Dashboard
   cd task1-support-agent
   uvicorn app.main:app --reload --port 8001

   # Task 2 — Stock News Lookup & Watchlist Digest
   cd task2-stock-news
   uvicorn app.main:app --reload --port 8002

   # Task 3 — Motion Design Video (Remotion studio & 1080p render)
   cd task3-motion-video
   npm install
   npm run studio

   # Task 4 — Hiring Landing Page & Admin Console (default token: dev-admin-123)
   cd task4-hiring-page
   uvicorn server.main:app --reload --port 3004

   # Task 5 — 500-Article Grounded Financial News RAG Chatbot
   cd task5-news-rag
   uvicorn app.main:app --reload --port 8005
   ```

## Design Highlights

- **Zero external database setup:** SQLite powers Tasks 1 and 5; atomic JSON writes + local disk uploads power Task 4; live RSS feeds power Task 2.
- **Provider-agnostic & offline-resilient:** Shared [`shared/ollama_client.py`](shared/ollama_client.py) enables local-first AI with zero API keys, and every task falls back gracefully when Ollama is offline.
- **No secrets or bulky binaries in Git:** `.env`, SQLite databases (`*.db`), uploaded resumes, raw corpora, `node_modules/`, and rendered `.mp4` files are excluded via `.gitignore`.
- **Verification across all tasks:** Automated smoke tests, live multi-source fetch verification, `ffprobe` duration/codec verification, and a groundedness/abstention eval script are included inside each task folder.

For detailed architecture, endpoints, data flow, and verification results, open the `README.md` inside each task directory.
