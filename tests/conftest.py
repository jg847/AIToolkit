import json
import os
import shutil
import tempfile
from types import SimpleNamespace

import pytest


@pytest.fixture(scope="session")
def tmp_research_root(tmp_path_factory):
    d = tmp_path_factory.mktemp("research_root")
    return str(d)


@pytest.fixture(autouse=True)
def isolate_repositories(monkeypatch, tmp_path):
    """Monkeypatch repository constructors to use a temp dir for tests.

    This prevents tests from writing into the package directory and keeps
    artifacts isolated and ephemeral.
    """
    import adapters.persistence.file_repo as fr
    import adapters.persistence.feedback_repo as fbr

    real_file_init = fr.FileResearchRepository.__init__
    real_feedback_init = fbr.FileFeedbackRepository.__init__

    def _file_init(self, base_dir: str = None):
        base = str(tmp_path / "research")
        os.makedirs(base, exist_ok=True)
        # call original to preserve any initialization behavior
        real_file_init(self, base)

    def _fb_init(self, base_dir: str = None):
        base = str(tmp_path / "research")
        os.makedirs(base, exist_ok=True)
        real_feedback_init(self, base)

    monkeypatch.setattr(fr.FileResearchRepository, "__init__", _file_init)
    monkeypatch.setattr(fbr.FileFeedbackRepository, "__init__", _fb_init)

    yield SimpleNamespace(tmpdir=str(tmp_path))

    # cleanup
    try:
        shutil.rmtree(str(tmp_path))
    except Exception:
        pass
