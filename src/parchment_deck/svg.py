"""SVG vector parser and editorial style normalizer for native PDF + PPTX rendering.

Flattens common SVG shapes (`path`, `line`, `rect`, `circle`, `ellipse`, `polygon`, `polyline`,
`use`, `g`, `text`) into move/line/cubic-Bezier/close commands in viewBox units, and optionally
normalizes strokes and fills to match the active editorial Theme.
"""
from __future__ import annotations

import math
import re
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from functools import cache
from pathlib import Path

from fontTools.misc.transform import Transform
from fontTools.pens.recordingPen import RecordingPen
from fontTools.pens.transformPen import TransformPen
from fontTools.svgLib.path import parse_path

from parchment_deck.theme import PARCHMENT, Theme

INHERITED = (
    "fill",
    "stroke",
    "stroke-width",
    "stroke-dasharray",
    "stroke-linecap",
    "font-size",
    "font-weight",
    "font-style",
    "text-anchor",
)
CIRCLE = 0.5522847498  # cubic Bezier handle ratio for a quarter-circle

_NAMED_COLORS = {
    "black": "#000000",
    "white": "#ffffff",
    "gray": "#808080",
    "grey": "#808080",
    "red": "#cc3333",
    "blue": "#3366aa",
    "green": "#2f6857",
    "orange": "#e08057",
    "yellow": "#f0d174",
    "currentcolor": "#4d4c48",
    "transparent": "none",
}
_HEX3_RE = re.compile(r"^#([0-9a-fA-F])([0-9a-fA-F])([0-9a-fA-F])$")
_RGB_RE = re.compile(r"^rgb\(\s*(\d+)\s*,\s*(\d+)\s*,\s*(\d+)\s*\)$")
_LEN_RE = re.compile(r"^\s*([+-]?(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?)\s*(px|pt|pc|mm|cm|in)?\s*$", re.I)
_UNIT_TO_PX = {
    "": 1.0,
    "px": 1.0,
    "pt": 96.0 / 72.0,
    "pc": 16.0,
    "in": 96.0,
    "cm": 96.0 / 2.54,
    "mm": 96.0 / 25.4,
}


def _parse_length(raw: str | None, default: float = 0.0) -> float:
    if not raw:
        return default
    first_tok = raw.strip().split()[0]
    m = _LEN_RE.match(first_tok)
    if not m:
        return float(first_tok)
    return float(m.group(1)) * _UNIT_TO_PX[(m.group(2) or "").lower()]


@dataclass
class SvgItem:
    commands: list = field(default_factory=list)  # ("M", p), ("L", p), ("C", p, p, p), ("Z",)
    fill: str = "none"
    edge: str = "none"
    lw: float = 0.0
    dashed: bool = False
    round_cap: bool = False
    text: str = ""
    at: tuple[float, float] = (0.0, 0.0)
    size: float = 0.0
    anchor: str = "start"
    bold: bool = False
    italic: bool = False

    @property
    def points(self) -> list[tuple[float, float]]:
        return [p for c in self.commands for p in c[1:]] or [self.at]

    @property
    def centre(self) -> tuple[float, float]:
        xs, ys = zip(*self.points, strict=False)
        return (min(xs) + max(xs)) / 2, (min(ys) + max(ys)) / 2


@dataclass(frozen=True)
class SvgDocument:
    viewbox: tuple[float, float, float, float]
    items: tuple[SvgItem, ...]


def _normalize_css_color(value: str | None, default: str = "none") -> str:
    if not value:
        return default
    raw = value.strip().lower()
    if raw in ("none", "transparent") or raw.startswith("url("):
        return "none"
    if raw in _NAMED_COLORS:
        return _NAMED_COLORS[raw]
    m3 = _HEX3_RE.match(raw)
    if m3:
        return f"#{m3.group(1)*2}{m3.group(2)*2}{m3.group(3)*2}"
    mrgb = _RGB_RE.match(raw)
    if mrgb:
        r, g, b = (min(255, int(mrgb.group(i))) for i in (1, 2, 3))
        return f"#{r:02x}{g:02x}{b:02x}"
    if len(raw) == 7 and raw.startswith("#"):
        return raw
    return default


def _parse_inline_style(style_attr: str | None) -> dict[str, str]:
    if not style_attr:
        return {}
    out: dict[str, str] = {}
    for chunk in style_attr.split(";"):
        if ":" in chunk:
            k, v = chunk.split(":", 1)
            k = k.strip()
            if k in INHERITED:
                out[k] = v.strip()
    return out


def _transform(value: str | None) -> Transform:
    t = Transform()
    for name, args in re.findall(r"(\w+)\(([^)]*)\)", value or ""):
        a = [float(v) for v in re.split(r"[ ,]+", args.strip()) if v]
        if name == "translate":
            t = t.translate(a[0], a[1] if len(a) > 1 else 0.0)
        elif name == "scale":
            t = t.scale(a[0], a[-1])
        elif name == "rotate":
            cx, cy = a[1:3] if len(a) >= 3 else (0.0, 0.0)
            t = t.translate(cx, cy).rotate(math.radians(a[0])).translate(-cx, -cy)
        elif name == "matrix" and len(a) == 6:
            t = t.transform(tuple(a))
        else:
            raise ValueError(f"Unsupported SVG transform: {name}({args})")
    return t


