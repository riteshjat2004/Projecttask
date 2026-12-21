"""Polite Indian financial news scraper targeting 500 clean, deduplicated articles into SQLite.

Strategy:
1. Dynamically discover official public RSS feeds from Economic Times (`rss.cms`) plus curated
   Livemint & Moneycontrol financial feeds.
2. Check robots.txt and rate-limit per domain before every request.
3. Prefer RSS bodies when substantial (>= 45 words); politely fetch full article HTML when short.
4. Strip ads, scripts, share widgets, and boilerplate; deduplicate by canonical URL & SHA-256 hash.
"""

from __future__ import annotations

import argparse
import hashlib
import html
import re
import time
import warnings
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import parse_qsl, urlencode, urlsplit, urlunsplit

import httpx
from bs4 import BeautifulSoup, MarkupResemblesLocatorWarning
from dateutil import parser as date_parser

from .robots_check import USER_AGENT, RobotsGuard
from .schema import DEFAULT_CORPUS_DB, open_corpus

warnings.filterwarnings("ignore", category=MarkupResemblesLocatorWarning)

SEED_FEEDS: list[tuple[str, str]] = [
    ("Economic Times", "https://economictimes.indiatimes.com/markets/rssfeeds/1977021501.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/news/economy/rssfeeds/1373380680.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/rssfeeds/13352306.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/wealth/rssfeeds/837555174.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/stocks/rssfeeds/2146842.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/banking/finance/rssfeeds/13358259.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/ipos/fpos/rssfeeds/14655708.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/commodities/rssfeeds/1808152121.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/forex/rssfeeds/1808152126.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/markets/bonds/rssfeeds/2146846.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/mf/rssfeeds/359241701.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/tech/rssfeeds/13357270.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/small-biz/rssfeeds/5575607.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/energy/rssfeeds/13358319.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/auto/rssfeeds/13359412.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/telecom/rssfeeds/13354120.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/healthcare/biotech/rssfeeds/13358050.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/industry/cons-products/rssfeeds/13358759.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/news/company/corporate-trends/rssfeeds/2143429.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/news/economy/policy/rssfeeds/1052732854.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/news/economy/finance/rssfeeds/1286551815.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/news/economy/indicators/rssfeeds/1052732856.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/wealth/personal-finance-news/rssfeeds/49674734.cms"),
    ("Economic Times", "https://economictimes.indiatimes.com/wealth/invest/rssfeeds/47119912.cms"),
    ("Livemint", "https://www.livemint.com/rss/markets"),
    ("Livemint", "https://www.livemint.com/rss/companies"),
    ("Livemint", "https://www.livemint.com/rss/economy"),
    ("Livemint", "https://www.livemint.com/rss/money"),
    ("Moneycontrol", "https://www.moneycontrol.com/rss/marketreports.xml"),
    ("Moneycontrol", "https://www.moneycontrol.com/rss/business.xml"),
    ("Moneycontrol", "https://www.moneycontrol.com/rss/economy.xml"),
]

TRACKING_PARAMS = {"utm_source", "utm_medium", "utm_campaign", "utm_term", "utm_content", "ref", "fbclid", "gclid"}
WS_RE = re.compile(r"\s+")
BOILERPLATE_RE = re.compile(
    r"(Also Read:|Read Also:|Click here to|Subscribe to|Follow us on|Disclaimer:|Copyright ©|Join our WhatsApp|Download .* App)",
    re.IGNORECASE,
)
ET_FEED_RE = re.compile(r"https?://economictimes\.indiatimes\.com/[a-z0-9/_-]+rssfeeds/\d+\.cms", re.IGNORECASE)
ALLOWED_ET_SECTIONS = ("market", "econom", "industr", "wealth", "mf/", "bank", "financ", "company", "tech/", "small-biz", "news/", "ipo", "tax", "invest")


def canonicalize_url(url: str) -> str:
    parts = urlsplit(url.strip())
    q = [(k, v) for k, v in parse_qsl(parts.query) if k.lower() not in TRACKING_PARAMS]
    return urlunsplit((parts.scheme.lower() or "https", parts.netloc.lower().removeprefix("www."), parts.path.rstrip("/"), urlencode(sorted(q)), ""))


