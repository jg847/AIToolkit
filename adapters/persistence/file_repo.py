import os
import re
from datetime import datetime
from typing import List, Tuple

import yaml

from core.entities import ResearchArtifact
from core.ports import ResearchRepository


def _slugify(s: str) -> str:
    s = s.strip().lower()
    s = re.sub(r"[^a-z0-9-]+", "-", s)
    s = re.sub(r"-+", "-", s)
    return s.strip("-")


class FileResearchRepository(ResearchRepository):
    """File system repository storing research artifacts as Markdown with YAML frontmatter.

    Layout: <base_dir>/<topic_slug>/<timestamp>_<slug>.md
    """

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)

    def _topic_dir(self, topic: str) -> str:
        d = os.path.join(self.base_dir, _slugify(topic))
        os.makedirs(d, exist_ok=True)
        return d

    def save(self, artifact: ResearchArtifact) -> str:
        topic = artifact.tags[0] if artifact.tags else "general"
        fname = f"{int(artifact.timestamp.timestamp())}_{_slugify(artifact.title)}.md"
        path = os.path.join(self._topic_dir(topic), fname)
        front = {
            "id": artifact.id,
            "title": artifact.title,
            "source": artifact.source,
            "timestamp": artifact.timestamp.isoformat(),
            "confidence": artifact.confidence,
            "tags": artifact.tags,
            "metadata": artifact.metadata,
        }
        with open(path, "w", encoding="utf-8") as f:
            f.write("---\n")
            yaml.safe_dump(front, f)
            f.write("---\n\n")
            f.write(artifact.summary + "\n\n")
            f.write("## Full Content\n\n")
            f.write(artifact.content)
        return path

    def _load_artifact(self, path: str) -> ResearchArtifact:
        with open(path, "r", encoding="utf-8") as f:
            text = f.read()
        parts = text.split("---")
        if len(parts) < 3:
            raise ValueError("Invalid artifact format")
        front = yaml.safe_load(parts[1]) or {}
        body = "---".join(parts[2:]).strip()
        # assume summary is first paragraph
        summary = body.split("\n\n")[0].strip()
        content = body
        return ResearchArtifact(
            id=front.get("id", path),
            title=front.get("title", os.path.basename(path)),
            source=front.get("source", "unknown"),
            timestamp=datetime.fromisoformat(front.get("timestamp")) if front.get("timestamp") else datetime.fromtimestamp(os.path.getmtime(path)),
            summary=summary,
            content=content,
            confidence=front.get("confidence"),
            tags=front.get("tags", []),
            metadata=front.get("metadata", {}),
        )

    def list_by_topic(self, topic: str) -> List[ResearchArtifact]:
        d = self._topic_dir(topic)
        results = []
        for fname in sorted(os.listdir(d)):
            if fname.endswith(".md"):
                results.append(self._load_artifact(os.path.join(d, fname)))
        return results

    def search_by_keyword(self, keyword: str) -> List[Tuple[ResearchArtifact, float]]:
        keyword = keyword.lower()
        matches: List[Tuple[ResearchArtifact, float]] = []
        for root, _, files in os.walk(self.base_dir):
            for fname in files:
                if not fname.endswith(".md"):
                    continue
                path = os.path.join(root, fname)
                art = self._load_artifact(path)
                score = 0.0
                if keyword in art.title.lower():
                    score += 2.0
                if keyword in art.summary.lower():
                    score += 1.0
                if keyword in art.content.lower():
                    score += 0.5
                if score > 0.0:
                    matches.append((art, score))
        matches.sort(key=lambda x: x[1], reverse=True)
        return matches

    def semantic_search(self, query: str, top_k: int = 5) -> List[Tuple[ResearchArtifact, float, str]]:
        """Deterministic, explainable semantic search using TF-IDF over summaries.

        Returns tuples of (artifact, score, explanation)
        """
        from sklearn.feature_extraction.text import TfidfVectorizer
        import numpy as np

        paths = []
        summaries = []
        for root, _, files in os.walk(self.base_dir):
            for fname in files:
                if fname.endswith(".md"):
                    path = os.path.join(root, fname)
                    art = self._load_artifact(path)
                    paths.append(path)
                    summaries.append(art.summary)

        if not summaries:
            return []

        vectorizer = TfidfVectorizer().fit(summaries + [query])
        mat = vectorizer.transform(summaries)
        qv = vectorizer.transform([query])
        scores = (mat @ qv.T).toarray().ravel()
        ranked_idx = list(reversed(scores.argsort()))[:top_k]
        results = []
        for idx in ranked_idx:
            score = float(scores[idx])
            art = self._load_artifact(paths[idx])
            explanation = f"matched on TF-IDF score {score:.4f}"
            results.append((art, score, explanation))
        return results
