"""Mock Gemini-like provider returning deterministic structured feedback.

This adapter is intended for offline development and autonomous agent onboarding.
It implements the `FeedbackProvider` protocol and returns predictable, explainable
feedback for different artifact types.
"""
from datetime import datetime
from typing import Dict


class MockGeminiProvider:
    def request_feedback(self, artifact: Dict, prompt: str = "") -> Dict:
        art_type = artifact.get("artifact_type", "text")
        title = artifact.get("title", "artifact")
        reviewer = "mock-gemini"
        base_summary = f"Feedback for {title} (type={art_type})"
        details = "This is deterministic mock feedback intended for onboarding and testing."
        scores = {}
        if art_type in ("image", "screenshot"):
            details += "\n- Visual composition: check alignment, contrast, and labeling."
            scores = {"clarity": 0.6, "composition": 0.7}
        elif art_type in ("chart", "plot"):
            details += "\n- Chart axes should be labeled; legend clarity; consider colorblind-safe palette."
            scores = {"readability": 0.65, "accuracy": 0.8}
        elif art_type in ("document", "pdf", "markdown"):
            details += "\n- Ensure citations, concise executive summary, and clear headings."
            scores = {"clarity": 0.7, "completeness": 0.6}
        else:
            details += "\n- Verify content correctness and provide clearer context."
            scores = {"usefulness": 0.5}

        feedback = {
            "summary": base_summary,
            "details": details,
            "scores": scores,
            "reviewer": reviewer,
            "timestamp": datetime.utcnow().isoformat(),
            "prompt": prompt,
        }
        return feedback
