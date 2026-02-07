"""WebSearchProvider adapter

Provides simple web search via DuckDuckGo HTML and content extraction
using requests + BeautifulSoup. Designed to be a drop-in provider for the
research toolkit: it exposes a `search(query, limit=3)` method which returns
a list of dicts: {"url", "title", "text"}.
"""
from __future__ import annotations

import logging
from typing import List, Dict, Optional

import requests
from bs4 import BeautifulSoup

logger = logging.getLogger(__name__)


class WebSearchProvider:
    """Simple web search + fetch provider.

    Methods
    - search(query, limit=3): run a DuckDuckGo HTML search and fetch top results
    - fetch(url): GET the URL and extract readable text
    """

    DUCKDUCKGO_HTML = "https://duckduckgo.com/html/"

    def __init__(self, session: Optional[requests.Session] = None, timeout: int = 10):
        self.session = session or requests.Session()
        self.timeout = timeout

    def search(self, query: str, limit: int = 3) -> List[Dict[str, str]]:
        """Search the web using DuckDuckGo HTML interface and fetch results.

        Returns a list of dicts with keys: url, title, text
        """
        params = {"q": query}
        try:
            resp = self.session.post(self.DUCKDUCKGO_HTML, data=params, timeout=self.timeout)
        except Exception as exc:
            logger.warning("DuckDuckGo search failed: %s", exc)
            return []

        if resp.status_code != 200:
            logger.warning("DuckDuckGo returned status %s", resp.status_code)
            return []

        soup = BeautifulSoup(resp.text, "html.parser")
        results = []
        for a in soup.select("a.result__a, a[data-testid='result-title-a']"):
            href = a.get("href")
            title = a.get_text(strip=True)
            if not href:
                continue
            # DuckDuckGo returns redirect links; try to use the href directly
            results.append({"url": href, "title": title})
            if len(results) >= limit:
                break

        outputs = []
        for r in results:
            text = self.fetch(r["url"]) or ""
            outputs.append({"url": r["url"], "title": r.get("title", ""), "text": text})

        return outputs

    def fetch(self, url: str) -> Optional[str]:
        """Fetch a URL and attempt to extract the main textual content.

        Uses a heuristic to pick <article>, <main>, or the largest <div>.
        Returns plain text (multi-line) or None on failure.
        """
        try:
            resp = self.session.get(url, timeout=self.timeout, headers={"User-Agent": "Mozilla/5.0"})
        except Exception as exc:
            logger.debug("Failed to fetch %s: %s", url, exc)
            return None

        if resp.status_code != 200:
            logger.debug("Non-200 from %s: %s", url, resp.status_code)
            return None

        soup = BeautifulSoup(resp.text, "html.parser")

        # Prefer semantic elements
        candidate = soup.find("article") or soup.find("main")
        if not candidate:
            # pick the largest div by text length
            divs = soup.find_all("div")
            if divs:
                candidate = max(divs, key=lambda d: len(d.get_text(strip=True)))
        if not candidate:
            candidate = soup.body
        if not candidate:
            return None

        # remove scripts/styles
        for tag in candidate.select("script, style, noscript, svg, iframe"):
            tag.decompose()

        text = candidate.get_text(separator="\n", strip=True)
        return text


__all__ = ["WebSearchProvider"]
