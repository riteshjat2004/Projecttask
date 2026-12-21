"""Smoke tests for Task 2 stock resolver, deduplication, RSS parser, sentiment, and FastAPI routes."""

from __future__ import annotations

import asyncio
import sys
from datetime import datetime, timedelta, timezone
from pathlib import Path

TASK_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(TASK_DIR))

from fastapi.testclient import TestClient

from app.dedup import deduplicate_and_sort
from app.main import app
from app.models import NewsArticle
from app.resolver import resolve_stock
from app.sentiment import tag_sentiment
from app.sources import _parse_rss_xml


def main() -> None:
    async def check_resolver() -> None:
        syms = [(await resolve_stock(q)).symbol for q in ["TCS", "Tata Consultancy", "TCS.NS", "532540"]]
        assert syms == ["TCS", "TCS", "TCS", "TCS"], f"Expected all TCS, got {syms}"

    asyncio.run(check_resolver())

    now = datetime.now(timezone.utc)
    arts = [
        NewsArticle(
            title="TCS wins $500M deal - Moneycontrol",
            source="Moneycontrol",
            url="https://example.com/a?utm_source=x",
            published_at=now - timedelta(hours=1),
            summary="deal",
        ),
        NewsArticle(
            title="TCS wins $500M deal - Reuters",
            source="Reuters",
            url="https://example.com/a?utm_source=y",
            published_at=now - timedelta(hours=2),
            summary="deal",
        ),
        NewsArticle(
            title="TCS Q4 revenue surges on strong growth",
            source="ET",
            url="https://example.com/b",
            published_at=now - timedelta(minutes=10),
            summary="growth",
        ),
        NewsArticle(
            title="Very old TCS story",
            source="ET",
            url="https://example.com/old",
            published_at=now - timedelta(days=20),
            summary="old",
        ),
    ]
    keep, removed = deduplicate_and_sort(arts, max_age_days=7)
    assert len(keep) == 2 and removed == 1, (len(keep), removed)
    assert "revenue surges" in keep[0].title

    assert tag_sentiment("Profit surges on strong growth") == "positive"
    assert tag_sentiment("Shares plunge after fine and loss") == "negative"
    assert tag_sentiment("Board meeting scheduled next week") == "neutral"

    sample_rss = (
        "<rss><channel><item>"
        "<title>TCS Rally - Livemint</title>"
        "<link>https://livemint.com/tcs</link>"
        "<description>TCS rises 3%</description>"
        "<pubDate>Mon, 21 Dec 2026 08:00:00 GMT</pubDate>"
        "<source>Livemint</source>"
        "</item></channel></rss>"
    )
    parsed = _parse_rss_xml(sample_rss, "Google News")
    assert len(parsed) == 1 and parsed[0].source == "Livemint"

    client = TestClient(app)
    assert client.get("/").status_code == 200
    assert client.get("/api/health").json()["status"] == "ok"
    assert client.get("/api/news?q=   ").status_code == 404
    assert client.get("/api/news?q=ZZZNONEXISTENT99999").status_code == 404
    print("Task 2 smoke tests: ALL PASSED")


if __name__ == "__main__":
    main()
