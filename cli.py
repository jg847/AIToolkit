import json
import os
from typing import Optional

import click

from adapters.persistence.file_repo import FileResearchRepository
from adapters.search.mock_provider import MockSearchProvider
from adapters.search.openai_provider import OpenAISearchProvider
from core.usecases import ResearchService
from adapters.feedback.mock_gemini_provider import MockGeminiProvider
from adapters.feedback.gemini_provider import GeminiProvider
from adapters.persistence.feedback_repo import FileFeedbackRepository
from core.usecases_feedback import FeedbackService
from adapters.test_artifacts.collector import TestArtifactCollector


def _select_search_provider(name: str):
    name = (name or "mock").lower()
    if name == "mock":
        return MockSearchProvider()
    if name == "openai":
        return OpenAISearchProvider()
    if name == "web":
        # import lazily to avoid optional dependency at test import time
        from adapters.search.web_search_provider import WebSearchProvider as _WSP
        return _WSP()
    raise click.UsageError(f"Unknown search provider: {name}")


def _select_feedback_provider(name: str):
    name = (name or "mock").lower()
    if name == "mock":
        return MockGeminiProvider()
    if name == "gemini":
        return GeminiProvider()
    raise click.UsageError(f"Unknown feedback provider: {name}")


BASE_DIR = os.path.join(os.path.dirname(__file__), "research")


@click.group()
def cli():
    """AIToolkit — agentic research CLI toolkit.

    Use this CLI to perform research, persist findings, and retrieve context.
    """


@cli.command()
@click.argument("query")
@click.option("--topic", default="general", help="Topic name to tag research")
@click.option("--limit", default=3, help="Number of search results to fetch")
@click.option("--provider", default="mock", help="Search provider to use: mock|openai")
def research(query: str, topic: str, limit: int, provider: str):
    """Perform research for QUERY and persist results under TOPIC."""
    repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
    prov = _select_search_provider(provider)
    svc = ResearchService(repo, prov)
    stored = svc.perform_research(query, topic=topic, limit=limit)
    click.echo(json.dumps({"stored_paths": stored}, indent=2))


@cli.command()
@click.argument("topic")
def list(topic: str):
    """List persisted research artifacts for TOPIC."""
    repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
    arts = repo.list_by_topic(topic)
    for a in arts:
        click.echo(f"- {a.title} ({a.timestamp.isoformat()}) [{a.source}] -> tags={','.join(a.tags)}")


@cli.command()
@click.argument("keyword")
def retrieve(keyword: str):
    """Retrieve artifacts matching KEYWORD."""
    repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
    matches = repo.search_by_keyword(keyword)
    for art, score in matches:
        click.echo(f"{score:.2f}\t{art.title}\t{art.source}\t{art.metadata.get('query')}")


@cli.command(name="semantic-search")
@click.argument("query")
@click.option("--top-k", default=3)
def semantic_search(query: str, top_k: int):
    """Perform deterministic semantic lookup over stored research summaries."""
    repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
    results = repo.semantic_search(query, top_k=top_k)
    for art, score, explanation in results:
        click.echo(f"{score:.4f}\t{art.title}\t{explanation}\n  summary: {art.summary}\n")


@cli.command()
def helpdoc():
    """Print machine-readable onboarding help for AI agents."""
    here = os.path.abspath(os.path.dirname(__file__))
    help_path = os.path.join(here, "docs", "help.md")
    with open(help_path, "r", encoding="utf-8") as f:
        click.echo(f.read())


@cli.command(name="submit-artifact")
@click.argument("artifact_meta_path")
@click.option("--prompt", default="", help="Optional prompt/context for reviewer")
@click.option("--provider", default="mock", help="Feedback provider to use: mock|gemini")
def submit_artifact(artifact_meta_path: str, prompt: str, provider: str):
    """Submit an artifact metadata JSON file for Gemini feedback."""
    import json
    repo_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    with open(artifact_meta_path, "r", encoding="utf-8") as f:
        meta = json.load(f)
    # provider and repo
    prov = _select_feedback_provider(provider)
    fb_repo = FileFeedbackRepository(repo_base)
    svc = FeedbackService(prov, fb_repo)
    saved = svc.submit_artifact(meta, prompt=prompt)
    click.echo(json.dumps({"saved_feedback": saved}))


@cli.command(name="get-feedback")
@click.argument("artifact_id")
def get_feedback(artifact_id: str):
    """Retrieve stored feedback for ARTIFACT_ID."""
    repo_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    fb_repo = FileFeedbackRepository(repo_base)
    # feedback retrieval does not need a live provider; use mock reviewer for metadata
    svc = FeedbackService(MockGeminiProvider(), fb_repo)
    fbs = svc.get_feedback(artifact_id)
    for fb in fbs:
        click.echo(f"- {fb.timestamp.isoformat()} by {fb.reviewer}: {fb.summary}")


