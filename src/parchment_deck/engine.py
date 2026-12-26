"""Dual-target slide rendering engine: Matplotlib PDF/PNG + native editable PowerPoint PPTX.

Every drawing call emits onto both the Matplotlib figure (PDF and preview PNGs) and the
python-pptx slide (editable native DrawingML shapes, connectors, groups, and embedded-font
textboxes) in identical z-order.
"""
from __future__ import annotations

import io
import math
import re
from collections.abc import Callable, Sequence
from contextlib import contextmanager
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
from matplotlib.backends.backend_agg import RendererAgg
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.font_manager import FontProperties
from matplotlib.patches import Ellipse, FancyArrowPatch, FancyBboxPatch, PathPatch
from matplotlib.path import Path as Outline
from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.opc.constants import RELATIONSHIP_TYPE as RT
from pptx.opc.package import Part
from pptx.opc.packuri import PackURI
from pptx.oxml import parse_xml
from pptx.oxml.ns import nsdecls, qn
from pptx.util import Inches, Pt

from parchment_deck import eot
from parchment_deck.fonts import bundled_font_paths, ensure_fonts_registered, split_font_runs
from parchment_deck.lint import DeckLintError, LintReport, check_slide_geometry
from parchment_deck.svg import CIRCLE, SvgDocument, load_svg, normalize_item_colors, parse_svg_string
from parchment_deck.theme import (
    CONTENT_W,
    MARGIN_X,
    PARCHMENT,
    TOP,
    H,
    Theme,
    W,
)

MONO_ADVANCE = 0.6  # approximate advance width of a monospace glyph in em
_MEASURE = RendererAgg(10, 10, 72)
_CJK = "\u2e80-\u9fff\uf900-\ufaff\uff00-\uffef"
_TOKENS = re.compile(rf"[{_CJK}]|[^\s{_CJK}]+|\s+")
_NO_LINE_START = set("，。、；：？！）》」』】,.;:?!)%·”’")
_NO_LINE_END = set("（《「『【([“‘")
_A_NS = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main"'


def font_prop(
    size: float,
    bold: bool = False,
    face: str = "sans",
    italic: bool = False,
    theme: Theme = PARCHMENT,
) -> FontProperties:
    ensure_fonts_registered(theme.faces["sans"])
    return FontProperties(
        family=list(theme.faces[face]),
        size=size,
        weight="bold" if bold else "normal",
        style="italic" if italic else "normal",
    )


def text_width(
    value: str,
    size: float,
    bold: bool = False,
    face: str = "sans",
    track: float = 0.0,
    theme: Theme = PARCHMENT,
) -> float:
    if not value:
        return 0.0
    width = _MEASURE.get_text_width_height_descent(value, font_prop(size, bold, face, theme=theme), ismath=False)[0] / 72
    return width + track * size / 72 * max(len(value) - 1, 0)


def wrap(
    paragraph: str,
    size: float,
    bold: bool,
    width: float,
    face: str = "sans",
    track: float = 0.0,
    theme: Theme = PARCHMENT,
) -> list[str]:
    """Wrap CJK + Latin text without stranding punctuation or short orphan lines."""
    units: list[str] = []
    tokens = _TOKENS.findall(paragraph)
    i = 0
    while i < len(tokens):
        tok = tokens[i]
        if tok[-1] in _NO_LINE_END and i + 1 < len(tokens) and not tokens[i + 1].isspace():
            tok += tokens[i + 1]
            i += 1
        if units and tok[0] in _NO_LINE_START:
            units[-1] += tok
        else:
            units.append(tok)
        i += 1

    def measure(line: list[str]) -> float:
        return text_width("".join(line).strip(), size, bold, face, track, theme=theme)
    lines: list[list[str]] = [[]]
    for unit in units:
        if "".join(lines[-1]).strip() and not unit.isspace() and measure(lines[-1] + [unit]) > width:
            lines.append([unit])
        else:
            lines[-1].append(unit)
    while (
        len(lines) > 1
        and measure(lines[-1]) < width * 0.22
        and len(lines[-2]) > 3
        and measure(lines[-2][-1:] + lines[-1]) <= width
    ):
        lines[-1].insert(0, lines[-2].pop())
    return ["".join(line).strip() for line in lines]


def spoken_units(text: str) -> int:
    """Count Chinese characters plus Latin words/numbers."""
    return len(re.findall(r"[\u4e00-\u9fff]|[A-Za-z0-9]+(?:[-'][A-Za-z0-9]+)*", text))


def _rgb(hex_color: str) -> RGBColor:
    return RGBColor.from_string(hex_color.removeprefix("#"))


