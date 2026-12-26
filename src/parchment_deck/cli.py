"""Command-line interface for parchment-deck (`pdeck` / `parchment-deck`)."""
from __future__ import annotations

import argparse
import importlib.util
import json
import sys
import tempfile
from pathlib import Path

from parchment_deck.assets import generate_plate, harmonize_raster
from parchment_deck.engine import Deck
from parchment_deck.fonts.fetch import fetch_fonts
from parchment_deck.lint import DeckLintError
from parchment_deck.sheet import build_contact_sheets


def _load_deck(script_path: Path) -> Deck:
    path = script_path.resolve()
    if not path.exists():
        raise FileNotFoundError(f"Deck script not found: {path}")
    parent = str(path.parent)
    added = parent not in sys.path
    if added:
        sys.path.insert(0, parent)
    try:
        spec = importlib.util.spec_from_file_location("_pdeck_user_module", path)
        if spec is None or spec.loader is None:
            raise RuntimeError(f"Unable to import {path}")
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
    finally:
        if added and parent in sys.path:
            sys.path.remove(parent)

    if hasattr(mod, "build_deck") and callable(mod.build_deck):
        deck = mod.build_deck()
    elif hasattr(mod, "DECK"):
        deck = mod.DECK
    else:
        raise AttributeError(f"{path} must define a `build_deck() -> Deck` function or `DECK: Deck` variable.")
    if not isinstance(deck, Deck):
        raise TypeError(f"Expected Deck instance from {path}, got {type(deck).__name__}")
    return deck


def _cmd_init(args: argparse.Namespace) -> int:
    target = Path(args.directory).resolve()
    (target / "sources").mkdir(parents=True, exist_ok=True)
    (target / "data").mkdir(parents=True, exist_ok=True)
    lang = args.lang
    title = args.title or ("技术汇报示例" if lang == "zh" else "Editorial Technical Brief")
    title_lit = json.dumps(title, ensure_ascii=False)

    (target / "sources" / "manifest.md").write_text(
        "# Primary Source Manifest\n\n"
        "| ID | Source | URL / Citation | Verified |\n"
        "| --- | --- | --- | --- |\n"
        "| S1 | Primary dataset or paper | https://example.org/source | Yes |\n",
        encoding="utf-8",
    )
    (target / "data" / "metrics.json").write_text(
        '{\n  "baseline_score": 62,\n  "subject_score": 91,\n  "items": [\n    ["Baseline", 62, "baseline"],\n    ["Proposed", 91, "subject"]\n  ]\n}\n',
        encoding="utf-8",
    )
    (target / "outline.md").write_text(
        f"# {title}\n\n"
        "| Slide | Archetype | Core Claim | Visual Evidence |\n"
        "| --- | --- | --- | --- |\n"
        "| 01 | `cover_split` | Title & framing | Procedural editorial plate |\n"
        "| 02 | `split_compare` | Quantified comparison | Native horizontal bars + diagram |\n",
        encoding="utf-8",
    )

    if lang == "zh":
        deck_code = f'''"""由 `pdeck init` 生成的汇报脚手架。"""
from __future__ import annotations

import json
from pathlib import Path

from parchment_deck import Deck, Section, Slide, assets, charts, glyphs, layouts

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "data" / "metrics.json").read_text(encoding="utf-8"))


def s01_cover(s: Slide) -> None:
    plate = assets.generate_plate("contour", seed="cover", size=720)
    layouts.cover_split(
        s,
        name={title_lit},
        subtitle="以单一核心机制图与数据证据构建汇报",
        occasion="技术研讨 · 2026",
        art=plate,
        catalog=("EDITION I", "BRIEFING", "PARCHMENT DECK"),
        credit="封面图版：procedural contour plate",
    )
    s.set_speech("大家好，今天通过结构化证据与机制图介绍本次研究的核心进展。")


def s02_compare(s: Slide) -> None:
    layouts.split_compare(
        s,
        title="核心指标显著提升",
        lede="对比基线方案与新方案在同一评测集上的表现。",
        left_head="系统架构示意",
        right_head="实测得分对比",
        left=lambda sl, r: (
            glyphs.database(sl, r.x + 1.1, r.cy, 0.9, 1.0),
            sl.arrow(r.x + 1.75, r.cy, r.cx - 0.55, r.cy),
            glyphs.chip(sl, r.cx, r.cy, 0.96, fill="subject_pale"),
            sl.arrow(r.cx + 0.62, r.cy, r.right - 1.55, r.cy),
            glyphs.doc(sl, r.right - 1.35, r.cy - 0.45, 0.72, 0.90, fill="subject_pale"),
        ),
        right=lambda sl, r: charts.horizontal_bars(sl, r, DATA["items"], max_value=100, value_fmt="{{:.0f}}%"),
        takeaway="所有数字均直接来自 data/metrics.json，确保页面与底稿一致。",
        crumbs=("核心结果",),
    )
    s.set_speech("左侧展示数据流，右侧是来自 metrics.json 的实测分数，新方案将得分从 62% 提升至 91%。")


def build_deck() -> Deck:
    return Deck(
        [Section("概览", [s01_cover, s02_compare])],
        stem="deck.zh-CN",
        title={title_lit},
        brand="TECHNICAL BRIEF",
        lang="zh",
    )
'''
    else:
        deck_code = f'''"""Deck workspace scaffolded by `pdeck init`."""
from __future__ import annotations

import json
from pathlib import Path

from parchment_deck import Deck, Section, Slide, assets, charts, glyphs, layouts

HERE = Path(__file__).resolve().parent
DATA = json.loads((HERE / "data" / "metrics.json").read_text(encoding="utf-8"))


def s01_cover(s: Slide) -> None:
    plate = assets.generate_plate("contour", seed="cover", size=720)
    layouts.cover_split(
        s,
        name={title_lit},
        subtitle="One diagram per slide, backed by auditable primary data",
        occasion="Technical Review · 2026",
        art=plate,
        catalog=("EDITION I", "TECHNICAL BRIEF", "PARCHMENT DECK"),
        credit="Cover plate: procedural contour artwork",
    )
    s.set_speech("Welcome. This brief walks through the architecture and measured evidence behind our proposal.")


def s02_compare(s: Slide) -> None:
    layouts.split_compare(
        s,
        title="Measured improvement over baseline",
        lede="Direct comparison on the shared benchmark loaded from data/metrics.json.",
        left_head="Pipeline Overview",
        right_head="Benchmark Score",
        left=lambda sl, r: (
            glyphs.database(sl, r.x + 1.1, r.cy, 0.9, 1.0),
            sl.arrow(r.x + 1.75, r.cy, r.cx - 0.55, r.cy),
            glyphs.chip(sl, r.cx, r.cy, 0.96, fill="subject_pale"),
            sl.arrow(r.cx + 0.62, r.cy, r.right - 1.55, r.cy),
            glyphs.doc(sl, r.right - 1.35, r.cy - 0.45, 0.72, 0.90, fill="subject_pale"),
        ),
        right=lambda sl, r: charts.horizontal_bars(sl, r, DATA["items"], max_value=100, value_fmt="{{:.0f}}%"),
        takeaway="Every number is read directly from structured data files to eliminate transcription drift.",
        crumbs=("Results",),
    )
    s.set_speech("On the left is the core pipeline; on the right is the measured benchmark score, rising from 62 percent to 91 percent.")


def build_deck() -> Deck:
    return Deck(
        [Section("Overview", [s01_cover, s02_compare])],
        stem="deck.en",
        title={title_lit},
        brand="TECHNICAL BRIEF",
        lang="en",
    )
'''
    (target / "deck.py").write_text(deck_code, encoding="utf-8")
    print(f"Initialized parchment-deck workspace at {target}")
    return 0