@cli.command(name="list-test-artifacts")
@click.option("--query", default="multimodal samples")
@click.option("--limit", default=6)
def list_test_artifacts(query: str, limit: int):
    """Fetch deterministic multimodal test artifacts and show stored metadata paths."""
    base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    coll = TestArtifactCollector(base)
    saved = coll.fetch_samples(query=query, limit=limit)
    for p in saved:
        click.echo(p)


@cli.command(name="batch-research")
@click.argument("queries", nargs=-1, required=True)
@click.option("--topic", default="batch-research", help="Topic tag for all queries")
@click.option("--limit", default=2, help="Results per query")
@click.option("--provider", default="mock", help="Search provider: mock|openai")
def batch_research(queries, topic: str, limit: int, provider: str):
    """Research multiple QUERIES in batch and persist under TOPIC."""
    try:
        repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
        prov = _select_search_provider(provider)
        svc = ResearchService(repo, prov)
        stored_all = {}
        for q in queries:
            try:
                stored = svc.perform_research(q, topic=topic, limit=limit)
                stored_all[q] = {"status": "ok", "count": len(stored)}
            except Exception as e:
                stored_all[q] = {"status": "error", "message": str(e)}
        click.echo(json.dumps({"batch_results": stored_all}, indent=2))
    except Exception as e:
        click.echo(json.dumps({"status": "error", "message": str(e)}, indent=2), err=True)
        raise click.Abort()


# Visual capture commands
@cli.command(name="capture-page")
@click.argument("url")
@click.option("--topic", default="visual", help="Topic tag to store screenshots")
@click.option("--section", default="full", help="Section name, e.g., hero, nav, footer")
@click.option("--width", default=1280, help="Viewport width")
@click.option("--height", default=800, help="Viewport height")
@click.option("--iteration", default=0, help="Iteration number")
@click.option("--headless/--no-headless", default=True)
@click.option("--provider", default="mock", help="Feedback provider to use after capture: mock|gemini")
def capture_page(url: str, topic: str, section: str, width: int, height: int, iteration: int, headless: bool, provider: str):
    """Capture a full-page screenshot and optionally submit for feedback."""
    repo_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    repo = FileResearchRepository(repo_base)
    fb_repo = FileFeedbackRepository(repo_base)
    # lazy imports to avoid optional deps during tests
    from core.usecases_visual import ScreenshotService
    from adapters.visual.screenshot_provider import ScreenshotProvider

    ss_provider = ScreenshotProvider(headless=headless, base_dir=repo_base)
    fb_prov = _select_feedback_provider(provider)
    svc = ScreenshotService(repo, fb_repo, screenshot_provider=ss_provider, feedback_provider=fb_prov)
    art, path = svc.capture_page(url=url, topic=topic, section=section, viewport=(width, height), iteration=iteration, headless=headless)
    click.echo(json.dumps({"saved_artifact": path, "artifact_id": art.id}, indent=2))


@cli.command(name="capture-section")
@click.argument("url")
@click.option("--selector", required=True, help="CSS selector to capture")
@click.option("--topic", default="visual", help="Topic tag to store screenshots")
@click.option("--section", default="section", help="Section name")
@click.option("--width", default=1280, help="Viewport width")
@click.option("--height", default=800, help="Viewport height")
@click.option("--iteration", default=0, help="Iteration number")
@click.option("--headless/--no-headless", default=True)
@click.option("--provider", default="mock", help="Feedback provider to use after capture: mock|gemini")
def capture_section(url: str, selector: str, topic: str, section: str, width: int, height: int, iteration: int, headless: bool, provider: str):
    """Capture a DOM element identified by CSS selector."""
    repo_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    repo = FileResearchRepository(repo_base)
    fb_repo = FileFeedbackRepository(repo_base)
    from core.usecases_visual import ScreenshotService
    from adapters.visual.screenshot_provider import ScreenshotProvider

    ss_provider = ScreenshotProvider(headless=headless, base_dir=repo_base)
    fb_prov = _select_feedback_provider(provider)
    svc = ScreenshotService(repo, fb_repo, screenshot_provider=ss_provider, feedback_provider=fb_prov)
    art, path = svc.capture_element(url=url, topic=topic, selector=selector, section=section, viewport=(width, height), iteration=iteration)
    click.echo(json.dumps({"saved_artifact": path, "artifact_id": art.id}, indent=2))


