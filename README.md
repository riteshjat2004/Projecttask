# AI Native Innovator Interview — 5-Task Monorepo

A clean, modular workspace containing all 5 interview deliverables. Each task is independently runnable with shared environment configuration in [`.env.example`](.env.example).

| Task | Folder | Stack | Port | Status |
|------|--------|-------|------|--------|
| 1. Customer Support Agent with Ticketing | [`task1-support-agent/`](task1-support-agent/) | FastAPI + SQLite + Tool Calling + Web UI | `8001` | Foundation Ready |
| 2. Stock News Lookup Automation | [`task2-stock-news/`](task2-stock-news/) | FastAPI + Multi-Source RSS/Scraper + Dedup + Web UI | `8002` | Foundation Ready |
| 3. Motion Design for Avatar Voiceover Video | [`task3-motion-video/`](task3-motion-video/) | Remotion (React) + FFmpeg + Timestamped Captions | — | Foundation Ready |
| 4. Hiring Landing Page with Interest Form | [`task4-hiring-page/`](task4-hiring-page/) | Full-stack Web App + Validation + Pluggable Storage | `3004` | Foundation Ready |
| 5. Grounded Chatbot on Indian Financial News | [`task5-news-rag/`](task5-news-rag/) | Polite Scraper + Hybrid RAG (BM25 + Embeddings) + Citations | `8005` | Foundation Ready |

## Quick Start

This repo defaults to **local Ollama** (`llama3.2:3b` for chat/tool calling, `bge-m3:latest` for RAG embeddings)—no cloud API keys required.

1. Start Ollama locally (`ollama serve` or launch the Ollama app).
2. Copy `.env.example` to `.env` if you want to customize models or ports.
3. Run the environment checker:
   ```bash
   python scripts/check_env.py
   ```
4. Navigate into any task folder (`task1-support-agent/` … `task5-news-rag/`) and follow its `README.md`.

## Shared Architecture Notes
- **Local-first Ollama client:** [`shared/ollama_client.py`](shared/ollama_client.py) provides zero-dependency chat, tool-calling, and embedding helpers for Tasks 1, 2, and 5 (with graceful fallback/mock support if Ollama is stopped).
- **Shared configuration & safety:** All secrets stay in `.env` (gitignored); scraped data, uploads, SQLite databases, and rendered MP4s stay out of Git history.
- **Verification-first:** Every task includes explicit schemas, error handling, and verification scripts/checks before moving to the next milestone.
