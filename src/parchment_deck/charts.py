"""Native dual-target editorial data visualizations (PDF + editable PPTX shapes).

Every chart accepts a `Slide` and a `Rect` bounding box and resolves colors dynamically
against `s.theme` so custom themes work seamlessly under `--strict-palette`.
"""
from __future__ import annotations

import math
from collections.abc import Sequence

from parchment_deck.engine import Slide, polar, text_width
from parchment_deck.theme import Rect


def _hex_tuple(hex_color: str) -> tuple[int, int, int]:
    c = hex_color.removeprefix("#")
    return int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)


def dot_grid(
    s: Slide,
    x: float,
    y: float,
    n: int,
    cols: int,
    step: float,
    color: str,
    first: int = 0,
    dot_ratio: float = 0.76,
) -> None:
    """Render `n` dots in reading order starting at slot `first` of a `cols`-wide grid."""
    if n <= 0:
        return
    centres = [(x + ((k % cols) + 0.5) * step, y + ((k // cols) + 0.5) * step) for k in range(first, first + n)]
    s.dots(centres, dot_ratio * step, color)


def bar(s: Slide, x: float, y: float, w: float, h: float, fill: str, dashed: bool = False) -> None:
    """Single flat hairline-edged bar."""
    s.box(x, y, max(w, 0.04), h, fill=fill, edge="drawn", radius=0.0, lw=1.0, dashed=dashed, container=True)


def horizontal_bars(
    s: Slide,
    slot: Rect,
    items: Sequence[tuple[str, float, str]],
    *,
    max_value: float | None = None,
    label_width: float | None = None,
    value_fmt: str = "{:.0f}",
    title: str | None = None,
) -> None:
    """Clean horizontal bar chart with right-aligned labels and direct end values."""
    y0 = slot.y
    if title:
        s.text(slot.x, y0, slot.w, title, 18.0, "ink", face="serif", lead=1.25)
        y0 += 0.52

    if not items:
        return
    lw = label_width if label_width is not None else min(slot.w * 0.32, 2.4)
    val_col_w = 1.05
    bar_x = slot.x + lw + 0.16
    bar_max_w = max(slot.w - lw - 0.16 - val_col_w, 0.6)
    peak = max_value or max(v for _, v, _ in items) or 1.0

    row_h = (slot.bottom - y0) / len(items)
    bh = min(0.38, row_h * 0.58)
    for i, (label, val, role) in enumerate(items):
        cy = y0 + (i + 0.5) * row_h
        s.text(slot.x, cy - 0.14, lw, label, 16.0, "ink", align="right", lead=1.2)
        bw = bar_max_w * (val / peak)
        bar(s, bar_x, cy - bh / 2, bw, bh, role)
        s.text(bar_x + bw + 0.12, cy - 0.15, val_col_w, value_fmt.format(val), 17.0, "ink", face="serif", lead=1.2)


def stacked_bar(
    s: Slide,
    x: float,
    y: float,
    w: float,
    h: float,
    segments: Sequence[tuple[float, str, bool]],
) -> None:
    """Horizontal proportional bar from `(fraction, color_or_role, dashed)` segments."""
    total = sum(frac for frac, _, _ in segments) or 1.0
    cursor = x
    for frac, color, dashed in segments:
        sw = w * (frac / total)
        if sw > 0.005:
            bar(s, cursor, y, sw, h, color, dashed=dashed)
            cursor += sw


def waffle_ratio(
    s: Slide,
    slot: Rect,
    highlighted: int,
    total: int,
    *,
    cols: int = 25,
    highlight_color: str = "subject",
    rest_color: str = "border_strong",
    title: str | None = None,
    highlight_label: str | None = None,
) -> None:
    """Proportional dot matrix highlighting `highlighted` out of `total` items."""
    y0 = slot.y
    if title:
        s.text(slot.x, y0, slot.w, title, 18.0, "ink", face="serif", lead=1.25)
        y0 += 0.44
    rows = max(math.ceil(total / cols), 1)
    avail_h = max(slot.bottom - y0 - (0.48 if highlight_label else 0.0), 0.5)
    step = min(slot.w / cols, avail_h / rows)
    rest = max(total - highlighted, 0)
    dot_grid(s, slot.x, y0, rest, cols, step, rest_color, first=0)
    dot_grid(s, slot.x, y0, highlighted, cols, step, highlight_color, first=rest)
    if highlight_label:
        grid_bot = y0 + rows * step
        s.text(slot.x, grid_bot + 0.14, slot.w, highlight_label, 17.0, "subject_text", face="serif", align="right", lead=1.2)


def slope_chart(
    s: Slide,
    slot: Rect,
    left_label: str,
    right_label: str,
    series: Sequence[tuple[str, float, float, str, float]],
    *,
    y_max: float = 100.0,
    unit: str = "%",
    title: str | None = None,
) -> None:
    """Two-condition slope comparison chart.

    Each series entry is `(name, left_val, right_val, color_or_role, label_dy_inches)`.
    """
    y_top = slot.y
    if title:
        s.text(slot.x, y_top, slot.w, title, 19.0, "ink", face="serif", lead=1.25)
        y_top += 0.62

    ax = slot.x + 0.96
    bx = slot.x + min(slot.w * 0.56, slot.w - 2.15)
    y0 = slot.bottom - 0.68

    def level(v: float) -> float:
        return y0 - (y0 - y_top) * (v / max(y_max, 1e-6))

    for tick in (0.0, y_max / 2, y_max):
        ly = level(tick)
        s.hline(ax - 0.24, ly, bx - ax + 0.48, "border_strong", 0.9)
        lbl = f"{tick:g}{unit}" if tick else "0"
        s.text(slot.x - 0.08, ly - 0.14, 0.78, lbl, 16.0, "muted", align="right", lead=1.2)

    for name, v0, v1, color, dy in series:
        s.line(ax, level(v0), bx, level(v1), color, 2.4)
        s.ellipse(ax, level(v0), 0.14, 0.14, fill=color, edge="bg", lw=1.0, container=True)
        s.ellipse(bx, level(v1), 0.14, 0.14, fill=color, edge="bg", lw=1.0, container=True)
        s.text(bx + 0.18, level(v1) + dy - 0.14, max(slot.right - bx - 0.18, 1.4), f"{name} {v1:g}{unit}", 16.0, color, lead=1.2)

    for px, lbl in ((ax, left_label), (bx, right_label)):
        s.text(px - 0.9, y0 + 0.14, 1.8, lbl, 16.0, "ink2", align="center", lead=1.25)


def line_chart(
    s: Slide,
    slot: Rect,
    x_labels: Sequence[str],
    series: Sequence[tuple[str, Sequence[float], str, float]],
    *,
    y_max: float = 100.0,
    unit: str = "%",
    y_title: str | None = None,
    annotate_series: str | None = None,
) -> None:
    """Multi-series line chart with curve-aware annotations and multi-line safe end labels."""
    y_top = slot.y
    if y_title:
        s.text(slot.x, y_top, slot.w, y_title, 17.0, "ink", face="serif", lead=1.2)
        y_top += 0.48

    label_col = 2.30
    x0 = slot.x + 1.05
    x1 = slot.right - label_col - 0.25
    y0 = slot.bottom - 0.72
    n = max(len(x_labels), 2)
    xs = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]

    def level(v: float) -> float:
        return y0 - (y0 - y_top) * (v / max(y_max, 1e-6))

    for tick in (0.0, y_max / 2, y_max):
        ly = level(tick)
        s.hline(x0 - 0.28, ly, x1 - x0 + 0.56, "border_strong", 0.9)
        lbl = f"{tick:g}{unit}" if tick else "0"
        s.text(slot.x, ly - 0.14, 0.72, lbl, 16.0, "muted", align="right", lead=1.2)

    end_labels: list[tuple[float, str, str]] = []
    for name, vals, color, lw in series:
        pts = [(px, level(v)) for px, v in zip(xs, vals, strict=False)]
        s.path(pts, edge=color, lw=lw, closed=False)
        s.dots(pts, 0.16 if lw >= 2.5 else 0.12, color, "bg")
        last_v = vals[-1]
        resolved_col, _ = s.theme.resolve(color)
        text_col = "muted" if resolved_col == s.theme.grey else color
        end_labels.append((level(last_v) - 0.14, f"{name} {last_v:g}{unit}", text_col))
        if annotate_series == name:
            for idx in range(1, min(len(xs), len(vals)) - 1):
                px, v = xs[idx], vals[idx]
                py = level(v)
                crowded_above = any(
                    other_name != name and idx < len(other_vals) and 0.0 <= (py - level(other_vals[idx])) < 0.48
                    for other_name, other_vals, _, _ in series
                )
                ay = (py + 0.14) if crowded_above else (py - 0.36)
                s.text(px - 0.55, ay, 1.1, f"{v:g}{unit}", 16.0, "ink", align="center", lead=1.2)

    # Single-pass vertical de-collision tracking real wrapped text bottom
    end_labels.sort(key=lambda item: item[0])
    prev_bottom: float | None = None
    for raw_y, lbl_text, text_col in end_labels:
        ay = raw_y if prev_bottom is None else max(raw_y, prev_bottom + 0.04)
        prev_bottom = s.text(x1 + 0.36, ay, label_col, lbl_text, 16.0, text_col, lead=1.2)

    col_w = (x1 - x0) / max(n - 1, 1)
    for px, lbl in zip(xs, x_labels, strict=False):
        s.text(px - col_w * 0.48, y0 + 0.16, col_w * 0.96, lbl, 16.0, "ink", align="center", lead=1.25)


def scatter_log(
    s: Slide,
    slot: Rect,
    points: Sequence[tuple[str, float, float, str, bool]],
    *,
    x_ticks: Sequence[tuple[float, str]],
    y_max: float = 100.0,
    x_label: str = "",
    invert_x: bool = True,
    title: str | None = None,
) -> None:
    """Log-scale X vs linear Y scatter plot with automatic dot-safe label placement."""
    y_top = slot.y
    if title:
        s.text(slot.x, y_top, slot.w, title, 18.0, "ink", face="serif", lead=1.25)
        y_top += 0.90

    ax = slot.x + 0.84
    right = slot.right - 0.20
    low = slot.bottom - (0.86 if x_label else 0.46)
    xs_vals = [x for _, x, _, _, _ in points] + [t for t, _ in x_ticks]
    lo_log, hi_log = math.log10(min(xs_vals)), math.log10(max(xs_vals))
    pad = max((hi_log - lo_log) * 0.16, 0.30)
    lo_log -= pad
    hi_log += pad

    def map_x(val: float) -> float:
        frac = (math.log10(val) - lo_log) / max(hi_log - lo_log, 1e-6)
        return ax + ((1 - frac) if invert_x else frac) * (right - ax)

    def map_y(v: float) -> float:
        return low - (low - y_top) * (v / max(y_max, 1e-6))

    for tick in (0.0, y_max / 2, y_max):
        ly = map_y(tick)
        s.hline(ax, ly, right - ax, "border_strong", 0.9)
        s.text(slot.x, ly - 0.14, 0.74, f"{tick:g}%" if tick else "0", 16.0, "muted", align="right", lead=1.2)

    for tv, tlbl in x_ticks:
        s.text(map_x(tv) - 0.75, low + 0.10, 1.5, tlbl, 16.0, "ink2", align="center", lead=1.2)
    if x_label:
        s.text(ax, low + 0.48, right - ax, x_label, 16.0, "muted", align="center", lead=1.2)

    placed_boxes: list[tuple[float, float, float, float]] = []
    if title:
        placed_boxes.append((slot.x, slot.y, slot.right, slot.y + 0.38))

    drawn_pts: list[tuple[str, float, float, float, float, str, bool]] = []
    for name, xv, yv, color, featured in points:
        px, py = map_x(xv), map_y(yv)
        d = 0.24 if featured else 0.17
        s.ellipse(px, py, d, d, fill=color, edge="drawn", lw=1.0, container=True)
        pad_dot = d / 2 + 0.08
        placed_boxes.append((px - pad_dot, py - pad_dot, px + pad_dot, py + pad_dot))
        drawn_pts.append((name, yv, px, py, d, color, featured))

    def _overlaps_any(box: tuple[float, float, float, float]) -> bool:
        bx0, by0, bx1, by1 = box
        if bx0 < ax - 0.10 or bx1 > slot.right + 0.05 or by0 < slot.y + (0.42 if title else 0.0) or by1 > low - 0.04:
            return True
        for ox0, oy0, ox1, oy1 in placed_boxes:
            if min(bx1, ox1) - max(bx0, ox0) > -0.08 and min(by1, oy1) - max(by0, oy0) > -0.06:
                return True
        return False

    for name, yv, px, py, d, _color, featured in drawn_pts:
        label_str = f"{name} {yv:g}%"
        lw_in = text_width(label_str, 16.0, bold=featured, theme=s.theme) + 0.12
        lh_in = 0.28
        candidates = [
            (px - lw_in / 2, py - d / 2 - lh_in - 0.10, "center"),
            (px - lw_in / 2, py + d / 2 + 0.10, "center"),
            (px + d / 2 + 0.14, py - lh_in / 2, "left"),
            (px - d / 2 - lw_in - 0.14, py - lh_in / 2, "right"),
            (px + 0.14, py - d / 2 - lh_in - 0.14, "left"),
            (px - lw_in - 0.14, py - d / 2 - lh_in - 0.14, "right"),
            (px + 0.14, py + d / 2 + 0.18, "left"),
            (px - lw_in - 0.14, py + d / 2 + 0.18, "right"),
            (px - lw_in / 2, py + d / 2 + 0.48, "center"),
            (px - lw_in / 2, py - d / 2 - lh_in - 0.44, "center"),
            (px - lw_in / 2, py + d / 2 + 0.84, "center"),
            (px - lw_in / 2, py + d / 2 + 1.18, "center"),
        ]
        chosen = candidates[-1]
        for cx0, cy0, align in candidates:
            clamped_x = max(ax, min(cx0, slot.right - lw_in))
            if not _overlaps_any((clamped_x, cy0, clamped_x + lw_in, cy0 + lh_in)):
                chosen = (clamped_x, cy0, align)
                break
        lx, ly, align = chosen
        lx = max(ax, min(lx, slot.right - lw_in))
        placed_boxes.append((lx, ly, lx + lw_in, ly + lh_in))
        lcx, lcy = lx + lw_in / 2, ly + lh_in / 2
        if math.hypot(lcx - px, lcy - py) > 0.55:
            edge_y = ly if lcy > py else (ly + lh_in)
            s.line(px, py + (d / 2 if lcy > py else -d / 2), lcx, edge_y, "faint", 0.8, dashed=True)
        s.text(lx, ly, lw_in, label_str, 16.0, "ink", bold=featured, align=align, lead=1.2)


def heatmap_matrix(
    s: Slide,
    slot: Rect,
    labels: Sequence[str],
    values: Sequence[Sequence[float]],
    *,
    title: str | None = None,
    fmt: str = "{:.2f}",
    diag_color: str = "subject_pale",
    note: str | None = None,
) -> None:
    """Compact square correlation / comparison matrix with theme-derived ramp shading."""
    y0 = slot.y
    if title:
        s.text(slot.x, y0, slot.w, title, 18.0, "ink", face="serif", lead=1.25)
        y0 += 0.50

    n = len(labels)
    if n == 0:
        return
    label_w = min(1.55, slot.w * 0.26)
    cw = (slot.w - label_w) / n
    avail_h = slot.bottom - y0 - (0.72 if note else 0.10)
    ch = min(0.52, avail_h / n)

    off_vals = [values[i][j] for i in range(n) for j in range(n) if i != j]
    lo = min(off_vals) if off_vals else 0.0
    hi = max(off_vals) if off_vals else 1.0
    span = max(hi - lo, 1e-6)

    # Derive off-diagonal sequential ramp from the active theme's bg/pale_blue/blue
    bg_rgb = _hex_tuple(s.theme.bg)
    pb_rgb = _hex_tuple(s.theme.pale_blue)
    bl_rgb = _hex_tuple(s.theme.blue)
    lo_rgb = tuple(round(0.45 * a + 0.55 * b) for a, b in zip(bg_rgb, pb_rgb, strict=False))
    hi_rgb = tuple(round(0.72 * a + 0.28 * b) for a, b in zip(pb_rgb, bl_rgb, strict=False))

    def shade(v: float) -> str:
        t = max(0.0, min(1.0, (v - lo) / span))
        return "#" + "".join(f"{round(a + (b - a) * t):02x}" for a, b in zip(lo_rgb, hi_rgb, strict=False))

    with s.allow_interpolated_colors():
        for i, name in enumerate(labels):
            s.text(slot.x, y0 + i * ch + ch / 2 - 0.14, label_w - 0.08, name, 16.0, "ink", lead=1.2)
            for j, v in enumerate(values[i]):
                fill = diag_color if i == j else shade(v)
                s.box(slot.x + label_w + j * cw, y0 + i * ch, cw - 0.04, ch - 0.04, fill=fill, edge="none", radius=0.0, container=True)
                s.centred(slot.x + label_w + (j + 0.5) * cw - 0.02, y0 + (i + 0.5) * ch - 0.02, fmt.format(v), 16.0)

    if note:
        s.text(slot.x, y0 + n * ch + 0.22, slot.w, note, 16.0, "muted", lead=1.3)


def proportional_venn(
    s: Slide,
    slot: Rect,
    overlap_pct: float,
    left_label: str,
    right_label: str,
    both_label: str,
    *,
    title: str | None = None,
) -> None:
    """Mathematically accurate equal-circle Venn diagram matching `overlap_pct` in (0, 100)."""
    y0 = slot.y
    if title:
        s.text(slot.x, y0, slot.w, title, 18.0, "ink", face="serif", lead=1.25)
        y0 += 0.54

    share = max(1.0, min(99.0, overlap_pct))

    def lens(dist: float) -> float:
        return 200.0 / math.pi * (math.acos(dist / 2) - (dist / 2) * math.sqrt(max(1.0 - dist * dist / 4, 0.0)))

    best_k = min((k / 1000 for k in range(1, 2000)), key=lambda k: abs(lens(k) - share))

    avail_h = slot.bottom - y0 - 0.56
    r = min(avail_h / 2.2, slot.w / (2 + best_k + 0.4))
    d = r * best_k
    cy = y0 + 0.52 + r
    a = slot.cx - d / 2
    b = slot.cx + d / 2
    half = math.acos(max(-1.0, min(1.0, d / (2 * r))))

    def arc(cx: float, start: float, end: float) -> list[tuple[float, float]]:
        return [(cx + r * math.cos(start + (end - start) * k / 40), cy + r * math.sin(start + (end - start) * k / 40)) for k in range(41)]

    s.ellipse(b, cy, 2 * r, 2 * r, fill="baseline_pale", container=True)
    s.ellipse(a, cy, 2 * r, 2 * r, fill="subject_pale", container=True)
    s.path(arc(a, -half, half) + arc(b, math.pi - half, math.pi + half), fill="subject")
    for cx in (a, b):
        s.ellipse(cx, cy, 2 * r, 2 * r, edge="drawn", lw=1.3, container=True)

    lens_w = max(2 * r - d - 0.18, 0.9)
    s.centred(slot.cx, cy - 0.22, f"{overlap_pct:.0f}%", 25.0, face="serif")
    s.text(slot.cx - lens_w / 2, cy + 0.10, lens_w, both_label, 16.0, "ink", align="center", lead=1.18)
    half_w = slot.w / 2 - 0.18
    s.text(slot.x, y0 + 0.02, half_w, left_label, 16.0, "ink", align="right", lead=1.2)
    s.text(slot.cx + 0.18, y0 + 0.02, half_w, right_label, 16.0, "ink", align="left", lead=1.2)


def cluster_network(
    s: Slide,
    slot: Rect,
    clusters: Sequence[tuple[str, int, str]],
    cross_edges: Sequence[tuple[int, int, int]],
) -> None:
    """Radial phyllotaxis cluster graph showing intra-cluster groups and cross-cluster bridges."""
    n_cl = len(clusters)
    if n_cl == 0:
        return
    centres: list[tuple[float, float]] = []
    nodes: list[list[tuple[float, float]]] = []
    rx, ry = slot.w * 0.35, slot.h * 0.34
    for i, (_lbl, count, _col) in enumerate(clusters):
        ang = (i - 1) * 2 * math.pi / n_cl
        cx, cy = slot.cx + rx * math.cos(ang), slot.cy + ry * math.sin(ang)
        centres.append((cx, cy))
        pts = [polar(cx, cy, 0.095 * math.sqrt(k + 0.4), k * 2.39996) for k in range(count)]
        nodes.append(pts)

    cmds = []
    for a, b, cnt in cross_edges:
        pa, pb = nodes[a], nodes[b]
        for k in range(min(cnt, len(pa), len(pb))):
            cmds += [("M", pa[k % len(pa)]), ("L", pb[(k * 3) % len(pb)])]
    if cmds:
        s.outline(cmds, edge="subject", lw=1.0)

    intra = []
    for pts in nodes:
        for k in range(1, min(len(pts), 12)):
            intra += [("M", pts[k - 1]), ("L", pts[k])]
    if intra:
        s.outline(intra, edge="faint", lw=0.7)

    for pts, (_lbl, _count, col) in zip(nodes, clusters, strict=False):
        s.dots(pts, 0.095, col)

    for i, (lbl, _count, _col) in enumerate(clusters):
        cx, cy = centres[i]
        ly = cy + (0.64 if cy > slot.cy else -0.68)
        pill_w = text_width(lbl, 16.0, face="serif", theme=s.theme) + 0.18
        s.box(cx - pill_w / 2, ly - 0.14, pill_w, 0.28, fill="bg", edge="none", container=True)
        s.centred(cx, ly, lbl, 16.0, face="serif")


__all__ = [
    "dot_grid",
    "bar",
    "horizontal_bars",
    "stacked_bar",
    "waffle_ratio",
    "slope_chart",
    "line_chart",
    "scatter_log",
    "heatmap_matrix",
    "proportional_venn",
    "cluster_network",
]