@cli.command(name="review-screenshot")
@click.argument("artifact_id")
@click.option("--prompt", default="", help="Additional context for reviewer")
@click.option("--provider", default="mock", help="Feedback provider: mock|gemini")
def review_screenshot(artifact_id: str, prompt: str, provider: str):
    """Load an artifact by id and request structured feedback from reviewer."""
    repo_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    repo = FileResearchRepository(repo_base)
    fb_repo = FileFeedbackRepository(repo_base)
    fb_prov = _select_feedback_provider(provider)
    from core.usecases_visual import ScreenshotService

    svc = ScreenshotService(repo, fb_repo, screenshot_provider=None, feedback_provider=fb_prov)
    # find artifact
    matches = []
    for root, dirs, files in os.walk(repo_base):
        for fname in files:
            if fname.endswith('.md'):
                path = os.path.join(root, fname)
                art = repo._load_artifact(path)
                if art.id == artifact_id:
                    matches.append((art, path))
    if not matches:
        click.echo(json.dumps({"error": "artifact not found"}, indent=2))
        return
    art, path = matches[0]
    fb, fb_path = svc.request_feedback(art, prompt=prompt)
    click.echo(json.dumps({"feedback_path": fb_path, "summary": fb.summary}, indent=2))


@cli.command(name="compare-iterations")
@click.argument("artifact_prefix")
def compare_iterations(artifact_prefix: str):
    """Simple comparator listing artifacts that share a prefix (by id slug)."""
    repo_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    repo = FileResearchRepository(repo_base)
    found = []
    for root, dirs, files in os.walk(repo_base):
        for fname in files:
            if fname.endswith('.md') and fname.startswith(artifact_prefix):
                path = os.path.join(root, fname)
                a = repo._load_artifact(path)
                found.append({"id": a.id, "path": path, "timestamp": a.timestamp.isoformat()})
    click.echo(json.dumps({"results": found}, indent=2))


@cli.command(name="list-topics")
def list_topics():
    """List all research topics in the library."""
    repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
    research_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
    if not os.path.exists(research_base):
        click.echo(json.dumps({"topics": []}, indent=2))
        return
    topics = []
    for item in os.listdir(research_base):
        item_path = os.path.join(research_base, item)
        if os.path.isdir(item_path) and item not in ["test_artifacts", "feedback"]:
            # Count artifacts in topic
            artifacts = repo.list_by_topic(item)
            topics.append({"name": item, "artifact_count": len(artifacts)})
    click.echo(json.dumps({"topics": topics}, indent=2))


@cli.command(name="validate-library")
@click.option("--topic", default=None, help="Validate specific topic (optional)")
def validate_library(topic: str):
    """Validate research library quality: check artifact structure, metadata, and completeness."""
    try:
        repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
        research_base = os.path.abspath(os.path.join(os.path.dirname(__file__), "research"))
        
        if topic:
            artifacts = repo.list_by_topic(topic)
            topics_to_check = {topic: artifacts}
        else:
            topics_to_check = {}
            if os.path.exists(research_base):
                for item in os.listdir(research_base):
                    if item not in ["test_artifacts", "feedback"] and os.path.isdir(os.path.join(research_base, item)):
                        topics_to_check[item] = repo.list_by_topic(item)
        
        validation_results = {}
        for t, artifacts in topics_to_check.items():
            errors = []
            for art in artifacts:
                keys = ["id", "title", "source", "timestamp", "summary", "content", "confidence"]
                missing = [k for k in keys if not getattr(art, k, None)]
                if missing:
                    errors.append(f"{art.id}: missing {missing}")
            validation_results[t] = {"artifact_count": len(artifacts), "errors": errors}
        
        click.echo(json.dumps({"validation": validation_results, "status": "ok"}, indent=2))
    except Exception as e:
        click.echo(json.dumps({"status": "error", "message": str(e)}, indent=2), err=True)
        raise click.Abort()


@cli.command(name="export-artifacts")
@click.option("--topic", required=True, help="Topic to export")
@click.option("--format", type=click.Choice(["json", "csv"]), default="json", help="Export format")
def export_artifacts(topic: str, format: str):
    """Export research artifacts from TOPIC in specified format."""
    try:
        repo = FileResearchRepository(os.path.abspath(os.path.join(os.path.dirname(__file__), "research")))
        artifacts = repo.list_by_topic(topic)
        
        if format == "json":
            exported = []
            for art in artifacts:
                exported.append({
                    "id": art.id,
                    "title": art.title,
                    "source": art.source,
                    "timestamp": art.timestamp.isoformat() if hasattr(art.timestamp, 'isoformat') else str(art.timestamp),
                    "summary": art.summary,
                    "confidence": art.confidence,
                    "tags": art.tags
                })
            click.echo(json.dumps(exported, indent=2))
        elif format == "csv":
            import csv
            import io
            output = io.StringIO()
            writer = csv.DictWriter(output, fieldnames=["id", "title", "source", "timestamp", "confidence"])
            writer.writeheader()
            for art in artifacts:
                writer.writerow({
                    "id": art.id,
                    "title": art.title,
                    "source": art.source,
                    "timestamp": art.timestamp.isoformat() if hasattr(art.timestamp, 'isoformat') else str(art.timestamp),
                    "confidence": art.confidence
                })
            click.echo(output.getvalue())
    except Exception as e:
        click.echo(json.dumps({"status": "error", "message": str(e)}, indent=2), err=True)
        raise click.Abort()


if __name__ == "__main__":
    cli()
