# AGENTS.md — Universal Cross-Agent Authoring Protocol for `parchment-deck`

This repository is designed so **any coding agent or LLM** (Claude, Gemini, GPT/Codex, Cursor, Warp, etc.) produces consistent, publication-grade editorial slide decks across any technical, scientific, business, or policy domain.

## 1. Visual Grammar (Non-Negotiable)

- **Warm Parchment Editorial Aesthetic**: Warm paper canvas (`#faf9f5`), hairline rules (`#dedcd1`, 0.9 pt), dashed structural dividers, zero drop shadows, regular-weight serif titles centered over a short horizontal rule, monospace breadcrumb & page counter, segmented progress bar at top.
- **Semantic Color Roles — Never Decorative**:
  - `subject` (`#e08057` / `#d97757` / `#fadfce`): protagonist, proposed mechanism, new finding, highlighted result.
  - `baseline` (`#557795` / `#cbd9e5`): known baseline, standard approach, control group.
  - `context` (`#f0d174` / `#f8f0c9` / `#dedcd1`): supporting context, remainder, background categories.
  - `verified` (`#2f6857` / `#d5e3c2`): experimentally or empirically verified.
  - `in_progress` (`#85600f`): partial, under evaluation, pending.
  - **Solid vs. Dashed Outlines**: Solid outline = observed/measured/shipped; Dashed outline = proposed, inferred, missing, or unverified.
- **One Diagram Per Slide — Zero Bullet-Point Soup**:
  - Never create bullet-list slides. Every content slide must center on one visual artifact (architecture diagram, comparison strip, dot grid, funnel, evidence ladder, slope/line/scatter/heatmap/Venn chart, or framed empirical evidence) plus short labels and at most one serif `closing()` takeaway sentence.
  - Move all narrative explanation, caveats, and transitions into speaker notes (`s.set_speech(...)` or `copy["sXX.speech"]`).

## 2. Five-Stage Production Workflow

Always follow these five stages in order:

1. **Source & Data Lock**:
   - Record all primary sources in `sources/manifest.md`.
   - Put all quantitative metrics into `data/*.json`. Slide code must read numbers from `data/*.json` rather than hardcoding literals that can drift from the source.
2. **Storyboard & Archetype Selection (`outline.md`)**:
   - Before writing slide code, assign each slide: (a) one core claim, (b) one archetype from `parchment_deck.layouts`, (c) its visual evidence or chart from `parchment_deck.charts`, and (d) its asset source (see Section 3).
   - Prefer the 12 built-in archetypes in `parchment_deck.layouts` over raw coordinate math. Only draw custom primitives inside an allocated `Rect` slot (`SlotRenderer`).
3. **Build & Deterministic Lint Loop**:
   - Run `uv run pdeck build deck.py --strict-palette --sheet --json-report`.
   - Fix **every** reported error (`FONT_TOO_SMALL`, `TITLE_OVERFLOW`, `TEXT_OUT_OF_BOUNDS`, `TEXT_MAX_BOTTOM`, `TEXT_TEXT_OVERLAP`, `TEXT_GRAPHIC_OVERLAP`, `SVG_MISSING_LABELS`, `UNAPPROVED_COLOR`) and review all warnings (`WORD_BUDGET_EXCEEDED`, `MISSING_SPEECH`).
   - Never bypass the 16 pt body floor by marking body copy `meta=True`. Cut words or split the slide instead.
4. **Visual Inspection Gate (Contact Sheets)**:
   - Open the generated `dist/sheets/sheet-*.png` contact sheets with a multimodal vision tool.
   - Verify: generous breathing room, crisp visual hierarchy, aligned labels, no clipped icons, readable chart labels, and consistent tone across consecutive slides.
   - Inspect individual `dist/previews/slide-XX.png` for any dense diagram slide.
5. **Final Verification**:
   - Confirm `dist/*.pdf`, `dist/*.pptx` (with embedded fonts and speaker notes), and `dist/*.speech.md` are all up to date and pass `uv run pdeck check deck.py --strict-palette`.

## 3. Cross-Domain Asset Decision Tree

When building a deck in a domain without pre-existing brand artwork, follow this strict hierarchy:

1. **Cover & Chapter Art**: Use `assets.generate_plate(style, seed=..., size=720)` with `"contour"`, `"voronoi"`, `"interference"`, `"weave"`, or `"bauhaus"` — deterministic, zero licensing issues, exact palette match. Or use domain photography with attribution.
2. **Small Entity Icons (0.4"–1.6")**:
   - First check `parchment_deck.glyphs` (`person`, `team`, `doc`, `docs`, `database`, `terminal`, `magnifier`, `funnel`, `chip`, `server`, `shield`, `gate`, `brain`, `clock`, `gear`, `globe`, `battery`, `node_graph`, `scale_balance`, `rivals`, `waveform`, `agent_badge`, `trend_up`).
   - If you need a domain-specific icon (e.g., an organism silhouette or hardware component), import a permissive-license SVG (CC0/MIT) via `s.svg_figure(path, ..., normalize=True)` or `monochrome="grey"`. It automatically adopts the deck's `#4d4c48` hairline stroke and semantic colors as native editable PPTX shapes.
3. **Mechanism / System Diagrams**:
   - Compose inside a layout's `Rect` slot using `Slide` primitives + `glyphs` (stays 100% editable in PowerPoint).
   - For organic/complex shapes, author a minimal clean SVG (only basic geometric elements, `viewBox`, no unmapped text) and import it via `s.svg_figure(..., normalize=True, labels={...})`.
4. **Existing Paper / Whitepaper Figures**:
   - Run `assets.harmonize_raster(img, remove_bg=True)` (or `pdeck harmonize in.png out.png`) to recolor white-background technical diagrams into the parchment palette with transparent margins.
5. **Real Empirical Evidence (Photos, Screenshots, Measurements)**:
   - Never fabricate empirical images. Mount genuine figures with `assets.evidence_frame(s, img, slot, top_labels=..., left_marks=...)` and always populate `credit=...`.

## 4. Development Commands

```bash
uv sync
uv run pytest
uv run ruff check src tests examples
uv run pdeck build examples/distributed_systems/deck.py --strict-palette --sheet
uv run pdeck build examples/climate_grid/deck.py --strict-palette --sheet
```
