"""SQLite corpus schema for Task 5 (500 scraped Indian financial news articles + chunks)."""

from __future__ import annotations

import sqlite3
from contextlib import contextmanager
from pathlib import Path
from typing import Iterator

DEFAULT_CORPUS_DB = Path(__file__).resolve().parent.parent / "data" / "news_corpus.db"

CORPUS_SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS articles (
    article_id TEXT PRIMARY KEY,
    url TEXT UNIQUE NOT NULL,
    canonical_url TEXT UNIQUE,
    source TEXT NOT NULL,
    title TEXT NOT NULL,
    author TEXT,
    published_at TEXT,
    body_text TEXT NOT NULL,
    content_hash TEXT UNIQUE NOT NULL,
    word_count INTEGER NOT NULL,
    scraped_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS chunks (
    chunk_id TEXT PRIMARY KEY,
    article_id TEXT NOT NULL,
    chunk_index INTEGER NOT NULL,
    text TEXT NOT NULL,
    token_estimate INTEGER NOT NULL,
    embedding_json TEXT,
    FOREIGN KEY (article_id) REFERENCES articles (article_id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_articles_published ON articles (published_at);
CREATE INDEX IF NOT EXISTS idx_articles_source ON articles (source);
CREATE INDEX IF NOT EXISTS idx_chunks_article ON chunks (article_id);
"""


@contextmanager
def open_corpus(db_path: Path = DEFAULT_CORPUS_DB) -> Iterator[sqlite3.Connection]:
    db_path = Path(db_path)
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    try:
        conn.executescript(CORPUS_SCHEMA_SQL)
        yield conn
        conn.commit()
    finally:
        conn.close()
