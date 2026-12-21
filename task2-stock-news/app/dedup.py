"""URL canonicalization, headline deduplication, and recency sorting."""

from __future__ import annotations

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

from .models import NewsArticle

TRACKING_PARAMS = {
    "utm_source",
    "utm_medium",
    "utm_campaign",
    "utm_term",
    "utm_content",
    "oc",
    "guccounter",
    "guce_referrer",
    "guce_referrer_sig",
    "ref",
    "fbclid",
    "gclid",
}
STOPWORDS = {
    "the", "a", "an", "to", "of", "in", "on", "for", "and", "or", "by", "with", "at", "from",
    "as", "is", "are", "was", "were", "be", "after", "over", "its", "it", "this", "that", "new",
    "says", "report", "news", "ltd", "limited", "india", "share", "shares", "stock", "price",
}
NON_ALNUM_RE = re.compile(r"[^a-z0-9\s]+")
TRAILING_SOURCE_RE = re.compile(r"\s+[-|–—]\s+[^-|–—]{2,40}$")


def canonicalize_url(url: str) -> str:
    try:
        parts = urlsplit(url.strip())
        query = [
            (k, v)
            for k, v in parse_qsl(parts.query, keep_blank_values=False)
            if k.lower() not in TRACKING_PARAMS
        ]
        netloc = parts.netloc.lower().removeprefix("www.")
        path = parts.path.rstrip("/") or "/"
        return urlunsplit((parts.scheme.lower() or "https", netloc, path, urlencode(sorted(query)), ""))
    except ValueError:
        return url.strip()


def clean_headline(title: str) -> str:
    # Google News often appends " - Source Name" to headlines
    return TRAILING_SOURCE_RE.sub("", title.strip()).strip()


def _headline_tokens(title: str) -> set[str]:
    base = NON_ALNUM_RE.sub(" ", clean_headline(title).lower())
    return {tok for tok in base.split() if len(tok) > 1 and tok not in STOPWORDS}


def _jaccard(a: set[str], b: set[str]) -> float:
    if not a or not b:
        return 0.0
    return len(a & b) / len(a | b)


def deduplicate_and_sort(
    articles: list[NewsArticle],
    *,
    max_age_days: int = 7,
    similarity_threshold: float = 0.58,
) -> tuple[list[NewsArticle], int]:
    """Drop duplicates (canonical URL + headline Jaccard similarity) and sort newest-first."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=max_age_days)
    # Sort newest-first before dedup so we keep the freshest copy
    normalized: list[NewsArticle] = []
    for art in articles:
        pub = art.published_at
        if pub.tzinfo is None:
            pub = pub.replace(tzinfo=timezone.utc)
        else:
            pub = pub.astimezone(timezone.utc)
        if pub < cutoff:
            continue
        normalized.append(art.model_copy(update={"published_at": pub, "title": clean_headline(art.title)}))

    normalized.sort(key=lambda a: a.published_at, reverse=True)

    seen_urls: set[str] = set()
    kept_tokens: list[set[str]] = []
    kept: list[NewsArticle] = []
    removed = 0

    for art in normalized:
        canon = canonicalize_url(art.url)
        tokens = _headline_tokens(art.title)
        if canon in seen_urls or any(_jaccard(tokens, prev) >= similarity_threshold for prev in kept_tokens):
            removed += 1
            continue
        seen_urls.add(canon)
        kept_tokens.append(tokens)
        kept.append(art)

    return kept, removed
