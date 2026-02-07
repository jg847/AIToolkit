"""Adapter wrapping OpenAI actions behind the SearchProvider port.

This adapter is isolated from core business rules and only used when the
environment provides an OpenAI API key. It does not perform any persistence.
"""
import os
from typing import List

import openai

from core.ports import SearchProvider
from config import load_config


class OpenAISearchProvider(SearchProvider):
    def __init__(self, api_key: str = None, model: str = "gpt-4o-mini"):
        if api_key:
            key = api_key
        else:
            try:
                cfg = load_config()
                key = cfg.get("OPENAI_API_KEY")
            except RuntimeError:
                key = os.getenv("OPENAI_API_KEY")
        if not key:
            raise RuntimeError("OPENAI_API_KEY required. Set in .env file (OPENAI_API_KEY=sk-...) or pass explicitly.")
        openai.api_key = key
        self.model = model

    def search(self, query: str, limit: int = 5) -> List[dict]:
        # This adapter asks the model to produce structured search hits.
        prompt = (
            f"You are a web-research assistant. Given a query, produce up to {limit} results as JSON list. "
            "Each item should have title, source, url, and content. Be concise and factual.\n\n"
            f"Query: \"{query}\""
        )
        resp = openai.ChatCompletion.create(
            model=self.model,
            messages=[{"role": "user", "content": prompt}],
            max_tokens=1024,
        )
        text = resp.choices[0].message.content
        # The provider expects JSON; try to extract JSON from response.
        import json

        try:
            data = json.loads(text)
        except Exception:
            # fallback: wrap the full text as a single result
            data = [
                {
                    "title": f"OpenAI result for {query}",
                    "source": "openai-generated",
                    "content": text,
                }
            ]
        return data[:limit]

    def summarize(self, text: str) -> str:
        resp = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are a concise summarizer."},
                {"role": "user", "content": f"Summarize the following text in 3 sentences:\n\n{text}"},
            ],
            max_tokens=256,
        )
        return resp.choices[0].message.content.strip()

    def confidence(self, summary: str) -> float:
        # Ask the model for a numeric confidence between 0 and 1
        resp = openai.ChatCompletion.create(
            model=self.model,
            messages=[
                {"role": "system", "content": "You are an estimator that outputs a single float between 0 and 1."},
                {"role": "user", "content": f"Given this summary, how confident are you (0-1)?\n\n{summary}"},
            ],
            max_tokens=10,
        )
        txt = resp.choices[0].message.content.strip()
        try:
            return float(txt)
        except Exception:
            return 0.5