def _cmd_build(args: argparse.Namespace) -> int:
    script = Path(args.script).resolve()
    out_dir = Path(args.out).resolve() if args.out else (script.parent / "dist")
    deck = _load_deck(script)
    deck.strict = not args.no_strict
    if args.strict_palette:
        deck.strict_palette = True
    try:
        result = deck.build(out_dir)
    except DeckLintError as exc:
        print(exc.report.to_json() if args.json_report else exc.report.format_text(), file=sys.stderr)
        return 1

    sheets = build_contact_sheets(result.preview_paths, out_dir / "sheets", cols=args.cols, rows=args.rows) if args.sheet else []
    if args.json_report:
        print(result.report.to_json())
    else:
        print(result.report.format_text())
        print(f"PDF:    {result.pdf_path}")
        print(f"PPTX:   {result.pptx_path}")
        print(f"Script: {result.speech_path}")
        if sheets:
            print(f"Sheets: {', '.join(str(p) for p in sheets)}")
    return 0


def _cmd_check(args: argparse.Namespace) -> int:
    script = Path(args.script).resolve()
    deck = _load_deck(script)
    deck.strict = False
    deck.do_embed_fonts = False
    if args.strict_palette:
        deck.strict_palette = True
    with tempfile.TemporaryDirectory() as tmp:
        result = deck.build(Path(tmp))
    print(result.report.to_json() if args.json else result.report.format_text())
    return 0 if result.report.ok else 1


