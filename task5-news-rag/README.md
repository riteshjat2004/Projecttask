# Task 5: Grounded Chatbot on Indian Financial News (500 Articles)

Two-stage RAG system:
1. **Polite scraper** collecting 500 clean, deduplicated Indian financial news articles (respecting `robots.txt` + rate limiting, stripping boilerplate/ads).
2. **Grounded hybrid RAG chatbot** (BM25 keyword + dense vector search) that answers **strictly from retrieved chunks**, cites clickable source articles, supports date/company filters and follow-ups, and says **"I don't know"** when the corpus lacks coverage.

## Planned Architecture
- `scraper/robots_check.py` — Checks `robots.txt` and enforces polite rate limits before crawling.
- `scraper/crawl.py` — Sitemap/RSS-first polite crawler targeting 500 full-text articles → `data/news_corpus.db`.
- `indexing/chunk_and_index.py` — Clean overlapping chunker + embeddings + BM25 index builder.
- `rag/prompts.py` — Strict grounding + citation + explicit abstention (`"I don't know"`) system prompt.
- `rag/engine.py` — Hybrid retrieval (Reciprocal Rank Fusion over BM25 + vector), filters, multi-turn query rewrite, grounded answer generation.
- `app/main.py` — FastAPI server + citation-rich chat UI.
- `eval/run_eval.py` — Small benchmark measuring answer groundedness, citation accuracy, and abstention behavior.

## Setup
```bash
pip install -r requirements.txt
```