def _rounded_rect_path(x: float, y: float, w: float, h: float, rx: float, ry: float) -> str:
    if not rx and not ry:
        return f"M{x} {y}h{w}v{h}h{-w}z"
    kx, ky = rx * (1 - CIRCLE), ry * (1 - CIRCLE)
    return (
        f"M{x + rx} {y}H{x + w - rx}C{x + w - kx} {y} {x + w} {y + ky} {x + w} {y + ry}V{y + h - ry}"
        f"C{x + w} {y + h - ky} {x + w - kx} {y + h} {x + w - rx} {y + h}H{x + rx}"
        f"C{x + kx} {y + h} {x} {y + h - ky} {x} {y + h - ry}V{y + ry}C{x} {y + ky} {x + kx} {y} {x + rx} {y}Z"
    )


def _element_outline(e: ET.Element, tag: str) -> str:
    def n(key: str, default: float = 0.0) -> float:
        return _parse_length(e.get(key), default)
    if tag == "path":
        return e.get("d", "")
    if tag == "line":
        return f"M{n('x1')} {n('y1')}L{n('x2')} {n('y2')}"
    if tag == "rect":
        w, h = n("width"), n("height")
        rx = min(n("rx", n("ry")), w / 2)
        ry = min(n("ry", rx), h / 2)
        return _rounded_rect_path(n("x"), n("y"), w, h, rx, ry)
    if tag in ("circle", "ellipse"):
        rx, ry = (n("r"), n("r")) if tag == "circle" else (n("rx"), n("ry"))
        return _rounded_rect_path(n("cx") - rx, n("cy") - ry, 2 * rx, 2 * ry, rx, ry)
    if tag in ("polygon", "polyline"):
        nums = [float(v) for v in re.findall(r"-?\d*\.?\d+(?:[eE][+-]?\d+)?", e.get("points", ""))]
        pts = list(zip(nums[0::2], nums[1::2], strict=False))
        if not pts:
            return ""
        d = f"M{pts[0][0]} {pts[0][1]}" + "".join(f"L{x} {y}" for x, y in pts[1:])
        return d + ("Z" if tag == "polygon" else "")
    return ""


def _path_to_commands(d: str, t: Transform) -> list:
    if not d.strip():
        return []
    pen = RecordingPen()
    parse_path(d, TransformPen(pen, t))
    out, last = [], (0.0, 0.0)
    for op, pts in pen.value:
        if op == "moveTo":
            out.append(("M", pts[0]))
        elif op == "lineTo":
            out.append(("L", pts[0]))
        elif op == "curveTo":
            out.append(("C", *pts))
        elif op == "qCurveTo":
            # Convert quadratic to cubic Bezier; handle multi-point splines sequentially
            if len(pts) == 2:
                (cx, cy), end = pts
                c1 = ((last[0] + 2 * cx) / 3, (last[1] + 2 * cy) / 3)
                c2 = ((end[0] + 2 * cx) / 3, (end[1] + 2 * cy) / 3)
                out.append(("C", c1, c2, end))
            else:
                prev = last
                for i in range(len(pts) - 1):
                    cx, cy = pts[i]
                    if i == len(pts) - 2:
                        end = pts[-1]
                    else:
                        nx, ny = pts[i + 1]
                        end = ((cx + nx) / 2, (cy + ny) / 2)
                    c1 = ((prev[0] + 2 * cx) / 3, (prev[1] + 2 * cy) / 3)
                    c2 = ((end[0] + 2 * cx) / 3, (end[1] + 2 * cy) / 3)
                    out.append(("C", c1, c2, end))
                    prev = end
        elif op == "closePath":
            out.append(("Z",))
        if pts:
            last = pts[-1]
    return out


def _parse_viewbox(root: ET.Element) -> tuple[float, float, float, float]:
    vb = root.get("viewBox")
    if vb:
        vals = [float(v) for v in re.split(r"[ ,]+", vb.strip()) if v]
        if len(vals) == 4:
            return (vals[0], vals[1], vals[0] + vals[2], vals[1] + vals[3])
    w = _parse_length(root.get("width"), 100.0)
    h = _parse_length(root.get("height"), 100.0)
    return (0.0, 0.0, w, h)


def _nearest_theme_color(hex_color: str, theme: Theme) -> str:
    """Project an arbitrary RGB hex color to the closest semantic editorial tone."""
    if hex_color == "none":
        return "none"
    r, g, b = (int(hex_color[i : i + 2], 16) for i in (1, 3, 5))
    chroma = max(r, g, b) - min(r, g, b)
    lum = 0.299 * r + 0.587 * g + 0.114 * b
    if chroma < 24:
        if lum > 242:
            return theme.white
        if lum > 220:
            return theme.surface_1
        if lum > 175:
            return theme.beige
        if lum > 115:
            return theme.grey
        if lum > 65:
            return theme.drawn
        return theme.ink
    candidates = [
        theme.orange,
        theme.pale_orange,
        theme.blue,
        theme.pale_blue,
        theme.yellow,
        theme.pale_yellow,
        theme.green,
        theme.pale_green,
        theme.amber,
    ]

    def dist(c: str) -> float:
        cr, cg, cb = (int(c[i : i + 2], 16) for i in (1, 3, 5))
        return (r - cr) ** 2 + (g - cg) ** 2 + (b - cb) ** 2

    return min(candidates, key=dist)


