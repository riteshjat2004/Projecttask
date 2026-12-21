"""Shared data models for Task 2 stock news lookup."""

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field


class ResolvedStock(BaseModel):
    query: str
    symbol: str
    name: str
    nse_ticker: str | None = None
    bse_ticker: str | None = None
    resolved_via: str = "seed_map"


class NewsArticle(BaseModel):
    title: str
    source: str
    url: str
    published_at: datetime
    summary: str = ""
    sentiment: Literal["positive", "negative", "neutral"] | None = None


class StockNewsResponse(BaseModel):
    stock: ResolvedStock
    articles: list[NewsArticle] = Field(default_factory=list)
    total_raw: int = 0
    duplicates_removed: int = 0
    sources_queried: list[str] = Field(default_factory=list)
    overall_summary: str | None = None
    warnings: list[str] = Field(default_factory=list)
