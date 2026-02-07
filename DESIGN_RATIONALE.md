# Design Rationale — AIToolkit

This document explains the key architectural decisions for AIToolkit and the
Gemini feedback extension. It focuses on Clean Architecture compliance,
separation of concerns, testability, and long-term maintainability.

Core principles
- Clean Architecture: the `aitoolkit/core` package contains entities, ports
  (protocols), and use-cases. No core code depends on frameworks, I/O, or
  external vendors.
- Ports & Adapters: external systems (OpenAI, Gemini, filesystem) live in
  `aitoolkit/adapters`. Adapters implement explicit port interfaces declared
  in `core/ports.py`.
- Dependency Rule: outer layers depend inward via interfaces. Use-case
  services accept provider and repository instances rather than constructing
  them, enabling testability and inversion of control.

Persistence & Formats
- All artifacts and feedback are persisted on disk as Markdown files with
  YAML frontmatter for human readability and machine parsing.
- Directory layout is deterministic: `research/<topic>/...` and
  `research/feedback/<artifact_id>/...` for feedback. Test artifacts live in
  `research/test_artifacts/`.

Determinism & Explainability
- Mock providers provide deterministic outputs for onboarding and tests.
- Semantic retrieval uses TF-IDF over summaries for reproducible, explainable
  ranking and a simple textual explanation of the match.

Security & Config
- API keys are loaded strictly from `.env`. Adapters that require keys raise
  explicit errors if missing. Secrets are never logged or committed (`.gitignore`).

Extensibility
- New providers must implement the Protocols in `core/ports.py` and can be
  swapped without changing business logic.
- The CLI is a thin adapter that composes services and adapters; it is
  intentionally minimal.

Testing
- Tests use pytest fixtures to monkeypatch adapters to temporary directories
  and use `Mock*` providers for deterministic behavior.

Rationale summary
- The design prioritizes clarity of dependencies, testability, and
  straightforward extensibility. Clean Architecture rules are followed by
  keeping business rules framework-agnostic and isolating external concerns
  in adapter modules.
