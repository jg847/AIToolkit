"""Adapter wrapping Gemini multimodal feedback via the google-generativeai SDK.

This adapter is isolated from core business rules and placed in the adapters layer.
It depends on environment configuration (GEMINI_API_KEY) and the google-generativeai
package. It translates artifact metadata into a structured prompt, sends it to Gemini,
and parses the response into structured feedback matching the FeedbackProvider contract.
"""
import os
import json
from datetime import datetime

from config import load_config


class GeminiProvider:
    """Real Gemini multimodal feedback provider.

    Sends artifact metadata and optional context to Google's Gemini API,
    receives structured feedback including summary, details, and scores.
    """

    def __init__(self, api_key: str = None, model: str = "gemini-2.0-flash"):
        """Initialize Gemini provider with API key and model selection."""
        import google.generativeai as genai

        if api_key:
            key = api_key
        else:
            try:
                cfg = load_config()
                key = cfg.get("GEMINI_API_KEY")
            except RuntimeError:
                key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY required. Set in .env file (GEMINI_API_KEY=AIza...) or pass explicitly.")
        genai.configure(api_key=key)
        self.model = model
        self.client = genai.GenerativeModel(model)

    def request_feedback(self, artifact: dict, prompt: str = "") -> dict:
        """Send artifact to Gemini and return structured feedback.

        The artifact dict should include: id, title, type, source, content, etc.
        Returns a dict with keys: summary, details, scores, reviewer, timestamp, prompt.
        """
        # Build a structured prompt for Gemini
        art_type = artifact.get("artifact_type") or artifact.get("type") or "document"
        title = artifact.get("title") or "artifact"
        content = artifact.get("content") or ""
        source = artifact.get("source") or "unknown"

        system_prompt = (
            "You are an expert feedback provider. Given an artifact, provide structured,"
            " actionable feedback. Return a JSON object with keys:\n"
            '- "summary": one-line summary of your feedback\n'
            '- "details": 2-3 sentences of detailed feedback\n'
            '- "scores": dict of metric -> score (0-1) if applicable\n'
            'Only return valid JSON, no markdown or extra text.'
        )

        user_message = (
            f"Artifact type: {art_type}\n"
            f"Title: {title}\n"
            f"Source: {source}\n"
            f"Content:\n{content}\n"
        )
        if prompt:
            user_message += f"\nAdditional context: {prompt}\n"
        user_message += "\nProvide structured feedback as JSON."

        try:
            response = self.client.generate_content(
                [system_prompt, user_message],
                generation_config={"temperature": 0.7},
            )
            text = response.text.strip()

            # Try to parse as JSON
            try:
                data = json.loads(text)
            except json.JSONDecodeError:
                # If not pure JSON, try to extract JSON block
                start = text.find("{")
                end = text.rfind("}") + 1
                if start >= 0 and end > start:
                    data = json.loads(text[start:end])
                else:
                    # Fallback: return raw text
                    data = {
                        "summary": "Feedback from Gemini",
                        "details": text[:500],
                        "scores": {},
                    }

            # Ensure required keys
            feedback = {
                "summary": data.get("summary") or f"Feedback for {title}",
                "details": data.get("details") or "See summary",
                "scores": data.get("scores") or {},
                "reviewer": "gemini",
                "timestamp": datetime.utcnow().isoformat(),
                "prompt": prompt,
            }
            return feedback
        except Exception as e:
            # Fail gracefully with a structured error response
            return {
                "summary": f"Error requesting feedback: {str(e)}",
                "details": "Gemini API call failed. Check your API key and quota.",
                "scores": {},
                "reviewer": "gemini-error",
                "timestamp": datetime.utcnow().isoformat(),
                "prompt": prompt,
            }
