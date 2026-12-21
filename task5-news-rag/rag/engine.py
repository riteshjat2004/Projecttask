"""Hybrid RAG engine (pure-Python Okapi BM25 + optional Ollama bge-m3 cosine similarity via RRF)."""

from __future__ import annotations

import json
import math
import re
import sys
from collections import Counter
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))
TASK_DIR = Path(__file__).resolve().parent.parent
if str(TASK_DIR) not in sys.path:
    sys.path.insert(0, str(TASK_DIR))

from scraper.schema import DEFAULT_CORPUS_DB, open_corpus
from shared.ollama_client import OllamaClient, OllamaError

from .prompts import ABSTENTION_TEXT, GROUNDED_SYSTEM_PROMPT

TOKEN_RE = re.compile(r"[a-z0-9]+")
STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "be", "been", "being", "to", "of", "in", "on",
    "for", "and", "or", "by", "with", "at", "from", "as", "it", "its", "this", "that", "these",
    "those", "what", "which", "who", "how", "when", "where", "why", "did", "does", "do", "has",
    "have", "had", "will", "would", "can", "could", "about", "latest", "recent", "news", "tell",
    "me", "say", "said", "says",
}


def tokenize(text: str) -> list[str]:
    return [t for t in TOKEN_RE.findall(text.lower()) if len(t) > 1 and t not in STOPWORDS]


@dataclass
class ChunkRecord:
    chunk_id: str
    article_id: str
    title: str
    url: str
    source: str
    author: str | None
    published_at: str | None
    text: str
    tokens: list[str]
    term_counts: Counter[str]
    embedding: np.ndarray | None


