# Screenshot and Visual Feedback Tool

> Part of AIToolkit: Autonomous multimodal research, capture, and analysis system

## Overview

The Screenshot and Visual Feedback Tool enables AI agents to autonomously:
1. **Capture** screenshots of websites at different viewports and granularity levels
2. **Analyze** screenshots using Gemini's multimodal feedback
3. **Store** artifacts with full metadata and versioning
4. **Iterate** and refine captures based on feedback

This tool integrates seamlessly with the AIToolkit's Clean Architecture and leverages existing:
- `FileResearchRepository` for persistent artifact storage
- `FileFeedbackRepository` for structured feedback tracking
- `GeminiProvider` (or mock) for multimodal analysis
- `cli.py` commands for scriptable, agent-friendly automation

---

## Features

### A. Capture Capabilities

**Viewport Modes:**
- Desktop (default 1280×800)
- Mobile (416×896, customizable)
- Custom dimensions via CLI options

**Capture Types:**
1. **Full-page** (`capture-page`) – entire scrollable page
2. **Element-level** (`capture-section`) – DOM element via CSS selector

**Deterministic Output:**
- Stable viewport dimensions
- Explicit metadata (URL, viewport, section, iteration)
- File naming: `{slug}-{section}-{iteration}-{timestamp}.png`

### B. Gemini Feedback Integration

**Input:**
- Screenshot image
- Artifact metadata (URL, section, viewport)
- Custom prompt for focused feedback

**Output:**
```json
{
  "summary": "Layout description and key findings",
  "details": "Detailed feedback on structure, hierarchy, components",
  "scores": {"clarity": 0.8, "structure": 0.75},
  "reviewer": "gemini",
  "timestamp": "2026-02-07T..."
}
```

**Storage:**
- Feedback saved alongside artifact metadata in `research/feedback/{artifact_id}/`
- YAML frontmatter + Markdown content for human readability
- Searchable and retrievable via `review-screenshot` command

### C. Iterative Workflow

```
1. Capture screenshot          capture-page --url https://... --section hero
2. Submit for feedback         review-screenshot --artifact-id ... --provider gemini
3. Inspect feedback            git show feedback/{artifact_id}/...
4. Refine (different viewport) capture-page --url https://... --height 896 --iteration 1
5. Compare iterations          compare-iterations {artifact_prefix}
```

---

## CLI Commands

### Capture

```bash
# Full-page screenshot
python cli.py capture-page https://www.njit.edu \
  --topic njit-visual \
  --section full \
  --width 1280 \
  --height 800

# Element-level screenshot (hero section)
python cli.py capture-section https://www.njit.edu \
  --selector "section.hero" \
  --topic njit-visual \
  --section hero

# Mobile viewport
python cli.py capture-page https://www.njit.edu \
  --width 416 \
  --height 896 \
  --iteration 0
```

### Feedback

```bash
# Request Gemini feedback for a screenshot artifact
python cli.py review-screenshot {artifact_id} \
  --provider gemini \
  --prompt "Focus on layout hierarchy and navigation structure"

# Retrieve stored feedback
python cli.py get-feedback {artifact_id}
```

### Comparison

```bash
# List all iterations of a captured page
python cli.py compare-iterations "www-njit-edu"
```

---

## Architecture

### File Structure

```
adapters/visual/
  camera.py                        # (optional) camera/screenshot orchestrator
  screenshot_provider.py           # Playwright-based capture (optional dependency)

core/
  usecases_visual.py              # ScreenshotService business logic

research/
  {topic}/
    {artifact_id}.md              # Artifact metadata + content ref
    images/{artifact_id}.png       # Captured screenshot
    feedback/
      {artifact_id}/
        {timestamp}_gemini_feedback.md  # Structured feedback
```

### Ports & Interfaces

- `ScreenshotProvider`: Playwright-based capture (adapter)
- `ScreenshotService`: Business logic orchestrating capture + feedback (core usecase)
- `ResearchRepository`: Artifact persistence (existing)
- `FeedbackRepository`: Feedback storage (existing)
- `FeedbackProvider`: Gemini multimodal feedback (existing)

