"""Screenshot provider using Playwright (optional dependency).

Provides capture methods for full-page, section, and element screenshots.
If Playwright is not installed or browsers are not available, methods raise
RuntimeError with actionable guidance.
"""
from __future__ import annotations

import logging
import os
from typing import Dict, Optional, Tuple
from pathlib import Path
from urllib.parse import urlparse

logger = logging.getLogger(__name__)


class ScreenshotProvider:
    def __init__(self, headless: bool = True, timeout: int = 30, base_dir: Optional[str] = None):
        self.headless = headless
        self.timeout = timeout
        self.base_dir = base_dir or os.path.join(os.path.dirname(__file__), "..", "research")

    def _ensure_playwright(self):
        try:
            from playwright.sync_api import sync_playwright
        except Exception as e:
            raise RuntimeError(
                "Playwright is required for screenshot capture. Install with: pip install playwright && playwright install chromium"
            ) from e
        return sync_playwright

    def _ensure_output_dir(self, topic: str) -> str:
        d = os.path.join(self.base_dir, topic, "images")
        os.makedirs(d, exist_ok=True)
        return d

    def _filename_for(self, topic: str, artifact_id: str, suffix: str = "png") -> str:
        out = self._ensure_output_dir(topic)
        fname = f"{artifact_id}.{suffix}"
        return os.path.join(out, fname)

    def capture_page(self, url: str, topic: str, artifact_id: str, viewport: Tuple[int, int] = (1280, 800), full_page: bool = True) -> Dict:
        """Capture full page screenshot for a URL.

        Returns metadata dict: {image_path, width, height, url, viewport}
        """
        sync_playwright = self._ensure_playwright()
        out_path = self._filename_for(topic, artifact_id)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
            page = context.new_page()
            page.goto(url, wait_until="networkidle", timeout=self.timeout * 1000)
            # deterministic: wait for stable snapshot
            page.wait_for_timeout(500)
            page.screenshot(path=out_path, full_page=full_page)
            browser.close()
        return {"image_path": out_path, "viewport": viewport, "url": url}

    def capture_element(self, url: str, topic: str, artifact_id: str, selector: str, viewport: Tuple[int, int] = (1280, 800)) -> Dict:
        """Capture screenshot of a specific element identified by CSS selector.

        Returns metadata dict similar to capture_page.
        """
        sync_playwright = self._ensure_playwright()
        out_path = self._filename_for(topic, artifact_id)
        with sync_playwright() as p:
            browser = p.chromium.launch(headless=self.headless)
            context = browser.new_context(viewport={"width": viewport[0], "height": viewport[1]})
            page = context.new_page()
            page.goto(url, wait_until="networkidle", timeout=self.timeout * 1000)
            page.wait_for_selector(selector, timeout=self.timeout * 1000)
            elem = page.query_selector(selector)
            if not elem:
                browser.close()
                raise RuntimeError(f"Selector not found: {selector}")
            bbox = elem.bounding_box()
            if not bbox:
                browser.close()
                raise RuntimeError(f"Unable to compute bounding box for selector: {selector}")
            # deterministic small wait
            page.wait_for_timeout(200)
            elem.screenshot(path=out_path)
            browser.close()
        return {"image_path": out_path, "selector": selector, "url": url}

*** End Patch