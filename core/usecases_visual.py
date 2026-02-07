"""Use cases for screenshot capture and visual feedback orchestration.

Implements the high-level workflow:
- capture screenshot -> create ResearchArtifact of type 'screenshot' -> persist via FileResearchRepository
- submit artifact metadata to FeedbackProvider -> persist via FileFeedbackRepository
"""
from __future__ import annotations

from datetime import datetime
from typing import Optional
import os
import uuid

from core.entities import ResearchArtifact, Feedback
from core.ports import ResearchRepository, FeedbackRepository, FeedbackProvider


class ScreenshotService:
    def __init__(self, repo: ResearchRepository, fb_repo: FeedbackRepository, screenshot_provider=None, feedback_provider: Optional[FeedbackProvider] = None):
        self.repo = repo
        self.fb_repo = fb_repo
        self.screenshot_provider = screenshot_provider
        self.feedback_provider = feedback_provider

    def _artifact_id(self, url: str, section: str, iteration: int) -> str:
        slug = url.replace("https://", "").replace("http://", "").replace('/', '-')
        return f"{slug}-{section}-{iteration}-{int(datetime.utcnow().timestamp())}"

    def capture_page(self, url: str, topic: str, section: str = "full", viewport=(1280, 800), iteration: int = 0, headless: bool = True):
        artifact_id = self._artifact_id(url, section, iteration)
        # perform capture via provider (may raise if not installed)
        if not self.screenshot_provider:
            raise RuntimeError("No screenshot_provider configured")
        meta = self.screenshot_provider.capture_page(url=url, topic=topic, artifact_id=artifact_id, viewport=viewport, full_page=True)
        # create ResearchArtifact with image reference in content
        image_rel = os.path.relpath(meta["image_path"], os.path.join(os.path.dirname(__file__), ".."))
        art = ResearchArtifact(
            id=artifact_id,
            title=f"Screenshot {section} @ {url}",
            source=url,
            timestamp=datetime.utcnow(),
            summary=f"Screenshot capture of {section} at viewport {viewport}",
            content=f"![screenshot]({image_rel})\n\nCaptured metadata: {meta}",
            confidence=None,
            tags=[topic],
            metadata={"url": url, "viewport": str(viewport), "section": section, "iteration": iteration},
            artifact_type="screenshot",
        )
        path = self.repo.save(art)
        return art, path

    def capture_element(self, url: str, topic: str, selector: str, section: str, viewport=(1280, 800), iteration: int = 0):
        artifact_id = self._artifact_id(url, section, iteration)
        if not self.screenshot_provider:
            raise RuntimeError("No screenshot_provider configured")
        meta = self.screenshot_provider.capture_element(url=url, topic=topic, artifact_id=artifact_id, selector=selector, viewport=viewport)
        image_rel = os.path.relpath(meta["image_path"], os.path.join(os.path.dirname(__file__), ".."))
        art = ResearchArtifact(
            id=artifact_id,
            title=f"Screenshot element {section} @ {url}",
            source=url,
            timestamp=datetime.utcnow(),
            summary=f"Element screenshot for selector {selector}",
            content=f"![screenshot]({image_rel})\n\nCaptured metadata: {meta}",
            confidence=None,
            tags=[topic],
            metadata={"url": url, "viewport": str(viewport), "section": section, "selector": selector, "iteration": iteration},
            artifact_type="screenshot",
        )
        path = self.repo.save(art)
        return art, path

    def request_feedback(self, artifact: ResearchArtifact, prompt: str = ""):
        if not self.feedback_provider:
            raise RuntimeError("No feedback_provider configured")
        # build minimal artifact dict for provider
        art_dict = {
            "id": artifact.id,
            "title": artifact.title,
            "artifact_type": artifact.artifact_type,
            "source": artifact.source,
            "content": artifact.content,
            "metadata": artifact.metadata,
        }
        fb = self.feedback_provider.request_feedback(art_dict, prompt=prompt)
        fb_entity = Feedback(
            id=str(uuid.uuid4()),
            artifact_id=artifact.id,
            timestamp=datetime.utcnow(),
            reviewer=fb.get("reviewer", "gemini"),
            summary=fb.get("summary", ""),
            details=fb.get("details", ""),
            scores=fb.get("scores", {}),
            metadata={"provider_model": fb.get("model", "unknown")},
        )
        path = self.fb_repo.save_feedback(fb_entity)
        return fb_entity, path

*** End Patch