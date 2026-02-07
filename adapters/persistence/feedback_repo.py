import os
import yaml
from datetime import datetime
from typing import List

from core.entities import Feedback
from core.ports import FeedbackRepository


class FileFeedbackRepository(FeedbackRepository):
    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def _artifact_feedback_dir(self, artifact_id: str) -> str:
        d = os.path.join(self.base_dir, "feedback", artifact_id)
        os.makedirs(d, exist_ok=True)
        return d

    def save_feedback(self, feedback: Feedback) -> str:
        d = self._artifact_feedback_dir(feedback.artifact_id)
        ts = int(feedback.timestamp.timestamp())
        fname = f"{ts}_{feedback.reviewer}_feedback.md"
        path = os.path.join(d, fname)
        front = {
            "id": feedback.id,
            "artifact_id": feedback.artifact_id,
            "timestamp": feedback.timestamp.isoformat(),
            "reviewer": feedback.reviewer,
            "scores": feedback.scores,
            "metadata": feedback.metadata,
        }
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n")
            yaml.safe_dump(front, f)
            f.write("---\n\n")
            f.write("# Summary\n\n")
            f.write(feedback.summary + "\n\n")
            f.write("# Details\n\n")
            f.write(feedback.details + "\n")
        return path

    def list_feedback_for_artifact(self, artifact_id: str) -> List[Feedback]:
        d = self._artifact_feedback_dir(artifact_id)
        results = []
        if not os.path.exists(d):
            return results
        for fname in sorted(os.listdir(d), reverse=True):
            if not fname.endswith(".md"):
                continue
            path = os.path.join(d, fname)
            with open(path, "r", encoding="utf-8") as f:
                text = f.read()
            parts = text.split("---")
            front = yaml.safe_load(parts[1]) if len(parts) > 1 else {}
            body = "---".join(parts[2:]).strip() if len(parts) > 2 else ""
            summary = body.split("\n\n")[0].replace('# Summary\n', '').strip()
            details = body.split("# Details\n\n")[-1].strip() if "# Details" in body else ""
            fb = Feedback(
                id=front.get("id", fname),
                artifact_id=front.get("artifact_id", artifact_id),
                timestamp=datetime.fromisoformat(front.get("timestamp")) if front.get("timestamp") else datetime.fromtimestamp(os.path.getmtime(path)),
                reviewer=front.get("reviewer", "unknown"),
                summary=summary,
                details=details,
                scores=front.get("scores", {}),
                metadata=front.get("metadata", {}),
            )
            results.append(fb)
        return results
