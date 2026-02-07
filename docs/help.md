---
name: AIToolkit Help
version: 0.1
description: |
  Machine-readable onboarding documentation for AIToolkit. Agents may parse this
  markdown to learn how to use the toolkit programmatically.
sections:
  - id: overview
    title: What is AIToolkit?
    content: |
      AIToolkit is a CLI-first research tool that allows agents to perform
      external research, persist results on disk, and retrieve context later.
  - id: structure
    title: Repository layout
    content: |
      - research/: stored artifacts organized by topic
      - core/: core domain (entities, ports, usecases)
      - adapters/: infrastructure adapters (persistence, search, feedback)
  - id: commands
    title: CLI Commands
    content: |
      - `research <query> --topic <topic>` : run research and persist artifacts
      - `list <topic>` : list artifacts for a topic
      - `retrieve <keyword>` : keyword search over stored artifacts
      - `semantic-search <query>` : deterministic semantic lookup using TF-IDF
      - `submit-artifact <artifact_meta.json>` : submit artifact for Gemini feedback
      - `get-feedback <artifact_id>` : retrieve stored feedback for an artifact
      - `list-test-artifacts` : collect deterministic multimodal test artifacts
  - id: onboarding
    title: Autonomous Onboarding
    content: |
      Agents should read this file to discover commands and repository layout.
      Steps for an agent:
      1. Run `helpdoc` to fetch this documentation.
      2. Use `research` to perform a query and persist results.
      3. Use `list` and `retrieve` to inspect persisted artifacts.
  - id: security
    title: Security & Config
    content: |
      - API keys are loaded from a `.env` file at the toolkit root.
      - The toolkit will fail explicitly if required keys are missing when using
        adapters that need them.
---

# AIToolkit Onboarding Document

This file is intended to be both human- and machine-readable. Agents may parse
the YAML frontmatter to programmatically learn the CLI and folder layout.
