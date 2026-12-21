"""FastAPI server for Task 5: Grounded Indian Financial News RAG Chatbot."""

from __future__ import annotations

import sys
from pathlib import Path
from typing import Any

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

TASK_DIR = Path(__file__).resolve().parent.parent
REPO_ROOT = TASK_DIR.parent
for p in (str(REPO_ROOT), str(TASK_DIR)):
    if p not in sys.path:
        sys.path.insert(0, p)

from rag.engine import HybridNewsRAG
from scraper.schema import DEFAULT_CORPUS_DB, open_corpus
from shared.config import load_root_env
from shared.ollama_client import OllamaClient

load_root_env()

FRONTEND_DIR = TASK_DIR / "frontend"
ollama = OllamaClient()
rag = HybridNewsRAG(db_path=DEFAULT_CORPUS_DB, ollama=ollama)

app = FastAPI(title="IndiaFinRAG — Grounded Financial News Chatbot", version="1.0.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=1000)
    history: list[dict[str, str]] = Field(default_factory=list)
    source: str | None = None
    company: str | None = None
    date_from: str | None = None
    top_k: int = Field(5, ge=1, le=8)


@app.get("/api/health")
def health() -> dict[str, Any]:
    return {
        "status": "ok",
        "ollama_online": ollama.is_available(timeout=1.2),
        "ollama_model": ollama.model,
        "ollama_embedding_model": ollama.embedding_model,
        "corpus": rag.get_corpus_stats(),
    }


@app.post("/api/ask")
def ask(req: AskRequest) -> dict[str, Any]:
    return rag.answer(
        req.question,
        history=req.history,
        top_k=req.top_k,
        source_filter=req.source,
        company_filter=req.company,
        date_from=req.date_from,
    )


@app.get("/api/articles")
def list_articles(
    q: str = Query(""),
    source: str = Query(""),
    limit: int = Query(30, ge=1, le=100),
) -> dict[str, Any]:
    if not DEFAULT_CORPUS_DB.exists():
        return {"articles": [], "total": 0}
    sql = "SELECT article_id, source, title, author, published_at, url, word_count FROM articles WHERE 1=1"
    params: list[Any] = []
    if q.strip():
        sql += " AND (LOWER(title) LIKE ? OR LOWER(body_text) LIKE ?)"
        like = f"%{q.strip().lower()}%"
        params.extend([like, like])
    if source.strip():
        sql += " AND LOWER(source) = LOWER(?)"
        params.append(source.strip())
    sql += " ORDER BY published_at DESC LIMIT ?"
    params.append(limit)
    with open_corpus(DEFAULT_CORPUS_DB) as conn:
        rows = [dict(r) for r in conn.execute(sql, params).fetchall()]
        total = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
    return {"total": total, "articles": rows}


@app.post("/api/reload")
def reload_index() -> dict[str, Any]:
    rag.reload()
    return {"status": "reloaded", "corpus": rag.get_corpus_stats()}


if FRONTEND_DIR.exists():
    app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


@app.get("/")
def index() -> FileResponse:
    idx = FRONTEND_DIR / "index.html"
    if not idx.exists():
        raise HTTPException(status_code=404, detail="Frontend missing")
    return FileResponse(idx)
