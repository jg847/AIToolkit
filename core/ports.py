from __future__ import annotations
from typing import List, Protocol, Tuple

from core.entities import ResearchArtifact


class ResearchRepository(Protocol):
    def save(self, artifact: ResearchArtifact) -> str:
        """Persist artifact and return stored path."""

    def list_by_topic(self, topic: str) -> List[ResearchArtifact]:
        """List artifacts for a topic."""

    def search_by_keyword(self, keyword: str) -> List[Tuple[ResearchArtifact, float]]:
        """Keyword lookup returning artifacts with score."""

    def semantic_search(self, query: str, top_k: int = 5) -> List[Tuple[ResearchArtifact, float, str]]:
        """Semantic lookup returning artifacts with score and explanation."""


class SearchProvider(Protocol):
    def search(self, query: str, limit: int = 5) -> List[dict]:
        """Return raw search hits as dicts with at least 'title','source','content'."""

    def summarize(self, text: str) -> str:
        """Summarize a long text into a concise summary."""

    def confidence(self, summary: str) -> float:
        """Estimate confidence/freshness for a summary (0-1)."""


class FeedbackProvider(Protocol):
    def request_feedback(self, artifact: dict, prompt: str = "") -> dict:
        """Send artifact and context to an external reviewer and return structured feedback.

        The returned dict must include keys: summary, details, scores (optional), reviewer.
        """


class FeedbackRepository(Protocol):
    def save_feedback(self, feedback: object) -> str:
        """Persist feedback and return stored path."""

    def list_feedback_for_artifact(self, artifact_id: str) -> List[object]:
        """List feedback objects for a given artifact id."""