class HybridNewsRAG:
    def __init__(self, db_path: Path = DEFAULT_CORPUS_DB, ollama: OllamaClient | None = None) -> None:
        self.db_path = Path(db_path)
        self.ollama = ollama or OllamaClient()
        self.chunks: list[ChunkRecord] = []
        self.idf: dict[str, float] = {}
        self.avg_doc_len: float = 1.0
        self.has_embeddings: bool = False
        self.reload()

    def reload(self) -> None:
        self.chunks = []
        if not self.db_path.exists():
            return
        with open_corpus(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT c.chunk_id, c.article_id, c.text, c.embedding_json,
                       a.title, a.url, a.source, a.author, a.published_at
                FROM chunks c
                JOIN articles a ON a.article_id = c.article_id
                """
            ).fetchall()

        df: Counter[str] = Counter()
        total_len = 0
        emb_count = 0
        for r in rows:
            toks = tokenize(r["text"])
            tc = Counter(toks)
            for t in tc:
                df[t] += 1
            total_len += len(toks)
            emb = None
            if r["embedding_json"]:
                try:
                    arr = np.asarray(json.loads(r["embedding_json"]), dtype=np.float32)
                    norm = np.linalg.norm(arr)
                    if norm > 0:
                        emb = arr / norm
                        emb_count += 1
                except (ValueError, TypeError):
                    emb = None
            self.chunks.append(
                ChunkRecord(
                    chunk_id=r["chunk_id"],
                    article_id=r["article_id"],
                    title=r["title"],
                    url=r["url"],
                    source=r["source"],
                    author=r["author"],
                    published_at=r["published_at"],
                    text=r["text"],
                    tokens=toks,
                    term_counts=tc,
                    embedding=emb,
                )
            )
        n = len(self.chunks)
        self.avg_doc_len = (total_len / n) if n else 1.0
        self.idf = {t: math.log(1.0 + (n - c + 0.5) / (c + 0.5)) for t, c in df.items()}
        self.has_embeddings = emb_count > 0

    def get_corpus_stats(self) -> dict[str, Any]:
        if not self.db_path.exists():
            return {"articles": 0, "chunks": 0, "sources": {}, "embeddings_ready": False}
        with open_corpus(self.db_path) as conn:
            art_n = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
            chk_n = conn.execute("SELECT COUNT(*) FROM chunks").fetchone()[0]
            emb_n = conn.execute("SELECT COUNT(*) FROM chunks WHERE embedding_json IS NOT NULL").fetchone()[0]
            src_rows = conn.execute("SELECT source, COUNT(*) as c FROM articles GROUP BY source ORDER BY c DESC").fetchall()
            dates = conn.execute("SELECT MIN(published_at), MAX(published_at) FROM articles WHERE published_at IS NOT NULL").fetchone()
        return {
            "articles": art_n,
            "chunks": chk_n,
            "embedded_chunks": emb_n,
            "embeddings_ready": emb_n > 0,
            "sources": {r[0]: r[1] for r in src_rows},
            "earliest_date": dates[0] if dates else None,
            "latest_date": dates[1] if dates else None,
        }

    def _bm25_score(self, query_tokens: list[str], chunk: ChunkRecord, k1: float = 1.5, b: float = 0.75) -> float:
        doc_len = len(chunk.tokens)
        score = 0.0
        for t in query_tokens:
            tf = chunk.term_counts.get(t, 0)
            if tf == 0:
                continue
            idf = self.idf.get(t, 0.0)
            denom = tf + k1 * (1.0 - b + b * (doc_len / self.avg_doc_len))
            score += idf * ((tf * (k1 + 1.0)) / max(denom, 1e-9))
        return score

    def _rewrite_followup(self, question: str, history: list[dict[str, str]] | None) -> str:
        if not history:
            return question
        q_lower = question.lower().strip()
        followup_triggers = ("it ", "its ", "they ", "their ", "that ", "this ", "more about", "what else", "and what")
        if any(q_lower.startswith(tr) or tr in q_lower for tr in followup_triggers):
            last_user = next((m["content"] for m in reversed(history) if m.get("role") == "user"), "")
            if last_user:
                return f"{last_user} {question}"
        return question

    def retrieve(
        self,
        query: str,
        *,
        top_k: int = 5,
        source_filter: str | None = None,
        company_filter: str | None = None,
        date_from: str | None = None,
    ) -> list[dict[str, Any]]:
        if not self.chunks:
            return []
        q_tokens = tokenize(query)
        if not q_tokens:
            return []

        candidates: list[ChunkRecord] = []
        comp_low = company_filter.strip().lower() if company_filter else ""
        src_low = source_filter.strip().lower() if source_filter else ""
        for ch in self.chunks:
            if src_low and ch.source.lower() != src_low:
                continue
            if comp_low and comp_low not in ch.text.lower() and comp_low not in ch.title.lower():
                continue
            if date_from and ch.published_at and ch.published_at[:10] < date_from[:10]:
                continue
            candidates.append(ch)

        if not candidates:
            return []

        # BM25 ranking
        bm25_scored = [(i, self._bm25_score(q_tokens, ch)) for i, ch in enumerate(candidates)]
        bm25_ranked = [pair for pair in sorted(bm25_scored, key=lambda x: x[1], reverse=True) if pair[1] > 0]
        bm25_rank_map = {idx: rank for rank, (idx, _) in enumerate(bm25_ranked[:40], start=1)}
        bm25_score_map = dict(bm25_ranked)

        # Optional dense vector ranking (Ollama bge-m3:latest)
        vec_rank_map: dict[int, int] = {}
        vec_score_map: dict[int, float] = {}
        if self.has_embeddings and self.ollama.is_available(timeout=1.0):
            try:
                q_vec_list = self.ollama.embed([query])[0]
                q_vec = np.asarray(q_vec_list, dtype=np.float32)
                norm = np.linalg.norm(q_vec)
                if norm > 0:
                    q_vec /= norm
                    vec_scored = [
                        (i, float(np.dot(q_vec, ch.embedding)))
                        for i, ch in enumerate(candidates)
                        if ch.embedding is not None
                    ]
                    vec_ranked = sorted(vec_scored, key=lambda x: x[1], reverse=True)
                    vec_rank_map = {idx: rank for rank, (idx, _) in enumerate(vec_ranked[:40], start=1)}
                    vec_score_map = dict(vec_ranked)
            except OllamaError:
                pass

        # Reciprocal Rank Fusion (RRF) across keyword + semantic results
        rrf_k = 60.0
        combined_ids = set(bm25_rank_map.keys()) | set(vec_rank_map.keys())
        fused: list[tuple[int, float]] = []
        for idx in combined_ids:
            rrf = 0.0
            if idx in bm25_rank_map:
                rrf += 1.0 / (rrf_k + bm25_rank_map[idx])
            if idx in vec_rank_map:
                rrf += 1.0 / (rrf_k + vec_rank_map[idx])
            fused.append((idx, rrf))
        fused.sort(key=lambda x: x[1], reverse=True)

        # Deduplicate to at most 1 best chunk per article for diverse citations
        results: list[dict[str, Any]] = []
        seen_articles: set[str] = set()
        for idx, rrf in fused:
            ch = candidates[idx]
            if ch.article_id in seen_articles:
                continue
            bm25_val = bm25_score_map.get(idx, 0.0)
            vec_val = vec_score_map.get(idx, 0.0)
            # Compute token coverage ratio so unrelated queries cleanly trigger "I don't know"
            q_set = set(q_tokens)
            overlap = len(q_set & set(ch.tokens)) / max(1, len(q_set))
            results.append(
                {
                    "chunk_id": ch.chunk_id,
                    "article_id": ch.article_id,
                    "title": ch.title,
                    "url": ch.url,
                    "source": ch.source,
                    "author": ch.author,
                    "published_at": ch.published_at,
                    "text": ch.text,
                    "bm25_score": round(bm25_val, 3),
                    "vec_score": round(vec_val, 3),
                    "rrf_score": round(rrf, 5),
                    "token_overlap": round(overlap, 3),
                }
            )
            seen_articles.add(ch.article_id)
            if len(results) >= top_k:
                break
        return results

    def _extractive_grounded_answer(self, question: str, sources: list[dict[str, Any]]) -> str:
        """Crisp sentence-level extractive synthesis with exact [S#] citations when Ollama is offline."""
        q_tokens = set(tokenize(question))
        best_sentences: list[tuple[int, str, str]] = []
        for idx, src in enumerate(sources, start=1):
            label = f"[S{idx}]"
            # Split chunk body (skip repeated title line) into sentences
            body = src["text"].split("\n\n", 1)[-1]
            for sent in re.split(r"(?<=[.!?])\s+", body):
                clean = sent.strip()
                if len(clean) < 35:
                    continue
                overlap = len(q_tokens & set(tokenize(clean)))
                if overlap > 0:
                    best_sentences.append((overlap, clean, label))
        best_sentences.sort(key=lambda x: x[0], reverse=True)
        picked = best_sentences[:4]
        if not picked:
            return ABSTENTION_TEXT
        lines = [f"{sent} {label}" for _, sent, label in picked]
        return " ".join(lines)

    def answer(
        self,
        question: str,
        *,
        history: list[dict[str, str]] | None = None,
        top_k: int = 5,
        source_filter: str | None = None,
        company_filter: str | None = None,
        date_from: str | None = None,
    ) -> dict[str, Any]:
        rewritten = self._rewrite_followup(question, history)
        hits = self.retrieve(
            rewritten,
            top_k=top_k,
            source_filter=source_filter,
            company_filter=company_filter,
            date_from=date_from,
        )

        # Groundedness abstention gate: refuse to answer if no strong match exists in archive
        top_bm25 = hits[0]["bm25_score"] if hits else 0.0
        top_overlap = hits[0]["token_overlap"] if hits else 0.0
        top_vec = hits[0]["vec_score"] if hits else 0.0
        low_confidence = (not hits) or (top_bm25 < 2.2 and top_vec < 0.52) or (top_overlap < 0.25 and top_vec < 0.55)

        if low_confidence:
            return {
                "question": question,
                "answer": ABSTENTION_TEXT,
                "abstained": True,
                "mode": "abstention_gate",
                "search_mode": "hybrid" if self.has_embeddings else "bm25",
                "citations": [],
                "retrieved_chunks": hits[:3],
            }

        citations = [
            {
                "id": f"S{i}",
                "title": h["title"],
                "url": h["url"],
                "source": h["source"],
                "published_at": h["published_at"],
                "author": h["author"],
                "bm25_score": h["bm25_score"],
                "vec_score": h["vec_score"],
            }
            for i, h in enumerate(hits, start=1)
        ]

        mode = "extractive"
        answer_text = ""
        if self.ollama.is_available(timeout=1.2):
            sources_block = "\n\n".join(
                f"[S{i}] Title: {h['title']}\nSource: {h['source']} | Date: {(h['published_at'] or '')[:10]}\nExcerpt: {h['text'][:900]}"
                for i, h in enumerate(hits, start=1)
            )
            prompt = f"<sources>\n{sources_block}\n</sources>\n\nQuestion: {question}\nAnswer strictly from <sources> with inline [S1], [S2] citations."
            try:
                msg = self.ollama.chat(
                    [
                        {"role": "system", "content": GROUNDED_SYSTEM_PROMPT},
                        {"role": "user", "content": prompt},
                    ],
                    temperature=0.1,
                )
                candidate = (msg.get("content") or "").strip()
                if candidate:
                    answer_text = candidate
                    mode = "ollama"
            except OllamaError:
                pass

        if not answer_text:
            answer_text = self._extractive_grounded_answer(rewritten, hits)
            mode = "extractive"

        abstained = ABSTENTION_TEXT.lower()[:18] in answer_text.lower()
        return {
            "question": question,
            "answer": answer_text,
            "abstained": abstained,
            "mode": mode,
            "search_mode": "hybrid" if self.has_embeddings else "bm25",
            "citations": [] if abstained else citations,
            "retrieved_chunks": hits,
        }