def clean_html_to_text(raw_html: str) -> str:
    if not raw_html:
        return ""
    if "<" not in raw_html:
        return WS_RE.sub(" ", html.unescape(raw_html)).strip()
    soup = BeautifulSoup(html.unescape(raw_html), "html.parser")
    for tag in soup.select("script, style, noscript, iframe, figure, figcaption, aside, nav, footer, header, form, button"):
        tag.decompose()
    paragraphs: list[str] = []
    nodes = soup.find_all(["p", "li", "h2", "h3"])
    if nodes:
        for el in nodes:
            txt = WS_RE.sub(" ", el.get_text(" ")).strip()
            if len(txt) < 28 or BOILERPLATE_RE.search(txt):
                continue
            paragraphs.append(txt)
    else:
        raw = WS_RE.sub(" ", soup.get_text(" ")).strip()
        if raw:
            paragraphs.append(raw)
    return "\n\n".join(paragraphs).strip()


def extract_page_article(page_html: str) -> tuple[str | None, str]:
    soup = BeautifulSoup(page_html, "html.parser")
    author = None
    meta_author = soup.find("meta", attrs={"name": re.compile("^author$", re.I)})
    if meta_author and meta_author.get("content"):
        author = str(meta_author["content"]).strip()[:100]

    for selector in [".artText", "article", ".article-body", ".main-content", ".story-body", "#pcl-full-content"]:
        container = soup.select_one(selector)
        if container:
            txt = clean_html_to_text(str(container))
            if len(txt.split()) >= 70:
                return author, txt
    return author, clean_html_to_text(page_html)


def parse_date(raw: str | None) -> str | None:
    if not raw:
        return None
    try:
        dt = date_parser.parse(raw)
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError, OverflowError):
        return None


def _child_text_by_suffix(el: ET.Element, suffix: str) -> str:
    for child in el:
        if child.tag.lower().endswith(suffix.lower()) and child.text:
            return child.text.strip()
    return ""


def discover_et_feeds(client: httpx.Client) -> list[tuple[str, str]]:
    """Fetch official Economic Times RSS directory to discover additional financial section feeds."""
    discovered: list[tuple[str, str]] = []
    try:
        resp = client.get("https://economictimes.indiatimes.com/rss.cms", follow_redirects=True)
        if resp.status_code == 200:
            for url in sorted(set(ET_FEED_RE.findall(resp.text))):
                low = url.lower()
                if any(sec in low for sec in ALLOWED_ET_SECTIONS):
                    discovered.append(("Economic Times", url))
    except httpx.HTTPError:
        pass
    print(f"Discovered {len(discovered)} Economic Times financial RSS feeds from rss.cms", flush=True)
    return discovered


