from datetime import datetime
from typing import Dict
import uuid

from core.entities import Feedback
from core.ports import FeedbackProvider, FeedbackRepository


class FeedbackService:
    """Application service coordinating artifact submission to a feedback provider
    and persistent storage of the resulting feedback.
    """

    def __init__(self, provider: FeedbackProvider, repo: FeedbackRepository):
        self._provider = provider
        self._repo = repo

    def submit_artifact(self, artifact: Dict, prompt: str = "") -> str:
        """Send artifact to provider and persist returned feedback. Returns saved path."""
        raw = self._provider.request_feedback(artifact, prompt=prompt)
        fb = Feedback(
            id=str(uuid.uuid4()),
            artifact_id=artifact.get("id") or artifact.get("title") or "unknown",
            timestamp=datetime.utcnow(),
            reviewer=raw.get("reviewer", "external"),
            summary=raw.get("summary", ""),
            details=raw.get("details", ""),
            scores=raw.get("scores", {}),
            metadata={"prompt": raw.get("prompt", prompt), "provider": raw.get("reviewer", "external")},
        )
        return self._repo.save_feedback(fb)

    def get_feedback(self, artifact_id: str):
        return self._repo.list_feedback_for_artifact(artifact_id)
