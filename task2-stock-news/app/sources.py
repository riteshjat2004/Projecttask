"""Concurrent multi-source stock news fetcher using RSS feeds (Google News, Yahoo Finance, Bing News)."""

from __future__ import annotations

import asyncio
import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from urllib.parse import quote_plus

import httpx
from bs4 import BeautifulSoup
from dateutil import parser as date_parser

from .models import NewsArticle, ResolvedStock

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
        "(KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept": "application/rss+xml, application/xml, text/xml;q=0.9, */*;q=0.8",
}
WS_RE = re.compile(r"\s+")


def _strip_html(raw: str, max_len: int = 220) -> str:
    if not raw:
        return ""
    soup = BeautifulSoup(html.unescape(raw), "html.parser")
    text = WS_RE.sub(" ", soup.get_text(" ")).strip()
    if len(text) <= max_len:
        return text
    cut = text[:max_len].rsplit(" ", 1)[0]
    return f"{cut}..."


def _parse_pubdate(raw: str | None) -> datetime:
    if not raw:
        return datetime.now(timezone.utc)
    try:
        dt = date_parser.parse(raw)
        if dt.tzinfo is None:
            return dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc)
    except (ValueError, TypeError, OverflowError):
        return datetime.now(timezone.utc)


def _parse_rss_xml(xml_text: str, default_source: str) -> list[NewsArticle]:
    root = ET.fromstring(xml_text)
    items: list[NewsArticle] = []
    for item in root.findall(".//item"):
        title = (item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        if not title or not link:
            continue
        desc_raw = item.findtext("description") or ""
        pub_raw = item.findtext("pubDate")
        source_el = item.find("source")
        source_name = (source_el.text.strip() if source_el is not None and source_el.text else "") or default_source

        # Bing News sometimes uses News:Source
        if source_name == default_source:
            for child in item:
                if child.tag.lower().endswith("source") and child.text:
                    source_name = child.text.strip()
                    break

        summary = _strip_html(desc_raw)
        # Avoid repeating the exact headline as the summary
        if summary.lower().startswith(title.lower()[:40]):
            summary = f"Latest coverage from {source_name}."
        elif not summary:
            summary = f"Latest coverage from {source_name}."

        # Skip bare quote pages and obvious foreign-exchange ticker collisions (e.g. TCS:CA)
        lower_title = title.lower()
        if lower_title.endswith("share price") or lower_title.endswith("stock price"):
            continue
        if ":ca)" in lower_title or "tsx:" in lower_title or "nyse:" in lower_title:
            continue

        items.append(
            NewsArticle(
                title=title,
                source=source_name,
                url=link,
                published_at=_parse_pubdate(pub_raw),
                summary=summary,
            )
        )
    return items


async def _fetch_feed(client: httpx.AsyncClient, label: str, url: str) -> tuple[str, list[NewsArticle], str | None]:
    try:
        resp = await client.get(url, follow_redirects=True)
        resp.raise_for_status()
        articles = _parse_rss_xml(resp.text, default_source=label)
        return label, articles, None
    except (httpx.HTTPError, ET.ParseError) as exc:
        return label, [], f"{label} unavailable: {type(exc).__name__}"


async def fetch_multi_source_news(stock: ResolvedStock, *, days: int = 7, timeout: float = 8.0) -> tuple[list[NewsArticle], list[str], list[str]]:
    """Query Google News RSS, Yahoo Finance RSS, and Bing News RSS concurrently."""
    query_term = quote_plus(f'"{stock.name}" OR {stock.symbol} stock')
    google_url = f"https://news.google.com/rss/search?q={query_term}+when:{days}d&hl=en-IN&gl=IN&ceid=IN:en"
    yahoo_ticker = stock.nse_ticker or stock.bse_ticker or stock.symbol
    yahoo_url = f"https://feeds.finance.yahoo.com/rss/2.0/headline?s={quote_plus(yahoo_ticker)}&region=IN&lang=en-IN"
    bing_url = f"https://www.bing.com/news/search?q={quote_plus(f'{stock.name} {stock.symbol} share')}&format=rss&cc=IN"

    feeds = [
        ("Google News", google_url),
        ("Yahoo Finance", yahoo_url),
        ("Bing News", bing_url),
    ]

    async with httpx.AsyncClient(timeout=timeout, headers=HEADERS) as client:
        results = await asyncio.gather(*(_fetch_feed(client, label, url) for label, url in feeds))

    all_articles: list[NewsArticle] = []
    sources_queried: list[str] = []
    warnings: list[str] = []
    for label, articles, err in results:
        sources_queried.append(label)
        if err:
            warnings.append(err)
        else:
            all_articles.extend(articles)

    return all_articles, sources_queried, warnings
