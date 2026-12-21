"""Per-article sentiment tagging and Ollama 'what's going on' summary synthesis."""

from __future__ import annotations

import re
import sys
from pathlib import Path
from typing import Literal

REPO_ROOT = Path(__file__).resolve().parent.parent.parent
if str(REPO_ROOT) not in sys.path:
    sys.path.insert(0, str(REPO_ROOT))

from shared.ollama_client import OllamaClient, OllamaError

from .models import NewsArticle, ResolvedStock

POSITIVE_WORDS = {
    "gain", "gains", "surge", "surges", "surged", "jump", "jumps", "rally", "rallies", "profit",
    "growth", "beat", "beats", "record", "win", "wins", "deal", "contract", "upgrade", "buy",
    "bullish", "rise", "rises", "rose", "up", "strong", "boost", "expansion", "dividend", "high",
    "outperform", "order", "approval", "launch", "partnership", "positive", "recover", "recovery",
}
NEGATIVE_WORDS = {
    "fall", "falls", "fell", "drop", "drops", "plunge", "plunges", "slump", "loss", "losses",
    "miss", "misses", "cut", "cuts", "downgrade", "sell", "bearish", "decline", "down", "weak",
    "probe", "penalty", "fine", "lawsuit", "fraud", "warning", "delay", "layoff", "layoffs",
    "concern", "concerns", "slips", "slip", "tumble", "crash", "risk", "negative", "low", "tariff",
}
WORD_RE = re.compile(r"[a-z]+")


def tag_sentiment(text: str) -> Literal["positive", "negative", "neutral"]:
    tokens = WORD_RE.findall(text.lower())
    pos = sum(1 for t in tokens if t in POSITIVE_WORDS)
    neg = sum(1 for t in tokens if t in NEGATIVE_WORDS)
    if pos > neg:
        return "positive"
    if neg > pos:
        return "negative"
    return "neutral"


def synthesize_overview(stock: ResolvedStock, articles: list[NewsArticle], ollama: OllamaClient | None = None) -> tuple[str, str]:
    """Return (summary_text, mode) using Ollama when available or concise deterministic summary."""
    if not articles:
        return f"No fresh articles found for {stock.name} ({stock.symbol}) in the selected window.", "none"

    pos_n = sum(1 for a in articles if a.sentiment == "positive")
    neg_n = sum(1 for a in articles if a.sentiment == "negative")
    neu_n = len(articles) - pos_n - neg_n

    client = ollama or OllamaClient()
    if client.is_available(timeout=1.2):
        bullet_block = "\n".join(
            f"- [{a.source}] {a.title}: {a.summary[:160]}" for a in articles[:8]
        )
        prompt = (
            f"You are a concise Indian equity news analyst. Summarize what is currently happening with "
            f"{stock.name} ({stock.symbol}) based ONLY on these recent headlines. "
            f"Write 2 to 3 crisp sentences with no bullet points and no fabricated numbers.\n\n{bullet_block}"
        )
        try:
            msg = client.chat([{"role": "user", "content": prompt}], temperature=0.2)
            text = (msg.get("content") or "").strip()
            if text:
                return text, "ollama"
        except OllamaError:
            pass

    top_titles = "; ".join(a.title for a in articles[:3])
    tone = "mostly positive" if pos_n > neg_n else "cautious/negative" if neg_n > pos_n else "mixed/neutral"
    return (
        f"Tracking {len(articles)} recent stories for {stock.name} ({stock.symbol}) with {tone} sentiment "
        f"({pos_n} positive, {neg_n} negative, {neu_n} neutral). Top headlines: {top_titles}."
    ), "extractive"
