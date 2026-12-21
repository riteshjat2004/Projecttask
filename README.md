# AI Native Innovator Interview — 5-Task Monorepo

All 5 interview deliverables built as clean, independently runnable prototypes with zero cloud API keys or MongoDB clusters required. Everything runs locally using **SQLite** + **local Ollama (`llama3.2:3b` for chat/tool-calling, `bge-m3:latest` for RAG embeddings)**, with graceful deterministic fallbacks whenever Ollama is stopped.

| Task | Folder | Stack | Port | Status |
|------|--------|-------|------|--------|
| 1. Customer Support Agent with Ticketing | [`task1-support-agent/`](task1-support-agent/) | FastAPI + SQLite + Ollama Tool Calling + Voice UI + Dashboard | `8001` | Complete & Tested |
| 2. Stock News Lookup Automation | [`task2-stock-news/`](task2-stock-news/) | FastAPI + 3-Source RSS + Dedup + Sentiment + Watchlist Digest | `8002` | Complete & Live-Verified |
| 3. Motion Design for Avatar Voiceover Video | [`task3-motion-video/`](task3-motion-video/) | Remotion (React) + Whisper + FFmpeg (16:9 & 9:16 @ 1080p) | — | 16:9 Complete · 9:16 Rendering |
| 4. Hiring Landing Page with Interest Form | [`task4-hiring-page/`](task4-hiring-page/) | FastAPI + Responsive Editorial UI + Resume Upload + `/admin` | `3004` | Complete & Tested |
| 5. Grounded Chatbot on Indian Financial News | [`task5-news-rag/`](task5-news-rag/) | Polite Scraper (500 Articles) + Hybrid BM25/`bge-m3` RAG + Citations | `8005` | Complete (4/4 Eval) |

## Quick Launch Commands

```powershell
# Task 1 — Support Agent & Ticketing Dashboard
cd d:\Projecttask\task1-support-agent; uvicorn app.main:app --reload --port 8001

# Task 2 — Stock News Lookup & Watchlist Digest
cd d:\Projecttask\task2-stock-news; uvicorn app.main:app --reload --port 8002

# Task 3 — Motion Video (outputs in task3-motion-video/out/)
cd d:\Projecttask\task3-motion-video; npm run studio   # interactive preview

# Task 4 — Hiring Landing Page & Admin Console (default token: dev-admin-123)
cd d:\Projecttask\task4-hiring-page; uvicorn server.main:app --reload --port 3004

# Task 5 — 500-Article Grounded Financial News Chatbot
cd d:\Projecttask\task5-news-rag; uvicorn app.main:app --reload --port 8005
# Optional: enable dense vector search alongside BM25 when Ollama is running:
python -m indexing.chunk_and_index --embed
```

## Notes
- **Ollama:** Start the Ollama app or `ollama serve` for live `llama3.2:3b` / `bge-m3:latest` inference. All tasks remain fully demoable even if Ollama is stopped.
- **No external DB needed:** All persistence is local (`SQLite` for Tasks 1 & 5, atomic JSON + disk uploads for Task 4).
- **Environment check:** `python scripts/check_env.py`
