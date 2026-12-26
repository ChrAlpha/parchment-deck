# Parchment Deck

An editorial warm-parchment slide engine and cross-agent authoring kit that renders **deterministic PDFs**, **native editable PowerPoint (`.pptx`) files with embedded open fonts**, **synchronized speaker scripts (`.speech.md`)**, and **visual QA contact sheets** from one Python source of truth.

Built so **different models, coding agents, and human authors** produce consistent, publication-grade technical and research presentations across any domain — without bullet-point walls, rasterized chart dumps, or broken fonts on another machine.

## Why Parchment Deck

- **Dual-Target Native Vector Engine**: Every primitive (`box`, `ellipse`, `outline`, `path`, `dots`, `line`, `arrow`, `text`, `picture`, `svg_figure`) emits simultaneously to Matplotlib (220 ppi PDF + PNG previews) and `python-pptx` native DrawingML shapes (`a:custGeom`, grouped shapes, connectors, text boxes). Every diagram remains editable in PowerPoint.
- **Cross-Machine Font Determinism**: Clears system fonts during render and bundles SIL OFL 1.1 fonts (`Newsreader`, `Inter Display`, `JetBrains Mono`, GB2312-subsetted `Noto Sans SC Deck` & `Noto Serif SC Deck`) wrapped into Embedded OpenType (`.fntdata`) parts directly inside the `.pptx`. Cmap-driven run routing prevents PowerPoint from silently pulling unembedded system fonts for symbols like `→` or `≈`.
- **Compile-Time Layout & Style Linting**: Catches `< 16 pt` body copy, title overflow, page-boundary violations, pairwise text-text collisions, text-vs-graphic collisions, unmapped SVG labels, off-palette hex codes, word-budget sprawl, and missing speaker notes — with machine-readable `--json-report` output for automated agent repair loops.
- **12 Composable Editorial Archetypes + 10 Native Vector Charts**: Eliminates fragile raw coordinate tuning by allocating clean `Rect` slots (`cover_split`, `section_opening`, `columns`, `split_compare`, `pipeline`, `funnel_flow`, `loop_architecture`, `quadrant_matrix`, `row_strip`, `evidence_ladder`, `timeline_track`, `closing_summary`) alongside native dual-target `charts` (`dot_grid`, `waffle_ratio`, `horizontal_bars`, `stacked_bar`, `slope_chart`, `line_chart`, `scatter_log`, `heatmap_matrix`, `proportional_venn`, `cluster_network`).
- **Cross-Domain Asset Pipeline**: Zero dependency on proprietary brand illustrations:
  - **Procedural Editorial Art (`assets.generate_plate`)**: 5 deterministic print-textured styles (`contour`, `voronoi`, `interference`, `weave`, `bauhaus`) generated in the exact parchment palette.
  - **Domain-Neutral Vector Glyphs (`glyphs`)**: 23 consistent hairline-outlined pictograms (`person`, `team`, `doc`, `docs`, `database`/`cylinder`, `terminal`, `magnifier`, `funnel`, `chip`, `server`, `shield`, `gate`, `brain`, `clock`, `gear`, `globe`, `battery`, `node_graph`, `scale_balance`, `rivals`, `waveform`, `agent_badge`, `trend_up`).
  - **SVG Style Normalizer (`s.svg_figure(..., normalize=True)`)**: Converts permissive-license external SVGs into native editable PPTX shapes harmonized to `#4d4c48` hairline strokes and semantic fills.
  - **Raster Figure Harmonizer (`assets.harmonize_raster` / `pdeck harmonize`)**: Recolors white-background technical diagrams into warm parchment tones and removes outer white margins.
  - **Empirical Evidence Framing (`assets.evidence_frame`)**: Mounts real screenshots, photos, and measurements with aligned lane/row annotations and attribution.

## Visual Grammar

| Semantic Role | Palette | Meaning |
| --- | --- | --- |
| `subject` | `#e08057` / `#d97757` / `#fadfce` | Protagonist, proposed mechanism, key finding |
| `baseline` | `#557795` / `#cbd9e5` | Known baseline, control, existing approach |
| `context` | `#f0d174` / `#f8f0c9` / `#dedcd1` | Secondary context, remaining categories |
| `verified` | `#2f6857` / `#d5e3c2` | Empirically confirmed or shipped |
| `in_progress` | `#85600f` | Under evaluation or partial |
| Solid vs. Dashed | `dashed=False` / `dashed=True` | Observed/measured vs. proposed/missing/inferred |

## Quick Start

Requires Python 3.11+ and [`uv`](https://docs.astral.sh/uv/) (managed via `.mise.toml` if you use `mise`).

```bash
uv sync

# Scaffold a new deck workspace (en or zh)
uv run pdeck init my-talk --lang en --title "My Research Talk"

# Build PDF, native editable PPTX, speaker script, previews, and QA contact sheets
uv run pdeck build my-talk/deck.py --strict-palette --sheet

# Run deterministic layout linting with JSON diagnostics
uv run pdeck check my-talk/deck.py --strict-palette --json
```

### Build the Two Cross-Domain Example Decks

```bash
# 1. Systems Engineering (Chinese, 9 slides)
uv run pdeck build examples/distributed_systems/deck.py --strict-palette --sheet

# 2. Grid-Scale Energy Storage Economics (English, 9 slides)
uv run pdeck build examples/climate_grid/deck.py --strict-palette --sheet
```

Both examples run completely offline with zero third-party copyrighted assets and exercise all 12 layout archetypes, all 10 chart primitives, all 5 procedural art styles, SVG style normalization, and raster figure harmonization.

## CLI Reference

| Command | Purpose |
| --- | --- |
| `pdeck init <dir> [--lang en\|zh]` | Scaffold a deck workspace (`sources/manifest.md`, `data/`, `outline.md`, `deck.py`) |
| `pdeck build <deck.py> [--sheet] [--strict-palette] [--json-report]` | Render `.pdf`, `.pptx`, `.speech.md`, `previews/`, and optional `sheets/` |
| `pdeck check <deck.py> [--strict-palette] [--json]` | Run layout, typography, overlap, and palette checks without saving artifacts |
| `pdeck sheet <previews_dir>` | Compose 3×3 contact sheets for visual inspection |
| `pdeck art <out.png> --style <style> --seed <seed>` | Generate a standalone procedural editorial art plate |
| `pdeck harmonize <in.png> <out.png>` | Recolor a white-background technical figure to the parchment palette |
| `pdeck fetch-fonts` | Re-download and rebuild the bundled SIL OFL 1.1 font files from upstream |

## Using with Coding Agents

This repository ships ready-to-load agent instructions in [AGENTS.md](AGENTS.md) and [SKILL.md](SKILL.md). Point Claude Code, Codex, Gemini, Cursor, or any MCP/CLI agent at `SKILL.md` so it follows the 5-stage workflow: **Source Lock → Archetype Storyboard → Strict Build & JSON Lint Loop → Contact Sheet Visual Inspection → Final Export**.

## Licenses

- **Code**: [MIT License](LICENSE)
- **Bundled Fonts** (`src/parchment_deck/fonts/`): SIL Open Font License 1.1 (Newsreader, Inter Display, JetBrains Mono, Noto Sans SC, Noto Serif SC — upstream license files included alongside each font, reproducible via `pdeck fetch-fonts`).