def polar(cx: float, cy: float, r: float, angle: float) -> tuple[float, float]:
    return cx + r * math.cos(angle), cy + r * math.sin(angle)


@dataclass
class Label:
    """Replacement label for an imported SVG figure."""

    text: str
    dx: float = 0.0
    dy: float = 0.0
    align: str | None = None
    color: str | None = None
    size: float | None = None
    bold: bool = False


@dataclass(frozen=True)
class Placed:
    """Coordinate mapper for an imported SVG figure."""

    x: float
    y: float
    k: float
    crop: tuple[float, float, float, float]

    def at(self, px: float, py: float) -> tuple[float, float]:
        return self.x + (px - self.crop[0]) * self.k, self.y + (py - self.crop[1]) * self.k

    @property
    def bottom(self) -> float:
        return self.at(0.0, self.crop[3])[1]


@dataclass
class Section:
    """A logical talk section sharing one segment of the top progress bar."""

    name: str
    slides: list[Callable[[Slide], None]]
    copy: dict[str, Any] = field(default_factory=dict)


@dataclass(frozen=True)
class BuildResult:
    pdf_path: Path
    pptx_path: Path
    speech_path: Path
    preview_paths: list[Path]
    report: LintReport


class Deck:
    """Top-level presentation builder emitting PDF, editable PPTX, script, previews, and lint report."""

    def __init__(
        self,
        sections: Sequence[Section],
        stem: str,
        *,
        title: str | None = None,
        brand: str = "PARCHMENT DECK",
        lang: str = "en",
        theme: Theme = PARCHMENT,
        strict: bool = True,
        strict_palette: bool = False,
        preview_dpi: int = 100,
        pdf_dpi: int = 220,
        embed_fonts: bool = True,
    ):
        ensure_fonts_registered(theme.faces["sans"])
        self.sections = list(sections)
        self.stem = stem
        self.title = title or stem
        self.brand = brand
        self.lang = lang
        self.theme = theme
        self.strict = strict
        self.strict_palette = strict_palette
        self.preview_dpi = preview_dpi
        self.pdf_dpi = pdf_dpi
        self.do_embed_fonts = embed_fonts
        self.total = sum(len(sec.slides) for sec in self.sections)
        self.prs = Presentation()
        self.prs.slide_width = Inches(W)
        self.prs.slide_height = Inches(H)
        self.spoken: list[tuple[Section, int, str, str]] = []
        self.report = LintReport()

    def build(self, out_dir: Path, *, preview_dir: Path | None = None) -> BuildResult:
        out_dir = Path(out_dir)
        out_dir.mkdir(parents=True, exist_ok=True)
        previews = preview_dir or (out_dir / "previews")
        previews.mkdir(parents=True, exist_ok=True)

        pdf_path = out_dir / f"{self.stem}.pdf"
        tmp_pdf = out_dir / f".tmp.{self.stem}.pdf"
        pptx_path = out_dir / f"{self.stem}.pptx"
        speech_path = out_dir / f"{self.stem}.speech.md"
        preview_paths: list[Path] = []

        number = 0
        try:
            with PdfPages(tmp_pdf, metadata={"CreationDate": None}) as pdf:
                for index, section in enumerate(self.sections):
                    for draw in section.slides:
                        number += 1
                        key = draw.__name__.split("_")[0]
                        slide = Slide(self, index, number, key)
                        draw(slide)
                        preview_paths.append(slide.finish(pdf, previews))

            if self.strict and not self.report.ok:
                raise DeckLintError(self.report)

            tmp_pdf.replace(pdf_path)
        finally:
            if tmp_pdf.exists():
                tmp_pdf.unlink()

        if self.do_embed_fonts:
            self.embed_fonts()
        self.prs.save(pptx_path)
        speech_path.write_text(self.script(), encoding="utf-8")
        return BuildResult(
            pdf_path=pdf_path,
            pptx_path=pptx_path,
            speech_path=speech_path,
            preview_paths=preview_paths,
            report=self.report,
        )

    def embed_fonts(self) -> None:
        """Embed the bundled TrueType fonts as EOT parts inside the PPTX package."""
        part = self.prs.part
        families: dict[str, dict[str, str]] = {}
        for idx, path in enumerate(bundled_font_paths(), 1):
            family, style, data = eot.wrap(path)
            font_part = Part(PackURI(f"/ppt/fonts/font{idx}.fntdata"), "application/x-fontdata", part.package, data)
            families.setdefault(family, {})[style] = part.relate_to(font_part, RT.FONT)

        fonts_xml = "".join(
            f'<p:embeddedFont><p:font typeface="{family}"/>'
            + "".join(
                f'<p:{style} r:id="{styles[style]}"/>'
                for style in ("regular", "bold", "italic")
                if style in styles
            )
            + "</p:embeddedFont>"
            for family, styles in families.items()
        )
        root = self.prs.element
        existing = root.find(qn("p:embeddedFontLst"))
        if existing is not None:
            root.remove(existing)
        root.find(qn("p:notesSz")).addnext(parse_xml(f"<p:embeddedFontLst {nsdecls('p', 'r')}>{fonts_xml}</p:embeddedFontLst>"))
        root.set("embedTrueTypeFonts", "1")
        root.attrib.pop("saveSubsetFonts", None)

    def script(self) -> str:
        """Generate Markdown speaker notes synchronized with PPTX notes and estimated pacing."""
        fast, slow = (250, 220) if self.lang.startswith("zh") else (150, 130)
        blocks: list[str] = []
        current_sec: Section | None = None
        for sec, number, slide_title, speech in self.spoken:
            if sec is not current_sec:
                current_sec = sec
                sec_units = sum(spoken_units(t) for other, _, _, t in self.spoken if other is sec)
                lo, hi = max(1, round(sec_units / fast)), max(1, round(sec_units / slow))
                if self.lang.startswith("zh"):
                    blocks.append(f"## {sec.name}（{len(sec.slides)} 页，约 {lo}–{hi} 分钟）")
                else:
                    blocks.append(f"## {sec.name} ({len(sec.slides)} slides, ~{lo}–{hi} min)")
            blocks.append(f"### {number:02d} | {slide_title}\n\n{speech}")

        total_units = sum(spoken_units(t) for *_, t in self.spoken)
        lo, hi = max(1, round(total_units / fast)), max(1, round(total_units / slow))
        if self.lang.startswith("zh"):
            head = f"# {self.title} 逐字稿\n\n共 {self.total} 页，约 {total_units:,} 字，按每分钟 {slow}–{fast} 字约 {lo}–{hi} 分钟。与 PPTX 演讲者备注一致。"
        else:
            head = f"# {self.title} — Speaker Script\n\n{self.total} slides, ~{total_units:,} words (~{lo}–{hi} min at {slow}–{fast} wpm). Synchronized with PPTX speaker notes."
        return "\n\n".join([head, *blocks]) + "\n"