def normalize_item_colors(
    fill: str,
    edge: str,
    *,
    theme: Theme = PARCHMENT,
    recolor: dict[str, str] | None = None,
    monochrome: str | None = None,
    normalize: bool = False,
) -> tuple[str, str]:
    """Map SVG fill/stroke colors using explicit recolor, monochrome tint, or theme normalization."""
    if monochrome is not None:
        tint, _ = theme.resolve(monochrome)
        return (tint if fill != "none" else "none"), (tint if edge != "none" else "none")
    fill_recolored = False
    edge_recolored = False
    if recolor:
        recolor_norm = {k.lower(): (v if v == "none" else theme.resolve(v)[0]) for k, v in recolor.items()}
        if fill.lower() in recolor_norm:
            fill = recolor_norm[fill.lower()]
            fill_recolored = True
        if edge.lower() in recolor_norm:
            edge = recolor_norm[edge.lower()]
            edge_recolored = True
    if normalize:
        if fill != "none" and not fill_recolored:
            fill = _nearest_theme_color(fill, theme)
        if edge != "none" and not edge_recolored:
            edge_proj = _nearest_theme_color(edge, theme)
            edge = theme.drawn if edge_proj in (theme.ink, theme.drawn, theme.grey) else edge_proj
    return fill, edge


def parse_svg_string(content: str) -> SvgDocument:
    """Parse SVG XML string into a flattened SvgDocument."""
    root = ET.fromstring(content)
    return _parse_root(root)


def _parse_root(root: ET.Element) -> SvgDocument:
    by_id = {e.get("id"): e for e in root.iter() if e.get("id")}
    items: list[SvgItem] = []

    def walk(e: ET.Element, t: Transform, style: dict[str, str]) -> None:
        tag = e.tag.split("}")[-1]
        if tag in ("defs", "marker", "style", "title", "desc", "metadata"):
            return
        t = t.transform(_transform(e.get("transform")))
        inline = _parse_inline_style(e.get("style"))
        merged = style | {k: e.get(k) for k in INHERITED if e.get(k) is not None} | inline
        scale = math.sqrt(abs(t[0] * t[3] - t[1] * t[2]))
        if tag in ("svg", "g", "a"):
            for child in e:
                walk(child, t, merged)
        elif tag == "use":
            href = next((v for k, v in e.attrib.items() if k.endswith("href")), None)
            if href and href.lstrip("#") in by_id:
                ux = _parse_length(e.get("x"), 0.0)
                uy = _parse_length(e.get("y"), 0.0)
                walk(by_id[href.lstrip("#")], t.translate(ux, uy), merged)
        elif tag == "text":
            for child in e:
                merged = merged | {k: child.get(k) for k in INHERITED if child.get(k) is not None} | _parse_inline_style(child.get("style"))
            def first(key: str) -> float:
                return _parse_length(e.get(key), 0.0)
            text_val = re.sub(r"\s+", " ", "".join(e.itertext())).strip()
            if text_val:
                weight_raw = merged.get("font-weight", "400")
                bold = weight_raw == "bold" or (weight_raw.isdigit() and int(weight_raw) > 500)
                items.append(
                    SvgItem(
                        text=text_val,
                        at=t.transformPoint((first("x"), first("y"))),
                        fill=_normalize_css_color(merged.get("fill"), "#1f1e1d"),
                        size=_parse_length(merged.get("font-size"), 16.0) * scale,
                        anchor=merged.get("text-anchor", "start"),
                        bold=bold,
                        italic=merged.get("font-style") == "italic",
                    )
                )
        elif tag in ("path", "line", "rect", "circle", "ellipse", "polygon", "polyline"):
            d = _element_outline(e, tag)
            cmds = _path_to_commands(d, t)
            if not cmds:
                return
            dash = merged.get("stroke-dasharray", "none")
            lw_val = _parse_length(merged.get("stroke-width"), 1.0)
            fill_default = "none" if tag in ("line", "polyline") else "#000000"
            items.append(
                SvgItem(
                    commands=cmds,
                    fill=_normalize_css_color(merged.get("fill"), fill_default),
                    edge=_normalize_css_color(merged.get("stroke"), "none"),
                    lw=lw_val * scale,
                    dashed=dash not in ("none", "0", ""),
                    round_cap=merged.get("stroke-linecap") == "round",
                )
            )

    walk(root, Transform(), {})
    return SvgDocument(viewbox=_parse_viewbox(root), items=tuple(items))


@cache
def load_svg(path: Path) -> SvgDocument:
    """Load and cache a flattened SVG file."""
    return _parse_root(ET.parse(path).getroot())
