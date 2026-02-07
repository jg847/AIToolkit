from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict, List, Optional


@dataclass
class ResearchArtifact:
    """Domain entity representing a single research artifact."""
    id: str
    title: str
    source: str
    timestamp: datetime
    summary: str
    content: str
    confidence: Optional[float] = None
    tags: List[str] = field(default_factory=list)
    metadata: Dict[str, str] = field(default_factory=dict)
    artifact_type: str = "text"


@dataclass
class Feedback:
    """Domain entity representing feedback produced by a reviewer (e.g., Gemini 3)."""
    id: str
    artifact_id: str
    timestamp: datetime
    reviewer: str
    summary: str
    details: str
    scores: Dict[str, float] = field(default_factory=dict)
    metadata: Dict[str, str] = field(default_factory=dict)
