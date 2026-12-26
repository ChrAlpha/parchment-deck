---
name: parchment-deck
description: Create editorial warm-parchment slide decks (PDF + native editable PPTX with embedded fonts + synchronized speaker script) across any domain using parchment-deck archetypes, native vector charts, deterministic linting, and cross-domain asset harmonization.
---

# Parchment Deck Authoring Skill

Use this skill whenever asked to create, refactor, or audit a technical, research, product, or policy presentation in the `parchment-deck` editorial style.

## Core Principles

1. **One Diagram Per Slide**: Every content slide presents one visual mechanism, comparison, or data graphic — never bullet-point walls. Put narrative depth into `speech`.
2. **Semantic Colors Only**: Use `subject` (orange/clay) for the main subject or new finding, `baseline` (slate blue) for known baselines/controls, `context` (ochre/beige) for background, `verified` (green) for confirmed evidence, and `dashed=True` for proposed/missing/unverified claims.
3. **Hard Typography Floor**: Never set body text below `16 pt`. If text overflows or collides, shorten the label, move detail to speaker notes, or split into two slides.
4. **Single Source of Truth**: Load numbers from `data/*.json` and keep speaker notes in `s.set_speech(...)` / `copy` dicts so PDF, PPTX notes, and `.speech.md` never diverge.

## Step-by-Step Procedure

### Step 1 — Scaffold & Lock Primary Sources
- Run `uv run pdeck init <workspace> --lang zh|en --title "<Title>"` (or create a `deck.py` exporting `build_deck() -> Deck`).
- Populate `sources/manifest.md` and `data/*.json` before writing slides.

### Step 2 — Choose Layout Archetypes (No Raw Coordinate Sprawl)
Map every slide in `outline.md` to one of the 12 archetypes in `parchment_deck.layouts`:
- `cover_split` — Title cover with procedural or archival art plate
- `section_opening` — Chapter divider with circular art + Roman-numeral visual TOC
- `columns` — 2–5 dashed-divider comparison columns (with optional badges & closing rule)
- `split_compare` — Asymmetric left/right diagram + quantitative evidence split
- `pipeline` — 3–5 horizontal stages with arrows, optional verification gates, and bottom detail band
- `funnel_flow` — Multi-source inputs → tapered selection funnel → output + bottom tools strip
- `loop_architecture` — Top compositional equation + bottom iterative feedback loop
- `quadrant_matrix` — 2×2 semantic surface cards on bidirectional axes
- `row_strip` — 2–4 horizontal comparison rows (label | visual | takeaway)
- `evidence_ladder` — Solid achieved milestones vs. dashed unverified milestones per case
- `timeline_track` — Left feature panel + right milestone axis + bottom comparative tier bars
- `closing_summary` — 3-column synthesis mirroring the talk's opening questions

For quantitative slides, use native vector charts from `parchment_deck.charts` (`dot_grid`, `waffle_ratio`, `horizontal_bars`, `stacked_bar`, `slope_chart`, `line_chart`, `scatter_log`, `heatmap_matrix`, `proportional_venn`, `cluster_network`) inside allocated `Rect` slots.

### Step 3 — Handle Domain Assets Without Copyrighted Material
- **Cover & Chapter Plates**: `assets.generate_plate("contour" | "voronoi" | "interference" | "weave" | "bauhaus", seed=...)`.
- **Icons**: Prefer `parchment_deck.glyphs` first; import permissive-license SVGs with `s.svg_figure(..., normalize=True)` so strokes and colors harmonize automatically as editable PPTX shapes.
- **Third-Party White-Background Diagrams**: Harmonize via `assets.harmonize_raster(img, remove_bg=True)`.
- **Real Photos / Screenshots**: Mount with `assets.evidence_frame(...)` and always include `credit=...`.

### Step 4 — Deterministic Build & Lint Loop
```bash
uv run pdeck build deck.py --strict-palette --sheet --json-report
```
Iterate until `error_count == 0` and warnings (`WORD_BUDGET_EXCEEDED`, `MISSING_SPEECH`) are resolved.

### Step 5 — Visual QA on Contact Sheets
Inspect `dist/sheets/sheet-*.png` (and individual `dist/previews/slide-XX.png` for complex diagrams) to confirm:
- Balanced whitespace and visual rhythm across slides
- Crisp text hierarchy with zero clipping or crowding near diagram edges
- Every empirical claim matches `data/*.json` and `sources/manifest.md`