def _cmd_sheet(args: argparse.Namespace) -> int:
    previews_dir = Path(args.previews).resolve()
    previews = sorted(previews_dir.glob("slide-*.png"))
    out_dir = Path(args.out).resolve() if args.out else previews_dir
    written = build_contact_sheets(previews, out_dir, cols=args.cols, rows=args.rows)
    for p in written:
        print(p)
    return 0 if written else 1


def _cmd_art(args: argparse.Namespace) -> int:
    img = generate_plate(args.style, seed=args.seed, size=args.size)
    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    print(f"Saved {args.style} plate to {out}")
    return 0


def _cmd_harmonize(args: argparse.Namespace) -> int:
    img = harmonize_raster(Path(args.input).resolve(), remove_bg=not args.keep_bg, bg_thresh=args.thresh)
    out = Path(args.output).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    img.save(out, optimize=True)
    print(f"Saved harmonized figure to {out}")
    return 0


def _cmd_fetch_fonts(_args: argparse.Namespace) -> int:
    files = fetch_fonts()
    print(f"Fetched {len(files)} bundled OFL font files.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="pdeck",
        description="Parchment Deck: editorial PDF + editable PPTX slide builder and linter.",
    )
    sub = parser.add_subparsers(dest="command", required=True)

    p_init = sub.add_parser("init", help="Scaffold a new deck workspace.")
    p_init.add_argument("directory", help="Target directory to create.")
    p_init.add_argument("--lang", choices=("en", "zh"), default="en", help="Deck language (en or zh).")
    p_init.add_argument("--title", default=None, help="Initial deck title.")
    p_init.set_defaults(func=_cmd_init)

    p_build = sub.add_parser("build", help="Render PDF, editable PPTX, speaker script, and previews.")
    p_build.add_argument("script", help="Path to deck.py defining `build_deck() -> Deck` or `DECK`.")
    p_build.add_argument("-o", "--out", default=None, help="Output directory (defaults to <script_dir>/dist).")
    p_build.add_argument("--no-strict", action="store_true", help="Write outputs even if lint errors occur.")
    p_build.add_argument("--strict-palette", action="store_true", help="Fail on hex colors outside the semantic palette.")
    p_build.add_argument("--json-report", action="store_true", help="Print lint diagnostics as JSON.")
    p_build.add_argument("--sheet", action="store_true", help="Also generate contact sheets for visual QA.")
    p_build.add_argument("--cols", type=int, default=3, help="Contact-sheet columns.")
    p_build.add_argument("--rows", type=int, default=3, help="Contact-sheet rows.")
    p_build.set_defaults(func=_cmd_build)

    p_check = sub.add_parser("check", help="Run deterministic layout and style linting without saving artifacts.")
    p_check.add_argument("script", help="Path to deck.py.")
    p_check.add_argument("--strict-palette", action="store_true", help="Treat unapproved hex colors as errors.")
    p_check.add_argument("--json", action="store_true", help="Emit JSON diagnostics for automated repair loops.")
    p_check.set_defaults(func=_cmd_check)

    p_sheet = sub.add_parser("sheet", help="Compose contact sheets from slide-*.png previews.")
    p_sheet.add_argument("previews", help="Directory containing slide-*.png files.")
    p_sheet.add_argument("-o", "--out", default=None, help="Output directory for sheet-*.png.")
    p_sheet.add_argument("--cols", type=int, default=3)
    p_sheet.add_argument("--rows", type=int, default=3)
    p_sheet.set_defaults(func=_cmd_sheet)

    p_art = sub.add_parser("art", help="Generate a procedural editorial cover or chapter plate.")
    p_art.add_argument("output", help="Output PNG path.")
    p_art.add_argument("--style", choices=("contour", "voronoi", "interference", "weave", "bauhaus"), default="voronoi")
    p_art.add_argument("--seed", default="editorial", help="Deterministic seed string.")
    p_art.add_argument("--size", type=int, default=720, help="Square pixel size.")
    p_art.set_defaults(func=_cmd_art)

    p_harm = sub.add_parser("harmonize", help="Recolor a white-background raster figure to the editorial palette.")
    p_harm.add_argument("input", help="Input image path.")
    p_harm.add_argument("output", help="Output PNG path.")
    p_harm.add_argument("--keep-bg", action="store_true", help="Keep opaque background instead of removing white margin.")
    p_harm.add_argument("--thresh", type=int, default=30, help="White margin flood-fill tolerance.")
    p_harm.set_defaults(func=_cmd_harmonize)

    p_fonts = sub.add_parser("fetch-fonts", help="Download and rebuild the bundled SIL OFL 1.1 font files.")
    p_fonts.set_defaults(func=_cmd_fetch_fonts)

    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return args.func(args)


if __name__ == "__main__":
    raise SystemExit(main())
