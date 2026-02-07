import json
import os
from click.testing import CliRunner

import cli


def test_helpdoc_shows_commands():
    runner = CliRunner()
    result = runner.invoke(cli.cli, ["helpdoc"])
    assert result.exit_code == 0
    assert "AIToolkit" in result.output or "Onboarding" in result.output


def test_research_and_list_creates_artifact():
    runner = CliRunner()
    # run research (uses MockSearchProvider) and persist
    res = runner.invoke(cli.cli, ["research", "unit test query", "--topic", "unit-test", "--limit", "2"]) 
    assert res.exit_code == 0
    data = json.loads(res.output)
    assert "stored_paths" in data
    # now list the topic and ensure output contains created titles
    res2 = runner.invoke(cli.cli, ["list", "unit-test"])
    assert res2.exit_code == 0
    assert "Mock result for 'unit test query'" in res2.output


def test_retrieve_keyword_matches():
    runner = CliRunner()
    # create artifacts
    runner.invoke(cli.cli, ["research", "keyword-special", "--topic", "kwtopic", "--limit", "1"]) 
    res = runner.invoke(cli.cli, ["retrieve", "keyword-special"])
    assert res.exit_code == 0
    assert "keyword-special" in res.output or "Mock result for" in res.output
