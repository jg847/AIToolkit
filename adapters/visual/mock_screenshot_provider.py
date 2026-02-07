"""Mock screenshot provider and tests for visual feedback workflow.

For offline development and testing without Playwright/browsers.
"""
import os
from datetime import datetime
from pathlib import Path


class MockScreenshotProvider:
    """Mock screenshot provider returning deterministic sample images."""

    def __init__(self, headless: bool = True, timeout: int = 30, base_dir: str = None):
        self.headless = headless
        self.timeout = timeout
        self.base_dir = base_dir or os.path.join(os.path.dirname(__file__), "..", "research")

    def _ensure_output_dir(self, topic: str) -> str:
        d = os.path.join(self.base_dir, topic, "images")
        os.makedirs(d, exist_ok=True)
        return d

    def _filename_for(self, topic: str, artifact_id: str, suffix: str = "png") -> str:
        out = self._ensure_output_dir(topic)
        fname = f"{artifact_id}.{suffix}"
        return os.path.join(out, fname)

    def capture_page(self, url: str, topic: str, artifact_id: str, viewport=(1280, 800), full_page: bool = True) -> dict:
        """Mock capture: create a 1x1 PNG placeholder."""
        out_path = self._filename_for(topic, artifact_id)
        # Create minimal PNG (1x1 transparent)
        png_bytes = bytes.fromhex("89504e470d0a1a0a0000000d494844520000000100000001080206000090773db30000000a49444154789c63f80f000001010001c40d1d270000000049454e44ae426082")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(png_bytes)
        return {"image_path": out_path, "viewport": viewport, "url": url}

    def capture_element(self, url: str, topic: str, artifact_id: str, selector: str, viewport=(1280, 800)) -> dict:
        """Mock element capture."""
        out_path = self._filename_for(topic, artifact_id)
        png_bytes = bytes.fromhex("89504e470d0a1a0a0000000d494844520000000100000001080206000090773db30000000a49444154789c63f80f000001010001c40d1d270000000049454e44ae426082")
        os.makedirs(os.path.dirname(out_path), exist_ok=True)
        with open(out_path, "wb") as f:
            f.write(png_bytes)
        return {"image_path": out_path, "selector": selector, "url": url}
