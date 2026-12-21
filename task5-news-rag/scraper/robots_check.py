"""Polite robots.txt checker cached per domain."""

from __future__ import annotations

import urllib.robotparser
from urllib.parse import urlsplit

import httpx

USER_AGENT = "NewsRAGPrototype/1.0 (+educational-interview-project)"


class RobotsGuard:
    def __init__(self, user_agent: str = USER_AGENT) -> None:
        self.user_agent = user_agent
        self._cache: dict[str, urllib.robotparser.RobotFileParser | None] = {}

    def _load(self, origin: str) -> urllib.robotparser.RobotFileParser | None:
        if origin in self._cache:
            return self._cache[origin]
        robots_url = f"{origin}/robots.txt"
        rp = urllib.robotparser.RobotFileParser()
        try:
            resp = httpx.get(robots_url, headers={"User-Agent": self.user_agent}, timeout=6.0, follow_redirects=True)
            if resp.status_code == 200:
                rp.parse(resp.text.splitlines())
                self._cache[origin] = rp
                return rp
        except httpx.HTTPError:
            pass
        self._cache[origin] = None
        return None

    def allowed(self, url: str) -> bool:
        parts = urlsplit(url)
        origin = f"{parts.scheme}://{parts.netloc}"
        rp = self._load(origin)
        if rp is None:
            return True
        return rp.can_fetch(self.user_agent, url)
