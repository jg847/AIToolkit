import json
import os
from click.testing import CliRunner
from pathlib import Path

import cli


def test_list_test_artifacts_creates_metadata(tmp_path):
    runner = CliRunner()
    res = runner.invoke(cli.cli, ["list-test-artifacts", "--limit", "4"]) 
    assert res.exit_code == 0
    # output is paths, ensure files exist
    lines = [l.strip() for l in res.output.splitlines() if l.strip()]
    assert len(lines) >= 1
    for p in lines:
        assert os.path.exists(p)
        assert p.endswith(".json")


def test_submit_and_get_feedback(tmp_path):
    runner = CliRunner()
    # create a fake artifact metadata file by invoking test artifact collector
    res = runner.invoke(cli.cli, ["list-test-artifacts", "--limit", "2"]) 
    assert res.exit_code == 0
    meta_paths = [l.strip() for l in res.output.splitlines() if l.strip()]
    assert meta_paths
    artifact_meta = meta_paths[0]
    # submit for feedback
    res2 = runner.invoke(cli.cli, ["submit-artifact", artifact_meta, "--prompt", "Focus on clarity"]) 
    assert res2.exit_code == 0
    data = json.loads(res2.output)
    assert "saved_feedback" in data
    # now retrieve feedback for artifact id (read meta to get id)
    with open(artifact_meta, "r", encoding="utf-8") as f:
        meta = json.load(f)
    art_id = meta.get("id")
    res3 = runner.invoke(cli.cli, ["get-feedback", art_id])
    assert res3.exit_code == 0
    assert "by mock-gemini" in res3.output or "mock-gemini" in res3.output
