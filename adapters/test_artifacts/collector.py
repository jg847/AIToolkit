import os
import json
from datetime import datetime
from typing import List

from adapters.search.mock_provider import MockSearchProvider


class TestArtifactCollector:
    """Collect deterministic multimodal test artifacts using a SearchProvider.

    For offline onboarding we use `MockSearchProvider` which returns a mix of
    artifact types. Artifacts are stored under <base_dir>/test_artifacts/ with
    a JSON metadata file and a placeholder content file.
    """

    def __init__(self, base_dir: str):
        self.base_dir = base_dir
        os.makedirs(self.base_dir, exist_ok=True)
        self.provider = MockSearchProvider()

    def fetch_samples(self, query: str = "multimodal samples", limit: int = 6) -> List[str]:
        hits = self.provider.search(query, limit=limit)
        saved = []
        art_dir = os.path.join(self.base_dir, "test_artifacts")
        os.makedirs(art_dir, exist_ok=True)
        for i, h in enumerate(hits):
            # Decide artifact type deterministically
            types = ["image", "screenshot", "chart", "document", "markdown", "plot"]
            art_type = types[i % len(types)]
            title = h.get("title")
            ts = int(datetime.utcnow().timestamp())
            slug = f"{ts}_{i}_{art_type}"
            meta = {
                "id": slug,
                "title": title,
                "type": art_type,
                "source": h.get("source"),
                "collected_at": datetime.utcnow().isoformat(),
                "origin_query": query,
            }
            meta_path = os.path.join(art_dir, f"{slug}.json")
            content_path = os.path.join(art_dir, f"{slug}.txt")
            with open(meta_path, "w", encoding="utf-8") as m:
                json.dump(meta, m, indent=2)
            with open(content_path, "w", encoding="utf-8") as c:
                c.write(h.get("content", ""))
            saved.append(meta_path)
        return saved
