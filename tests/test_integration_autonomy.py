import json
import os
from click.testing import CliRunner

import cli


def test_autonomous_agent_flow():
    """Simulate a fresh agent onboarding and using the toolkit end-to-end."""
    runner = CliRunner()
    # 1. discover via helpdoc
    res = runner.invoke(cli.cli, ["helpdoc"])
    assert res.exit_code == 0
    assert "commands" in res.output.lower() or "what is aitoolkit" in res.output.lower()

    # 2. collect test artifacts
    res2 = runner.invoke(cli.cli, ["list-test-artifacts", "--limit", "3"]) 
    assert res2.exit_code == 0
    meta_paths = [l.strip() for l in res2.output.splitlines() if l.strip()]
    assert meta_paths

    # 3. pick one artifact and submit
    artifact_meta = meta_paths[0]
    res3 = runner.invoke(cli.cli, ["submit-artifact", artifact_meta, "--prompt", "Autonomy test"])
    assert res3.exit_code == 0
    saved = json.loads(res3.output)["saved_feedback"]
    assert os.path.exists(saved)

    # 4. retrieve feedback
    with open(artifact_meta, "r", encoding="utf-8") as f:
        meta = json.load(f)
    art_id = meta.get("id")
    res4 = runner.invoke(cli.cli, ["get-feedback", art_id])
    assert res4.exit_code == 0
    assert "Feedback for" in res4.output or "mock-gemini" in res4.output
