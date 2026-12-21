"""Chunk scraped articles and optionally compute dense embeddings via local Ollama (bge-m3:latest)."""

from __future__ import annotations

import argparse
import hashlib
import json
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
TASK_DIR = Path(__file__).resolve().parent.parent
if str(TASK_DIR) not in sys.path:
    sys.path.insert(0, str(TASK_DIR))

from scraper.schema import DEFAULT_CORPUS_DB, open_corpus
from shared.ollama_client import OllamaClient, OllamaError


def chunk_text(text: str, *, chunk_words: int = 200, overlap_words: int = 40) -> list[str]:
    words = text.split()
    if not words:
        return []
    if len(words) <= chunk_words:
        return [" ".join(words)]
    chunks: list[str] = []
    step = max(1, chunk_words - overlap_words)
    for start in range(0, len(words), step):
        slice_words = words[start : start + chunk_words]
        if len(slice_words) < 25 and chunks:
            break
        chunks.append(" ".join(slice_words))
        if start + chunk_words >= len(words):
            break
    return chunks


def build_chunks(db_path: Path = DEFAULT_CORPUS_DB, *, chunk_words: int = 200, overlap_words: int = 40) -> int:
    with open_corpus(db_path) as conn:
        articles = conn.execute("SELECT article_id, title, body_text FROM articles").fetchall()
        conn.execute("DELETE FROM chunks")
        total = 0
        for art in articles:
            pieces = chunk_text(art["body_text"], chunk_words=chunk_words, overlap_words=overlap_words)
            for idx, piece in enumerate(pieces):
                enriched = f"{art['title']}\n\n{piece}"
                cid = hashlib.sha1(f"{art['article_id']}:{idx}".encode("utf-8")).hexdigest()[:18]
                conn.execute(
                    """
                    INSERT INTO chunks (chunk_id, article_id, chunk_index, text, token_estimate, embedding_json)
                    VALUES (?, ?, ?, ?, ?, NULL)
                    """,
                    (cid, art["article_id"], idx, enriched, int(len(enriched.split()) * 1.3)),
                )
                total += 1
        conn.commit()
    print(f"Built {total} chunks across {len(articles)} articles.")
    return total


def embed_chunks(db_path: Path = DEFAULT_CORPUS_DB, *, batch_size: int = 16, max_chunks: int = 0) -> int:
    client = OllamaClient()
    if not client.is_available(timeout=2.0):
        print("Ollama is not running—skipping dense embeddings (BM25 hybrid search still works immediately).")
        return 0
    print(f"Computing dense embeddings using Ollama model: {client.embedding_model}")
    embedded = 0
    with open_corpus(db_path) as conn:
        rows = conn.execute("SELECT chunk_id, text FROM chunks WHERE embedding_json IS NULL").fetchall()
        if max_chunks > 0:
            rows = rows[:max_chunks]
        for start in range(0, len(rows), batch_size):
            batch = rows[start : start + batch_size]
            texts = [r["text"] for r in batch]
            try:
                vecs = client.embed(texts)
            except OllamaError as exc:
                print(f"Embedding batch failed ({exc}); stopping cleanly.")
                break
            for r, vec in zip(batch, vecs):
                conn.execute(
                    "UPDATE chunks SET embedding_json = ? WHERE chunk_id = ?",
                    (json.dumps(vec), r["chunk_id"]),
                )
            conn.commit()
            embedded += len(batch)
            print(f"Embedded {embedded}/{len(rows)} chunks", flush=True)
    return embedded


def main() -> int:
    ap = argparse.ArgumentParser(description="Chunk corpus and optionally embed with Ollama bge-m3.")
    ap.add_argument("--embed", action="store_true", help="Also generate dense embeddings via local Ollama.")
    ap.add_argument("--max-chunks", type=int, default=0, help="Optional cap for fast prototype embedding.")
    args = ap.parse_args()
    build_chunks()
    if args.embed:
        embed_chunks(max_chunks=args.max_chunks)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