### Dependencies

**Required (already in toolkit):**
- click, pyyaml, google-generativeai

**Optional (for visual capture):**
- playwright >= 1.35 (`pip install playwright && playwright install`)

---

## Usage Examples

### Example 1: Single Screenshot + Feedback

```bash
# 1. Capture desktop view
python cli.py capture-page https://www.njit.edu \
  --topic njit \
  --section homepage

# 2. Get feedback
python cli.py review-screenshot www-njit-edu-homepage-0-{TS} \
  --provider gemini \
  --prompt "Describe the layout hierarchy, navigation, hero section, and key content blocks"

# 3. Inspect feedback
ls research/feedback/www-njit-edu-homepage-0-{TS}/
cat "research/feedback/www-njit-edu-homepage-0-{TS}/{TS}_gemini_feedback.md"
```

### Example 2: Iterative Refinement

```bash
# Iteration 0: Desktop view
python cli.py capture-page https://www.njit.edu --iteration 0 --width 1280 --height 800
python cli.py review-screenshot {id-0} --provider gemini

# Iteration 1: Mobile view
python cli.py capture-page https://www.njit.edu --iteration 1 --width 416 --height 896
python cli.py review-screenshot {id-1} --provider gemini

# Iteration 2: Section focus (navigation)
python cli.py capture-section https://www.njit.edu --selector "nav" --iteration 2

# Compare all iterations
python cli.py compare-iterations www-njit-edu
```

### Example 3: Batch Capture (Agent-Driven)

```bash
#!/bin/bash
TOPIC="njit-full-audit"
URL="https://www.njit.edu"

# Capture key sections
for selector in "header" "nav.primary-nav" "section.hero" "div.content" "footer"; do
  python cli.py capture-section "$URL" \
    --selector "$selector" \
    --topic "$TOPIC" \
    --section "${selector/./}"
done

# Request feedback for all
python cli.py list-topics | jq '.topics[] | select(.name == "'$TOPIC'")'
# ... iterate artifacts and request feedback
```

---

## Gemini Feedback Prompt Examples

**Layout Analysis (general):**
```
"Analyze the visual layout of this screenshot. Describe:
1. Main sections and their arrangement (header, hero, content, footer)
2. Navigation structure and placement
3. Content hierarchy (largest elements, visual priority)
4. Color scheme and typography hints
5. Responsive considerations"
```

**Navigation Focus:**
```
"Evaluate the navigation design. Identify:
1. Navigation bar position and style
2. Menu items and structure (dropdown, horizontal, vertical)
3. Logo/branding placement
4. Search or utility options"
```

**Content Structure:**
```
"Map the content hierarchy:
1. Hero/banner section (purpose, CTA, imagery)
2. Main content blocks (titles, cards, lists)
3. Footer (links, copyright, contact info)
4. Call-to-action elements"
```

---

## Storage & Retrieval

All artifacts follow the toolkit's standard repository pattern:

**Artifact (Markdown with YAML frontmatter):**
```yaml
---
id: www-njit-edu-full-0-1707288300
title: Screenshot full @ https://www.njit.edu
source: https://www.njit.edu
timestamp: 2026-02-07T14:31:40.000000
confidence: null
tags: [njit-visual]
metadata:
  url: https://www.njit.edu
  viewport: (1280, 800)
  section: full
  iteration: 0
artifact_type: screenshot
---

# Screenshot full @ https://www.njit.edu

![screenshot](research/njit-visual/images/www-njit-edu-full-0-1707288300.png)

Captured metadata: {...}

## Full Content

[Image reference + metadata]
```

**Feedback (Markdown):**
```yaml
---
id: 550e8400-e29b-41d4-a716-446655440000
artifact_id: www-njit-edu-full-0-1707288300
timestamp: 2026-02-07T14:32:15.000000
reviewer: gemini
scores:
  clarity: 0.85
  structure: 0.80
metadata:
  provider_model: gemini-2.0-flash
---

# Summary

The NJIT homepage uses a standard university design with header, hero, and content sections...

# Details

Major layout sections identified:
- Header (logo, navigation)
- Hero (banner with imagery)
- Content blocks (news, programs, calls-to-action)
- Footer (links, contact)

Responsive considerations: Mobile viewport would benefit from hamburger nav...
```

