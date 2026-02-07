from datetime import datetime
from typing import List

from core.entities import ResearchArtifact
from core.ports import ResearchRepository, SearchProvider


class ResearchService:
    """Application business rules coordinating search and persistence.

    This class depends only on port interfaces (`ResearchRepository`, `SearchProvider`).
    """

    def __init__(self, repo: ResearchRepository, provider: SearchProvider):
        self._repo = repo
        self._provider = provider

    def perform_research(self, query: str, topic: str = "general", limit: int = 5) -> List[str]:
        """Conduct search, summarize results, and persist artifacts.

        Returns list of stored paths.
        """
        hits = self._provider.search(query, limit=limit)
        stored_paths = []
        for i, hit in enumerate(hits):
            title = hit.get("title") or f"result-{i}"
            source = hit.get("source") or hit.get("url") or "unknown"
            content = hit.get("content") or ""
            summary = self._provider.summarize(content)
            confidence = float(self._provider.confidence(summary))
            artifact = ResearchArtifact(
                id=f"{topic}-{i}-{int(datetime.utcnow().timestamp())}",
                title=title,
                source=source,
                timestamp=datetime.utcnow(),
                summary=summary,
                content=content,
                confidence=confidence,
                tags=[topic],
                metadata={"query": query},
            )
            path = self._repo.save(artifact)
            stored_paths.append(path)
        return stored_paths

    def retrieve_by_topic(self, topic: str) -> List[ResearchArtifact]:
        return self._repo.list_by_topic(topic)

    def retrieve_by_keyword(self, keyword: str):
        return self._repo.search_by_keyword(keyword)

    def semantic_lookup(self, query: str, top_k: int = 5):
        return self._repo.semantic_search(query, top_k=top_k)