class Slide:
    """Single slide canvas synchronized between Matplotlib and python-pptx."""

    def __init__(self, deck: Deck, section_index: int, number: int, key: str):
        self.deck = deck
        self.theme = deck.theme
        self.index = section_index
        self.number = number
        self.key = key
        self.section = deck.sections[section_index]
        self.copy: dict[str, Any] = {
            k.partition(".")[2]: v for k, v in self.section.copy.items() if k.startswith(f"{key}.")
        }
        self._title_text: str = str(self.copy.get("title", f"Slide {number}"))
        self._speech_text: str = str(self.copy.get("speech", ""))

        self.slide = deck.prs.slides.add_slide(deck.prs.slide_layouts[6])
        self.shapes = self.slide.shapes
        self.slide.background.fill.solid()
        self.slide.background.fill.fore_color.rgb = _rgb(self.theme.bg)
        self.fig = plt.figure(figsize=(W, H), facecolor=self.theme.bg)
        self.level = 0
        self.lines: list[tuple[float, float, float, float, str, bool]] = []
        self.graphics: list[tuple[float, float, float, float, str]] = []
        self.body_units: int = 0
        self._allow_interpolated: bool = False
        self._progress()

    @contextmanager
    def allow_interpolated_colors(self):
        """Temporarily allow theme-interpolated sequential ramp colors (e.g. heatmap cells)."""
        prev = self._allow_interpolated
        self._allow_interpolated = True
        try:
            yield
        finally:
            self._allow_interpolated = prev

    # -------------------------------------------------------------- Metadata & notes
    def set_speech(self, text: str) -> None:
        self._speech_text = text

    def set_title(self, text: str) -> None:
        self._title_text = text

    def _resolve(self, color: str) -> str:
        resolved, approved = self.theme.resolve(color)
        if not approved and resolved != "none" and not self._allow_interpolated:
            self.deck.report.add(
                self.number,
                "UNAPPROVED_COLOR",
                "error" if self.deck.strict_palette else "warning",
                f"Color {color!r} is outside the active {self.theme.name!r} semantic palette",
            )
        return resolved

    # -------------------------------------------------------------- Page chrome
    def _progress(self) -> None:
        x, gap = 0.0, 0.06
        total_w = W - gap * max(len(self.deck.sections) - 1, 0)
        first = 1
        for sec in self.deck.sections:
            n = max(len(sec.slides), 1)
            seg_w = total_w * len(sec.slides) / max(self.deck.total, 1)
            done = min(max(self.number - first + 1, 0), n) / n
            if done < 1:
                self.box(x, 0.0, seg_w, 0.09, fill=self.theme.border, edge="none", radius=0.0)
            if done > 0:
                self.box(x, 0.0, seg_w * done, 0.09, fill=self.theme.clay, edge="none", radius=0.0)
            x += seg_w + gap
            first += len(sec.slides)

    def frame(
        self,
        title: str | bool = True,
        *,
        lede: str | None = None,
        crumbs: Sequence[str] | None = None,
        page: str | None = None,
        credit: str | None = None,
    ) -> None:
        """Render top breadcrumb bar, page number, hairlines, optional title + rule + lede, and footer."""
        t = self.theme
        crumb_list = list(crumbs) if crumbs is not None else list(self.copy.get("crumbs", (self.section.name,)))
        x = 0.42
        for i, crumb in enumerate([self.deck.brand, *crumb_list]):
            if i == 1:
                self.line(x, 0.20, x, 0.43, t.border_strong, 1.0, dashed=True)
                x += 0.18
            elif i > 1:
                self.path([(x, 0.265), (x + 0.07, 0.315), (x, 0.365)], fill=t.ink2)
                x += 0.23
            self.text(x, 0.225, 6.5, str(crumb), 11.0, t.ink, face="mono", lead=1.2, meta=True)
            x += sum(MONO_ADVANCE if ord(c) < 256 else 1.0 for c in str(crumb)) * 11.0 / 72 + 0.16

        self.text(
            W - 1.92,
            0.225,
            1.5,
            f"{self.number:02d} / {self.deck.total}",
            11.0,
            t.ink,
            face="mono",
            align="right",
            lead=1.2,
            meta=True,
        )
        self.hline(0.0, 0.54, W, t.border_strong)
        self.hline(0.0, 8.50, W, t.border_strong)

        footer_page = page if page is not None else self.copy.get("page")
        footer_credit = credit if credit is not None else self.copy.get("credit")
        if footer_page:
            self.text(0.42, 8.65, 11.0, str(footer_page), 11.0, t.muted, face="mono", align="left", lead=1.2, meta=True)
        if footer_credit:
            self.text(W - 0.42 - 11.0, 8.65, 11.0, str(footer_credit), 11.0, t.muted, face="sans", align="right", lead=1.2, meta=True)

        if title:
            title_str = title if isinstance(title, str) else str(self.copy.get("title", ""))
            self._title_text = title_str
            self.text(MARGIN_X, 0.74, CONTENT_W, title_str, 29.0, t.ink, face="serif", align="center", lead=1.2)
            tw = text_width(title_str, 29.0, face="serif", theme=t)
            if tw >= CONTENT_W:
                self.deck.report.add(
                    self.number,
                    "TITLE_OVERFLOW",
                    "error",
                    f"Title width {tw:.2f}\" exceeds content width {CONTENT_W:.2f}\": {title_str!r}",
                )
            self.line(W / 2 - 1.05, 1.35, W / 2 + 1.05, 1.35, t.ink, 1.0)
            lede_str = lede if lede is not None else self.copy.get("lede")
            if lede_str:
                self.text(
                    MARGIN_X,
                    1.46,
                    CONTENT_W,
                    str(lede_str),
                    17.0,
                    t.ink2,
                    face="serif",
                    align="center",
                    lead=1.2,
                    max_bottom=TOP,
                )

    # -------------------------------------------------------------- Drawing primitives
    def _add(self, artist) -> None:
        self.level += 1
        artist.set_zorder(self.level)
        self.fig.add_artist(artist)

    def _paint(self, sh, fill: str, edge: str, lw: float, dashed: bool, round_cap: bool = False) -> None:
        if fill == "none":
            sh.fill.background()
        else:
            sh.fill.solid()
            sh.fill.fore_color.rgb = _rgb(fill)
        if edge == "none":
            sh.line.fill.background()
        else:
            self._stroke(sh.line, edge, lw, dashed)
            if round_cap:
                sh.line._ln.set("cap", "rnd")
        self._plain(sh)

    @staticmethod
    def _stroke(line, color: str, lw: float, dashed: bool) -> None:
        line.color.rgb = _rgb(color)
        line.width = Pt(lw)
        if dashed:
            line.dash_style = MSO_LINE.DASH

    @staticmethod
    def _plain(sh) -> None:
        style = sh._element.find(qn("p:style"))
        if style is not None:
            sh._element.remove(style)

    def _look(self, fill: str, edge: str, lw: float, dashed: bool) -> dict[str, Any]:
        return {
            "transform": self.fig.dpi_scale_trans,
            "fc": fill,
            "ec": edge,
            "linewidth": lw if edge != "none" else 0.0,
            "linestyle": (0, (4.0, 3.0)) if dashed else "-",
        }

    def box(
        self,
        x: float,
        y: float,
        w: float,
        h: float,
        fill: str = "none",
        edge: str = "border",
        radius: float = 0.03,
        lw: float = 0.9,
        dashed: bool = False,
        *,
        container: bool = True,
        label: str = "box",
    ) -> None:
        f_col, e_col = self._resolve(fill), self._resolve(edge)
        self._add(
            FancyBboxPatch(
                (x, H - y - h),
                w,
                h,
                boxstyle=f"round,pad=0,rounding_size={radius}" if radius else "square,pad=0",
                **self._look(f_col, e_col, lw, dashed),
            )
        )
        sh = self.shapes.add_shape(
            MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
            Inches(x),
            Inches(y),
            Inches(w),
            Inches(h),
        )
        if radius and min(w, h) > 0:
            sh.adjustments[0] = min(radius / min(w, h), 0.5)
        self._paint(sh, f_col, e_col, lw, dashed)
        if not container:
            self.graphics.append((x, y, x + w, y + h, label))

    def ellipse(
        self,
        cx: float,
        cy: float,
        w: float,
        h: float,
        fill: str = "none",
        edge: str = "none",
        lw: float = 1.2,
        dashed: bool = False,
        *,
        container: bool = True,
        label: str = "ellipse",
    ) -> None:
        f_col, e_col = self._resolve(fill), self._resolve(edge)
        self._add(Ellipse((cx, H - cy), w, h, **self._look(f_col, e_col, lw, dashed)))
        sh = self.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - w / 2), Inches(cy - h / 2), Inches(w), Inches(h))
        self._paint(sh, f_col, e_col, lw, dashed)
        if not container:
            self.graphics.append((cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2, label))

    def outline(
        self,
        commands: Sequence,
        fill: str = "none",
        edge: str = "none",
        lw: float = 1.2,
        dashed: bool = False,
        round_cap: bool = False,
    ) -> None:
        """Render move/line/curve/close path commands as one native shape on PDF and PPTX."""
        f_col, e_col = self._resolve(fill), self._resolve(edge)
        codes = {"M": Outline.MOVETO, "L": Outline.LINETO, "C": Outline.CURVE4, "Z": Outline.CLOSEPOLY}
        vertices, kinds = [], []
        for op, *pts in commands:
            vertices += [(px, H - py) for px, py in pts] or [(0.0, 0.0)]
            kinds += [codes[op]] * max(len(pts), 1)
        if not vertices:
            return
        self._add(
            PathPatch(
                Outline(vertices, kinds),
                joinstyle="round",
                capstyle="round" if round_cap else "butt",
                **self._look(f_col, e_col, lw, dashed),
            )
        )
        points = [p for _, *pts in commands for p in pts]
        if not points:
            return
        x0, y0 = min(p[0] for p in points), min(p[1] for p in points)
        w, h = max(p[0] for p in points) - x0, max(p[1] for p in points) - y0
        sh = self.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x0), Inches(y0), Inches(max(w, 1e-4)), Inches(max(h, 1e-4)))
        tags = {"M": "moveTo", "L": "lnTo", "C": "cubicBezTo", "Z": "close"}
        body = "".join(
            f"<a:{tags[op]}>"
            + "".join(f'<a:pt x="{int(Inches(px - x0))}" y="{int(Inches(py - y0))}"/>' for px, py in pts)
            + f"</a:{tags[op]}>"
            for op, *pts in commands
        )
        geometry = parse_xml(
            f'<a:custGeom {_A_NS}><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/><a:rect l="0" t="0" r="r" b="b"/><a:pathLst>'
            f'<a:path w="{max(int(Inches(w)), 1)}" h="{max(int(Inches(h)), 1)}">{body}</a:path></a:pathLst></a:custGeom>'
        )
        preset = sh._element.spPr.find(qn("a:prstGeom"))
        preset.addprevious(geometry)
        preset.getparent().remove(preset)
        self._paint(sh, f_col, e_col, lw, dashed, round_cap)

    def path(
        self,
        points: Sequence[tuple[float, float]],
        fill: str = "none",
        edge: str = "none",
        lw: float = 1.2,
        closed: bool = True,
        dashed: bool = False,
        round_cap: bool = False,
    ) -> None:
        if not points:
            return
        cmds = [("M" if i == 0 else "L", p) for i, p in enumerate(points)] + ([("Z",)] if closed else [])
        self.outline(cmds, fill, edge, lw, dashed, round_cap)

    def dots(
        self,
        centres: Sequence[tuple[float, float]],
        d: float,
        fill: str,
        edge: str = "none",
        lw: float = 0.8,
    ) -> None:
        """Render equal circles as a single grouped compound path."""
        if not centres:
            return
        r, k = d / 2, d / 2 * CIRCLE
        parts = []
        for x, y in centres:
            parts += [
                ("M", (x + r, y)),
                ("C", (x + r, y + k), (x + k, y + r), (x, y + r)),
                ("C", (x - k, y + r), (x - r, y + k), (x - r, y)),
                ("C", (x - r, y - k), (x - k, y - r), (x, y - r)),
                ("C", (x + k, y - r), (x + r, y - k), (x + r, y)),
                ("Z",),
            ]
        self.outline(parts, fill, edge, lw)

    def line(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str = "border_strong",
        lw: float = 0.9,
        dashed: bool = False,
    ) -> None:
        col = self._resolve(color)
        self._add(PathPatch(Outline([(x1, H - y1), (x2, H - y2)]), **self._look("none", col, lw, dashed)))
        self._connector(x1, y1, x2, y2, col, lw, dashed)

    def hline(self, x: float, y: float, w: float, color: str = "border_strong", lw: float = 0.9, dashed: bool = False) -> None:
        self.line(x, y, x + w, y, color, lw, dashed)

    def vline(self, x: float, y: float, h: float, color: str = "border_strong", lw: float = 0.9, dashed: bool = False) -> None:
        self.line(x, y, x, y + h, color, lw, dashed)

    def arrow(
        self,
        x1: float,
        y1: float,
        x2: float,
        y2: float,
        color: str = "drawn",
        lw: float = 1.5,
        dashed: bool = False,
    ) -> None:
        col = self._resolve(color)
        self._add(
            FancyArrowPatch(
                (x1, H - y1),
                (x2, H - y2),
                arrowstyle="-|>",
                mutation_scale=9 + 3 * lw,
                shrinkA=0,
                shrinkB=0,
                **{**self._look(col, col, lw, dashed), "linestyle": "--" if dashed else "-"},
            )
        )
        ln = self._connector(x1, y1, x2, y2, col, lw, dashed).line._get_or_add_ln()
        ln.append(parse_xml(f'<a:tailEnd {_A_NS} type="triangle"/>'))

    def _connector(self, x1: float, y1: float, x2: float, y2: float, color: str, lw: float, dashed: bool):
        sh = self.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
        self._stroke(sh.line, color, lw, dashed)
        self._plain(sh)
        return sh

    @contextmanager
    def group(self):
        """Shapes emitted inside this context become one PowerPoint group."""
        outer = self.shapes
        grp = outer.add_group_shape()
        self.shapes = grp.shapes
        try:
            yield
        finally:
            grp._element.recalculate_extents()
            self.shapes = outer

    # -------------------------------------------------------------- Text
    def text(
        self,
        x: float,
        y: float,
        w: float,
        value: str,
        size: float = 16.5,
        color: str = "ink",
        bold: bool = False,
        face: str = "sans",
        align: str = "left",
        lead: float = 1.32,
        italic: bool = False,
        track: float = 0.0,
        meta: bool = False,
        max_bottom: float | None = None,
    ) -> float:
        """Render wrapped text at (x, y) within width `w`; returns bottom y in inches."""
        col = self._resolve(color)
        if not meta and size < self.theme.body_font_floor:
            self.deck.report.add(
                self.number,
                "FONT_TOO_SMALL",
                "error",
                f"{size:.1f} pt is below the {self.theme.body_font_floor:.1f} pt body floor: {value[:28]!r}",
                bbox=(x, y, x + w, y + size / 72),
            )

        if not meta:
            self.body_units += spoken_units(value)

        step = size * lead / 72
        paragraphs = [wrap(p, size, bold, w, face, track, theme=self.theme) if p else [""] for p in value.split("\n")]
        cursor = y
        for line in (ln for lines in paragraphs for ln in lines):
            line_w = text_width(line, size, bold, face, track, theme=self.theme) if line else 0.0
            left = {"left": x, "center": x + (w - line_w) / 2, "right": x + w - line_w}[align]
            self._set_line(left, cursor + 0.92 * size / 72, line, size, col, bold, face, italic, track)
            if line:
                self.lines.append((left, cursor + 0.10 * size / 72, left + line_w, cursor + 1.0 * size / 72, line, meta))
            cursor += step

        if max_bottom is not None and cursor > max_bottom + 0.02:
            self.deck.report.add(
                self.number,
                "TEXT_MAX_BOTTOM",
                "error",
                f"Text bottom {cursor:.2f}\" exceeds max_bottom {max_bottom:.2f}\": {value[:30]!r}",
                bbox=(x, y, x + w, cursor),
            )

        offset = 0.96 * size - 0.80 * size * lead
        frame = self.shapes.add_textbox(Inches(x), Inches(y + offset / 72), Inches(w), Inches(max(cursor - y, 0.05))).text_frame
        frame.word_wrap = False
        frame.vertical_anchor = MSO_ANCHOR.TOP
        frame.margin_left = frame.margin_right = frame.margin_top = frame.margin_bottom = 0
        latin, cjk = self.theme.faces[face]
        for i, lines in enumerate(paragraphs):
            p = frame.paragraphs[0] if i == 0 else frame.add_paragraph()
            p.alignment = {"left": PP_ALIGN.LEFT, "center": PP_ALIGN.CENTER, "right": PP_ALIGN.RIGHT}[align]
            p.line_spacing = Pt(size * lead)
            for j, line in enumerate(lines):
                if j:
                    p.add_line_break()
                for part, font_name in split_font_runs(line, latin, cjk):
                    run = p.add_run()
                    run.text = part
                    run.font.size = Pt(size)
                    run.font.bold = bold
                    run.font.italic = italic
                    run.font.color.rgb = _rgb(col)
                    run.font.name = font_name
                    run.font._rPr.find(qn("a:latin")).addnext(parse_xml(f'<a:ea {_A_NS} typeface="{cjk}"/>'))
                    if track:
                        run.font._rPr.set("spc", str(round(track * size * 100)))
        return cursor

    def centred(
        self,
        cx: float,
        cy: float,
        value: str,
        size: float = 16.5,
        color: str = "ink",
        face: str = "sans",
        bold: bool = False,
        lead: float = 1.25,
        meta: bool = False,
    ) -> float:
        """Render short text optically centered at (cx, cy)."""
        lines = value.split("\n")
        w = max(text_width(line, size, bold, face, theme=self.theme) for line in lines) + 0.04
        middle = (0.92 - 0.38 + (len(lines) - 1) * lead / 2) * size / 72
        return self.text(cx - w / 2, cy - middle, w, value, size, color, bold=bold, face=face, align="center", lead=lead, meta=meta)

    def _set_line(
        self,
        x: float,
        baseline: float,
        value: str,
        size: float,
        color: str,
        bold: bool,
        face: str,
        italic: bool,
        track: float,
    ) -> None:
        self.level += 1
        prop = font_prop(size, bold, face, italic, theme=self.theme)
        for part in value if track else [value]:
            self.fig.text(x, H - baseline, part, transform=self.fig.dpi_scale_trans, fontproperties=prop, color=color, zorder=self.level)
            x += text_width(part, size, bold, face, theme=self.theme) + track * size / 72

    # -------------------------------------------------------------- Images & SVG import
    def picture(
        self,
        source: Path | Image.Image,
        x: float,
        y: float,
        w: float,
        crop: tuple[int, int, int, int] | None = None,
        round_: bool = False,
        *,
        container: bool = False,
        label: str | None = None,
    ) -> float:
        """Place a raster image at (x, y) with width `w`; returns bottom y."""
        img = Image.open(source) if isinstance(source, Path) else source
        photo = getattr(img, "format", None) == "JPEG"
        img = img.crop(crop) if crop else img.copy()
        if round_:
            side = min(img.size)
            left, upper = (img.width - side) // 2, (img.height - side) // 2
            img = img.crop((left, upper, left + side, upper + side))
        h = w * img.height / img.width
        self.level += 1
        ax = self.fig.add_axes([x / W, 1 - (y + h) / H, w / W, h / H], zorder=self.level)
        shown = ax.imshow(np.asarray(img), aspect="auto", interpolation="antialiased")
        ax.axis("off")
        if round_:
            shown.set_clip_path(Ellipse((0.5, 0.5), 1, 1, transform=ax.transAxes))
        buf = io.BytesIO()
        img.save(buf, "JPEG" if photo else "PNG", **({"quality": 90} if photo else {"optimize": True}))
        pic = self.shapes.add_picture(buf, Inches(x), Inches(y), Inches(w), Inches(h))
        if round_:
            pic.auto_shape_type = MSO_SHAPE.OVAL
        if not container:
            tag = label or (source.name if isinstance(source, Path) else "image")
            self.graphics.append((x, y, x + w, y + h, tag))
        return y + h

    def svg_figure(
        self,
        source: Path | str | SvgDocument,
        x: float,
        y: float,
        w: float,
        *,
        crop: tuple[float, float, float, float] | None = None,
        labels: dict[str, str | Label | None] | None = None,
        skip: Sequence[tuple[float, float, float, float]] = (),
        size: float = 16.0,
        recolor: dict[str, str] | None = None,
        monochrome: str | None = None,
        normalize: bool = True,
        stroke_floor: float = 0.75,
        stroke_cap: float | None = 1.6,
        container: bool | None = None,
        name: str = "svg",
    ) -> Placed:
        """Import an SVG file/string as native editable PPTX shapes with optional style normalization."""
        if isinstance(source, SvgDocument):
            doc = source
        elif isinstance(source, Path):
            doc = load_svg(source)
            name = source.name
        else:
            doc = parse_svg_string(source)

        x0, y0, x1, y1 = crop or doc.viewbox
        k = w / max(x1 - x0, 1e-6)

        def inside(p: tuple[float, float], area: tuple[float, float, float, float]) -> bool:
            return area[0] <= p[0] <= area[2] and area[1] <= p[1] <= area[3]

        def at(p: tuple[float, float]) -> tuple[float, float]:
            return x + (p[0] - x0) * k, y + (p[1] - y0) * k

        seen: dict[str, int] = {}
        texts = []

        with self.group():
            for item in doc.items:
                if not inside(item.centre, (x0, y0, x1, y1)) or any(inside(item.centre, area) for area in skip):
                    continue
                if item.text:
                    if labels is None:
                        continue
                    seen[item.text] = seen.get(item.text, 0) + 1
                    texts.append((item, labels.get(f"{item.text}#{seen[item.text]}", labels.get(item.text, ...))))
                    continue
                fill, edge = normalize_item_colors(
                    item.fill,
                    item.edge,
                    theme=self.theme,
                    recolor=recolor,
                    monochrome=monochrome,
                    normalize=normalize,
                )
                lw = max(item.lw * k * 72, stroke_floor)
                if stroke_cap is not None and normalize:
                    lw = min(lw, stroke_cap)
                if fill != "none" or edge != "none":
                    self.outline(
                        [(op, *map(at, pts)) for op, *pts in item.commands],
                        fill,
                        edge,
                        lw,
                        item.dashed,
                        item.round_cap or normalize,
                    )

        missing = [item.text for item, lbl in texts if lbl is ...]
        if missing:
            self.deck.report.add(
                self.number,
                "SVG_MISSING_LABELS",
                "error",
                f"Unmapped SVG text labels in {name}: {missing}",
            )

        for item, lbl in texts:
            if lbl is None or lbl is ...:
                continue
            label_obj = lbl if isinstance(lbl, Label) else Label(lbl)
            tx, base = at((item.at[0] + label_obj.dx, item.at[1] + label_obj.dy))
            pt = label_obj.size or max(size, min(item.size * k * 72, size + 1.0))
            align = label_obj.align or {"start": "left", "middle": "center", "end": "right"}.get(item.anchor, "left")
            span = max(text_width(part, pt, label_obj.bold, theme=self.theme) for part in label_obj.text.split("\n")) + 0.04
            left = {"left": tx, "center": tx - span / 2, "right": tx - span}[align]
            self.text(
                left,
                base - 0.92 * pt / 72,
                span,
                label_obj.text,
                pt,
                label_obj.color or self.theme.ink,
                bold=label_obj.bold,
                italic=item.italic and label_obj.text.isascii(),
                align=align,
                lead=1.2,
            )

        placed = Placed(x, y, k, (x0, y0, x1, y1))
        is_container = (labels is not None) if container is None else container
        if not is_container:
            self.graphics.append((x, y, x + w, placed.bottom, name))
        return placed

    # -------------------------------------------------------------- Finalize & lint
    def finish(self, pdf: PdfPages, preview_dir: Path) -> Path:
        check_slide_geometry(self.deck.report, self.number, self.lines, self.graphics)

        budget = self.theme.word_budget_zh if self.deck.lang.startswith("zh") else self.theme.word_budget_en
        if self.body_units > budget:
            self.deck.report.add(
                self.number,
                "WORD_BUDGET_EXCEEDED",
                "warning",
                f"Visible slide text has {self.body_units} units (recommended <= {budget}); move detail into speaker notes.",
            )

        if not self._speech_text.strip():
            self.deck.report.add(
                self.number,
                "MISSING_SPEECH",
                "warning",
                "Slide has empty speaker notes (`speech`).",
            )

        self.slide.notes_slide.notes_text_frame.text = self._speech_text
        pdf.savefig(self.fig, dpi=self.deck.pdf_dpi)
        preview_path = preview_dir / f"slide-{self.number:02d}.png"
        self.fig.savefig(preview_path, dpi=self.deck.preview_dpi, facecolor=self.theme.bg)
        self.deck.spoken.append((self.section, self.number, self._title_text, self._speech_text))
        plt.close(self.fig)
        return preview_path
