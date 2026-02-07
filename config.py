import os
from typing import Dict, List

from dotenv import load_dotenv


def load_config(required: List[str] = None) -> Dict[str, str]:
    """Load environment from .env at toolkit root. Fail explicitly if required keys missing."""
    # Do not expose secrets. This returns values but callers must not log them.
    env_path = os.path.join(os.path.dirname(__file__), ".env")
    load_dotenv(env_path, override=False)
    cfg = dict(os.environ)
    missing = []
    for k in (required or []):
        if not cfg.get(k):
            missing.append(k)
    if missing:
        raise RuntimeError(f"Missing required configuration keys: {', '.join(missing)}")
    return cfg
