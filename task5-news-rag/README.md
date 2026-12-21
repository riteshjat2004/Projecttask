# Task 5: Grounded Chatbot on Indian Financial News (500 Articles)

End-to-end Retrieval-Augmented Generation (RAG) system combining a polite multi-source Indian financial news scraper (`robots.txt` checked + rate limited) with hybrid search (**Okapi BM25 + Ollama `bge-m3:latest` embeddings via Reciprocal Rank Fusion**), strict inline clickable citations, metadata filters, follow-up query rewriting, and explicit `"I don't know"` abstention.

## Commands
```powershell
cd d:\Projecttask\task5-news-rag

# 1. Scrape 500 articles (respects robots.txt & rate limit)
python -m scraper.crawl --target 500 --no-page-fetch

# 2. Build overlapping chunks (+ optional Ollama bge-m3 embeddings when Ollama is running)
python -m indexing.chunk_and_index
# With local Ollama embeddings:
python -m indexing.chunk_and_index --embed

# 3. Run groundedness / abstention evaluation
python eval/run_eval.py

# 4. Launch chat UI
uvicorn app.main:app --reload --port 8005
```
Open `http://localhost:8005`.