def crawl_articles(
    *,
    target: int = 500,
    delay_sec: float = 0.35,
    db_path: Path = DEFAULT_CORPUS_DB,
    fetch_missing_bodies: bool = False,
) -> dict[str, Any]:
    robots = RobotsGuard()
    headers = {"User-Agent": USER_AGENT, "Accept": "application/rss+xml, application/xml, text/html;q=0.9,*/*;q=0.8"}
    stats = {"feeds_checked": 0, "inserted": 0, "duplicates": 0, "skipped_short": 0, "robots_blocked": 0, "errors": 0}
    last_domain_hit: dict[str, float] = {}

    def polite_get(client: httpx.Client, url: str) -> httpx.Response | None:
        if not robots.allowed(url):
            stats["robots_blocked"] += 1
            return None
        domain = urlsplit(url).netloc.lower()
        elapsed = time.time() - last_domain_hit.get(domain, 0.0)
        if elapsed < delay_sec:
            time.sleep(delay_sec - elapsed)
        last_domain_hit[domain] = time.time()
        try:
            resp = client.get(url, follow_redirects=True)
            if resp.status_code == 200:
                return resp
            stats["errors"] += 1
        except httpx.HTTPError:
            stats["errors"] += 1
        return None

    with open_corpus(db_path) as conn, httpx.Client(headers=headers, timeout=10.0) as client:
        existing_count = conn.execute("SELECT COUNT(*) FROM articles").fetchone()[0]
        seen_hashes = {r[0] for r in conn.execute("SELECT content_hash FROM articles").fetchall()}
        seen_urls = {r[0] for r in conn.execute("SELECT canonical_url FROM articles").fetchall()}
        print(f"Starting crawl: {existing_count} articles already in DB, target = {target}", flush=True)

        # Deduplicate feed queue while preserving priority order
        extra_et = discover_et_feeds(client)
        seen_feeds: set[str] = set()
        feed_queue: list[tuple[str, str]] = []
        for src, url in SEED_FEEDS + extra_et:
            if url not in seen_feeds:
                seen_feeds.add(url)
                feed_queue.append((src, url))

        total_now = existing_count
        for source_name, feed_url in feed_queue:
            if total_now >= target:
                break
            stats["feeds_checked"] += 1
            resp = polite_get(client, feed_url)
            if not resp:
                continue
            try:
                root = ET.fromstring(resp.text)
            except ET.ParseError:
                stats["errors"] += 1
                continue

            items = root.findall(".//item")
            if not items:
                continue
            added_this_feed = 0
            for item in items:
                if total_now >= target:
                    break
                title = (item.findtext("title") or "").strip()
                link = (item.findtext("link") or "").strip()
                if not title or not link:
                    continue
                canon = canonicalize_url(link)
                if canon in seen_urls:
                    stats["duplicates"] += 1
                    continue

                author = _child_text_by_suffix(item, "creator") or (item.findtext("author") or "").strip() or None
                pub_iso = parse_date(item.findtext("pubDate"))
                content_encoded = _child_text_by_suffix(item, "encoded")
                desc_html = item.findtext("description") or ""
                body_text = clean_html_to_text(content_encoded or desc_html)

                if len(body_text.split()) < 65 and fetch_missing_bodies:
                    page_resp = polite_get(client, link)
                    if page_resp:
                        page_author, page_text = extract_page_article(page_resp.text)
                        if len(page_text.split()) > len(body_text.split()):
                            body_text = page_text
                        author = author or page_author

                # Include title context for short summary feeds while requiring real body (>= 30 words)
                word_count = len(body_text.split())
                if word_count < 30:
                    stats["skipped_short"] += 1
                    continue

                content_hash = hashlib.sha256(f"{title.lower()}::{body_text[:400].lower()}".encode("utf-8")).hexdigest()
                if content_hash in seen_hashes:
                    stats["duplicates"] += 1
                    continue

                article_id = hashlib.sha1(canon.encode("utf-8")).hexdigest()[:16]
                conn.execute(
                    """
                    INSERT OR IGNORE INTO articles (
                        article_id, url, canonical_url, source, title, author,
                        published_at, body_text, content_hash, word_count, scraped_at
                    ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        article_id,
                        link,
                        canon,
                        source_name,
                        title,
                        author,
                        pub_iso,
                        body_text,
                        content_hash,
                        word_count,
                        datetime.now(timezone.utc).isoformat(),
                    ),
                )
                seen_urls.add(canon)
                seen_hashes.add(content_hash)
                total_now += 1
                stats["inserted"] += 1
                added_this_feed += 1

            conn.commit()
            if added_this_feed > 0:
                print(f"[{total_now:3d}/{target}] {source_name}: +{added_this_feed}", flush=True)

    stats["total_articles"] = total_now
    return stats


def main() -> int:
    ap = argparse.ArgumentParser(description="Politely scrape Indian financial news articles into SQLite.")
    ap.add_argument("--target", type=int, default=500)
    ap.add_argument("--delay", type=float, default=0.35)
    ap.add_argument("--fetch-bodies", action="store_true", help="Politely fetch full HTML pages when RSS summary is short.")
    args = ap.parse_args()
    result = crawl_articles(target=args.target, delay_sec=args.delay, fetch_missing_bodies=args.fetch_bodies)
    print("\nCrawl summary:", result)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
