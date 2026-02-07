"""A simple, deterministic mock search provider used for onboarding and testing.

This provider simulates external research results and summarization so that
an AI agent can discover and use the toolkit without external API keys.
"""
from typing import List


class MockSearchProvider:
    def search(self, query: str, limit: int = 5) -> List[dict]:
        results = []
        for i in range(limit):
            results.append(
                {
                    "title": f"Mock result for '{query}' #{i+1}",
                    "source": "mock://generated",
                    "content": f"Full content for mock result {i+1} about {query}. This is deterministic and safe for onboarding.",
                }
            )
        return results

    def summarize(self, text: str) -> str:
        # deterministic concise summary
        s = text.strip()
        if len(s) > 240:
            s = s[:237] + "..."
        return f"[MOCK SUMMARY] {s}"

    def confidence(self, summary: str) -> float:
        return 0.5