---

## Integration with Existing Toolkit

1. **Research Library**: Screenshots stored as artifacts with full metadata
2. **CLI**: 5 new commands (`capture-page`, `capture-section`, `review-screenshot`, `compare-iterations`, `get-feedback`)
3. **Feedback Loop**: Uses existing `GeminiProvider` or `MockGeminiProvider`
4. **Validation**: `validate-library` checks screenshot artifacts
5. **Export**: `export-artifacts --topic njit-visual` includes screenshot metadata

---

## Constraints & Design Decisions

1. **Optional Dependency**: Playwright is optional; attempts to use it without installation provide actionable guidance
2. **No Hardcoding**: CSS selectors, URLs, and viewports are fully parameterized
3. **Deterministic Naming**: File names include URL slug, section, iteration, and timestamp for reproducibility
4. **Screen-Size Agnostic**: Viewports are user-configurable; captures work at any size
5. **Feedback Storage**: Leverages existing `FileFeedbackRepository`; feedback is queryable and versioned

---

## Future Enhancements

1. **Mobile Presets**: `capture-page --preset mobile` → 416×896
2. **Batch Selectors**: `capture-section --selectors header,nav,footer` (capture multiple)
3. **Visual Diff**: Compare screenshots across iterations (pixel-level or layout analysis)
4. **PDF Export**: Convert screenshots + feedback → PDF report
5. **Layout Tree Extraction**: OCR/parsing for structured accessibility tree
6. **Responsive Testing**: Auto-capture across multiple viewport sizes

---

## Troubleshooting

**Error: `No module named 'playwright'`**
```bash
pip install playwright
playwright install chromium
```

**Error: `Selector not found`**
- Verify CSS selector is valid: `python -c "from selenium import webdriver; ..."`
- Check if page fully loads: increase `--timeout` or reduce network constraints

**Error: `GEMINI_API_KEY required`**
- Set in `.env`: `GEMINI_API_KEY=AIza...`
- Or use `--provider mock` for offline testing

**Screenshots are blank/broken links**
- Ensure image paths in artifact content are relative to `research/` root
- Check that images directory exists: `research/{topic}/images/`

---

## Example: NJIT Homepage Reconstruction

**Objective**: Use captured screenshots + Gemini feedback to document NJIT homepage structure.

**Workflow**:
```bash
# Phase 1: Multi-viewport capture
python cli.py capture-page https://www.njit.edu --topic njit-auto --section full --width 1280 --height 800
python cli.py capture-page https://www.njit.edu --topic njit-auto --section full --width 416 --height 896 --iteration 1
python cli.py capture-page https://www.njit.edu --topic njit-auto --section full --width 768 --height 1024 --iteration 2

# Phase 2: Section capture
for sel in "header" "nav" "section.hero" "section.programs" "section.news" "footer"; do
  python cli.py capture-section https://www.njit.edu --selector "$sel" --section "${sel//./}"
done

# Phase 3: Feedback collection
python cli.py review-screenshot www-njit-edu-full-0-... --provider gemini --prompt "Describe the homepage layout and major sections"

# Phase 4: Reconstruct
# Use captured screenshots + feedback to create structured documentation
# Output: research/njit-auto/NJIT_HOMEPAGE_STRUCTURE.md
```

**Output**: Structured markdown documenting:
- Header/navigation layout
- Hero section design
- Content block organization
- Footer components
- Responsive breakpoints identified
- CSA structure for reconstruction

---

## References

- **Playwright Docs**: https://playwright.dev/python/
- **Gemini API**: https://ai.google.dev/api
- **AIToolkit Clean Architecture**: See `docs/AI_AGENT_AUTONOMY_GUIDE.md`
