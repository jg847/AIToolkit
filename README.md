AIToolkit
========

Small, clean-architecture CLI toolkit enabling agentic research workflows.

Quickstart
---------

Install dependencies:

```bash
pip install -r requirements.txt
```

Example commands (from project root):

```bash
python cli.py research "climate policy impacts" --topic policy --limit 2
python cli.py list policy
python cli.py retrieve climate
python cli.py semantic-search "carbon tax"
python cli.py helpdoc
```

Feedback flow examples (using mock Gemini provider):

```bash
# collect test artifacts (writes metadata into research/test_artifacts)
python cli.py list-test-artifacts --limit 6

# submit a single artifact metadata file for feedback
python cli.py submit-artifact research/test_artifacts/163..._0_image.json --prompt "Provide feedback focusing on visual clarity"

# retrieve feedback
python cli.py get-feedback <artifact_id>
```

Design notes
------------

- Clear separation between `core` (entities, ports, usecases) and `adapters`.
- File-based repository stores artifacts as Markdown with YAML frontmatter.
- Search providers are swappable; a `MockSearchProvider` is used for onboarding.
