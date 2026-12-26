"""Domain-neutral editorial vector pictograms and page micro-components.

All drawings emit native PDF + editable PPTX shapes via `Slide` primitives, using semantic
theme token names resolved dynamically against the active `Slide.theme`.
"""
from __future__ import annotations

import math

import numpy as np

from parchment_deck.engine import Slide, polar, text_width
from parchment_deck.theme import BOTTOM, CONTENT_W, MARGIN_X, RIGHT


# ------------------------------------------------------------------ Page pieces
def card(s: Slide, x: float, y: float, w: float, h: float, fill: str = "bg", edge: str = "border", radius: float = 0.03) -> None:
    s.box(x, y, w, h, fill=fill, edge=edge, radius=radius, container=True)


def head(
    s: Slide,
    x: float,
    y: float,
    w: float,
    value: str,
    size: float = 20.0,
    color: str = "ink",
    align: str = "left",
) -> float:
    """Section or block heading in editorial serif."""
    return s.text(x, y, w, value, size, color, face="serif", align=align, lead=1.25)


def small_caps(
    s: Slide,
    x: float,
    y: float,
    w: float,
    value: str,
    size: float = 12.5,
    align: str = "center",
    color: str = "ink",
) -> float:
    """Wide-tracked small-caps editorial label."""
    return s.text(x, y, w, value, size, color, face="serif", align=align, lead=1.2, track=0.2, meta=True)


def closing(s: Slide, value: str, y: float | None = None) -> float:
    """Centered serif takeaway under a dashed rule at the bottom of the slide; returns rule y."""
    rule_y = (BOTTOM - 0.58) if y is None else y
    s.hline(MARGIN_X, rule_y, CONTENT_W, dashed=True)
    s.text(MARGIN_X, rule_y + 0.19, CONTENT_W, value, 18.0, "ink", face="serif", align="center", lead=1.2, max_bottom=BOTTOM + 0.12)
    return rule_y


def caption(
    s: Slide,
    cx: float,
    y: float,
    w: float,
    name: str,
    body: str = "",
    color: str = "ink",
    size: float = 18.0,
    max_bottom: float | None = None,
) -> float:
    """Bold title plus secondary description centered beneath a diagram node."""
    y2 = s.text(cx - w / 2, y, w, name, size, color, bold=True, align="center", lead=1.25)
    if body:
        return s.text(cx - w / 2, y2 + 0.03, w, body, 16.0, "ink2", align="center", lead=1.3, max_bottom=max_bottom)
    return y2


def state_mark(s: Slide, cx: float, cy: float, d: float, state: str = "verified") -> None:
    """Status glyph: green check (`verified`), half-filled circle (`in_progress`/`review`), or neutral dot."""
    st = state.lower()
    if st in ("verified", "supported", "done", "pass"):
        with s.group():
            s.ellipse(cx, cy, d, d, fill="verified", container=True)
            s.path(
                [(cx - 0.24 * d, cy + 0.02 * d), (cx - 0.06 * d, cy + 0.19 * d), (cx + 0.25 * d, cy - 0.17 * d)],
                edge="white",
                lw=max(11 * d, 1.4),
                closed=False,
                round_cap=True,
            )
    elif st in ("in_progress", "testing", "review", "partial"):
        col = "subject" if st == "review" else "in_progress"
        with s.group():
            s.ellipse(cx, cy, d, d, fill="white", edge="in_progress", lw=1.3, container=True)
            arc = [(cx, cy - d / 2)] + [polar(cx, cy, d / 2, math.pi * (k / 12 - 0.5)) for k in range(13)]
            s.path(arc, fill=col)
    elif st in ("failed", "rejected"):
        with s.group():
            s.ellipse(cx, cy, d, d, fill="grey", container=True)
            r = 0.22 * d
            s.line(cx - r, cy - r, cx + r, cy + r, "white", max(9 * d, 1.4))
            s.line(cx - r, cy + r, cx + r, cy - r, "white", max(9 * d, 1.4))
    else:
        s.ellipse(cx, cy, d, d, fill="border_strong", container=True)


def badge(s: Slide, cx: float, y: float, label: str, state: str = "neutral") -> float:
    """Status pill centered horizontally on `cx`; returns pill width."""
    st = state.lower()
    col = "verified" if st in ("verified", "supported", "done", "pass") else "in_progress" if st in ("in_progress", "testing", "review", "partial") else "muted"
    w = text_width(label, 16.0, face="serif", track=0.05, theme=s.theme) + 0.66
    s.box(cx - w / 2, y, w, 0.40, fill="surface_2", edge="none", container=True)
    state_mark(s, cx - w / 2 + 0.23, y + 0.20, 0.17, state)
    s.text(cx - w / 2 + 0.42, y + 0.075, w - 0.44, label, 16.0, col, face="serif", lead=1.2, track=0.05)
    return w


def legend_observed_proposed(
    s: Slide,
    y: float = 0.86,
    right: float = RIGHT,
    observed: str | None = None,
    proposed: str | None = None,
) -> None:
    """Top-right key explaining solid (observed) vs dashed (proposed/inferred) outlines."""
    if observed is None:
        observed = "看到的" if s.deck.lang.startswith("zh") else "Observed"
    if proposed is None:
        proposed = "推测的" if s.deck.lang.startswith("zh") else "Proposed"
    w_prop = text_width(proposed, 16.0, theme=s.theme) + 0.44
    w_obs = text_width(observed, 16.0, theme=s.theme) + 0.44
    x_prop = right - w_prop
    x_obs = x_prop - w_obs - 0.22
    for label, dashed, x, span in ((observed, False, x_obs, w_obs), (proposed, True, x_prop, w_prop)):
        s.box(x, y + 0.03, 0.29, 0.20, fill="white", edge="drawn", lw=1.1, dashed=dashed, container=True)
        s.text(x + 0.37, y, span, label, 16.0, "muted", lead=1.2)


# ------------------------------------------------------------------ Domain-neutral pictograms
def person(s: Slide, cx: float, cy: float, size: float, color: str = "grey") -> None:
    with s.group():
        s.ellipse(cx, cy - 0.24 * size, 0.36 * size, 0.36 * size, fill=color, container=True)
        pts = [(cx - 0.36 * size * math.cos(i * math.pi / 16), cy + 0.42 * size - 0.44 * size * math.sin(i * math.pi / 16)) for i in range(17)]
        s.path(pts, fill=color)


def team(s: Slide, cx: float, cy: float, size: float, color: str = "grey", accent: str | None = None) -> None:
    with s.group():
        person(s, cx - 0.42 * size, cy - 0.04 * size, 0.82 * size, color)
        person(s, cx + 0.42 * size, cy - 0.04 * size, 0.82 * size, color)
        person(s, cx, cy + 0.08 * size, 0.90 * size, accent or color)


def doc(s: Slide, x: float, y: float, w: float, h: float, fill: str = "white", lines: int = 3, edge: str = "drawn") -> None:
    fold = 0.26 * w
    with s.group():
        s.path([(x, y), (x + w - fold, y), (x + w, y + fold), (x + w, y + h), (x, y + h)], fill=fill, edge=edge, lw=1.2)
        s.path([(x + w - fold, y), (x + w - fold, y + fold), (x + w, y + fold)], edge=edge, lw=1.0, closed=False)
        for i in range(lines):
            ly = y + h * (0.42 + 0.46 * i / max(lines - 1, 1))
            s.path([(x + 0.18 * w, ly), (x + (0.82 if i < lines - 1 else 0.60) * w, ly)], edge=edge, lw=1.1, closed=False)


def docs(s: Slide, x: float, y: float, w: float, h: float, fill: str = "white", n: int = 3) -> None:
    with s.group():
        for i in reversed(range(n)):
            doc(s, x + 0.12 * i * w, y - 0.10 * i * h, w, h, fill)


def cylinder(s: Slide, cx: float, cy: float, w: float, h: float, fill: str = "baseline_pale", bands: int = 2) -> None:
    e = 0.26 * w
    top, bottom = cy - h / 2 + e / 2, cy + h / 2 - e / 2

    def arc(y: float) -> list[tuple[float, float]]:
        return [(cx + w / 2 * math.cos(t), y + e / 2 * math.sin(t)) for t in [i * math.pi / 20 for i in range(21)]]

    with s.group():
        s.path([(cx - w / 2, top), *reversed(arc(bottom)), (cx + w / 2, top)], fill=fill, edge="drawn", lw=1.2)
        for i in range(1, bands + 1):
            s.path(arc(top + (bottom - top) * i / (bands + 1)), edge="drawn", lw=1.0, closed=False)
        s.ellipse(cx, top, w, e, fill=fill, edge="drawn", lw=1.2, container=True)


database = cylinder


def terminal(s: Slide, cx: float, cy: float, w: float) -> None:
    with s.group():
        s.box(cx - w / 2, cy - 0.33 * w, w, 0.66 * w, fill="ink", edge="none", container=True)
        s.text(cx - 0.38 * w, cy - 0.13, 0.8 * w, ">_", 17.0, "bg", face="mono", lead=1.2, meta=True)


def magnifier(s: Slide, cx: float, cy: float, d: float) -> None:
    with s.group():
        s.path([(cx + 0.14 * d, cy + 0.14 * d), (cx + 0.46 * d, cy + 0.46 * d)], edge="drawn", lw=4.2, closed=False, round_cap=True)
        s.ellipse(cx - 0.10 * d, cy - 0.10 * d, 0.68 * d, 0.68 * d, fill="white", edge="drawn", lw=2.0, container=True)


def funnel(s: Slide, cx: float, top: float, w: float, h: float, drops: int = 24, seed: int = 0) -> None:
    """Filter sieve: many faint inputs enter, a few highlighted outputs emerge."""
    neck, m = 0.10 * w, top + 0.74 * h
    with s.group():
        s.path(
            [(cx - w / 2, top), (cx + w / 2, top), (cx + neck, m), (cx + neck, top + h), (cx - neck, top + h), (cx - neck, m)],
            fill="surface_1",
            edge="drawn",
            lw=1.2,
        )
        rng = np.random.default_rng(seed)
        t = rng.random(drops) ** 1.5
        side = (2 * rng.random(drops) - 1) * (0.43 - 0.36 * t) * w
        s.dots([(cx + dx, top + 0.05 * h + f * 0.66 * h) for dx, f in zip(side, t, strict=False)], 0.036 * w, "faint")
        s.dots([(cx, m + (0.05 + 0.085 * k) * h) for k in range(3)], 0.062 * w, "subject")


def chip(s: Slide, cx: float, cy: float, d: float, fill: str = "baseline_pale") -> None:
    with s.group():
        for k in (-1, 0, 1):
            at = 0.24 * d * k
            s.line(cx + at, cy - d / 2, cx + at, cy + d / 2, "drawn", 1.3)
            s.line(cx - d / 2, cy + at, cx + d / 2, cy + at, "drawn", 1.3)
        s.box(cx - 0.36 * d, cy - 0.36 * d, 0.72 * d, 0.72 * d, fill=fill, edge="drawn", lw=1.2, container=True)
        s.box(cx - 0.16 * d, cy - 0.16 * d, 0.32 * d, 0.32 * d, fill="white", edge="drawn", lw=1.0, container=True)


def server(s: Slide, cx: float, cy: float, w: float, h: float, units: int = 3, fill: str = "surface_1", accent: str = "subject") -> None:
    uh = (h - 0.08 * (units - 1)) / units
    y0 = cy - h / 2
    with s.group():
        for i in range(units):
            uy = y0 + i * (uh + 0.08)
            s.box(cx - w / 2, uy, w, uh, fill=fill, edge="drawn", lw=1.1, radius=0.04, container=True)
            s.ellipse(cx - w / 2 + 0.16 * w, uy + uh / 2, 0.10 * w, 0.10 * w, fill=accent if i == 0 else "baseline", container=True)
            s.hline(cx - w / 2 + 0.32 * w, uy + uh / 2, 0.52 * w, "faint", 1.1)


def shield(s: Slide, cx: float, cy: float, w: float, h: float, fill: str = "baseline_pale") -> None:
    with s.group():
        s.path(
            [
                (cx, cy - 0.50 * h),
                (cx + 0.48 * w, cy - 0.34 * h),
                (cx + 0.44 * w, cy + 0.12 * h),
                (cx, cy + 0.50 * h),
                (cx - 0.44 * w, cy + 0.12 * h),
                (cx - 0.48 * w, cy - 0.34 * h),
            ],
            fill=fill,
            edge="drawn",
            lw=1.3,
        )


def gate(s: Slide, cx: float, cy: float, fill: str = "surface_1", scale: float = 1.0) -> None:
    """House-shaped approval / checkpoint gate."""
    pts = [(-0.96, 1.02), (-0.96, -0.66), (0.0, -1.26), (0.96, -0.66), (0.96, 1.02)]
    s.path([(cx + scale * dx, cy + scale * dy) for dx, dy in pts], fill=fill, edge="drawn", lw=1.4)


def brain(s: Slide, cx: float, cy: float, d: float, fill: str = "subject_pale") -> None:
    """Minimalist top-down brain pictogram."""
    with s.group():
        for side in (-1, 1):
            rim = []
            for k in range(49):
                t = math.pi * k / 48
                r = 1 - 0.09 * (1 - abs(math.sin(4 * t)))
                rim.append((cx + side * d * (0.015 + 0.43 * r * math.sin(t)), cy - 0.50 * d * r * math.cos(t)))
            s.path(rim, fill=fill, edge="drawn", lw=1.3)
            for x0, y0, length, phase in [(0.09, -0.27, 0.19, 0.0), (0.07, -0.07, 0.29, 1.6), (0.10, 0.12, 0.25, 0.4), (0.07, 0.30, 0.17, 2.0)]:
                fold = [(cx + side * d * (x0 + length * k / 12), cy + d * (y0 + 0.035 * math.sin(phase + k * 0.72))) for k in range(13)]
                s.path(fold, edge="drawn", lw=1.1, closed=False)


def clock(s: Slide, cx: float, cy: float, d: float, fill: str = "surface_1") -> None:
    with s.group():
        s.ellipse(cx, cy, d, d, fill=fill, edge="drawn", lw=1.4, container=True)
        s.path([(cx, cy - 0.30 * d), (cx, cy), (cx + 0.24 * d, cy + 0.14 * d)], edge="drawn", lw=1.6, closed=False, round_cap=True)


def gear(s: Slide, cx: float, cy: float, d: float, fill: str = "baseline_pale", teeth: int = 8) -> None:
    r_out, r_in = 0.50 * d, 0.37 * d
    pts = []
    for i in range(teeth * 2):
        a0 = i * math.pi / teeth
        a1 = (i + 0.55) * math.pi / teeth
        r = r_out if i % 2 == 0 else r_in
        pts.append(polar(cx, cy, r, a0))
        pts.append(polar(cx, cy, r, a1))
    with s.group():
        s.path(pts, fill=fill, edge="drawn", lw=1.2)
        s.ellipse(cx, cy, 0.34 * d, 0.34 * d, fill="bg", edge="drawn", lw=1.1, container=True)


def globe(s: Slide, cx: float, cy: float, d: float, fill: str = "baseline_pale") -> None:
    with s.group():
        s.ellipse(cx, cy, d, d, fill=fill, edge="drawn", lw=1.3, container=True)
        s.ellipse(cx, cy, 0.48 * d, d, fill="none", edge="drawn", lw=1.0, container=True)
        s.hline(cx - 0.49 * d, cy, 0.98 * d, "drawn", 1.0)
        s.hline(cx - 0.42 * d, cy - 0.25 * d, 0.84 * d, "drawn", 0.9)
        s.hline(cx - 0.42 * d, cy + 0.25 * d, 0.84 * d, "drawn", 0.9)


def battery(s: Slide, cx: float, cy: float, w: float, h: float, level: float = 0.72, fill: str = "verified_pale") -> None:
    """Energy storage / capacity cell filled to `level` in [0, 1]."""
    cap_h = 0.10 * h
    body_y = cy - h / 2 + cap_h
    body_h = h - cap_h
    with s.group():
        s.box(cx - 0.24 * w, cy - h / 2, 0.48 * w, cap_h, fill="border_strong", edge="drawn", lw=1.1, radius=0.02, container=True)
        s.box(cx - w / 2, body_y, w, body_h, fill="white", edge="drawn", lw=1.3, radius=0.05, container=True)
        fh = max(0.0, min(1.0, level)) * (body_h - 0.08)
        if fh > 0.02:
            s.box(cx - w / 2 + 0.04, body_y + body_h - 0.04 - fh, w - 0.08, fh, fill=fill, edge="none", radius=0.02, container=True)


def node_graph(s: Slide, cx: float, cy: float, w: float, h: float, highlight: tuple[int, ...] = (1, 3)) -> None:
    """Compact distributed network / graph pictogram."""
    rel = [(-0.40, -0.22), (-0.08, -0.36), (0.34, -0.20), (-0.28, 0.26), (0.14, 0.12), (0.42, 0.28)]
    pts = [(cx + rx * w, cy + ry * h) for rx, ry in rel]
    edges = [(0, 1), (0, 3), (1, 2), (1, 4), (2, 4), (3, 4), (4, 5), (2, 5)]
    with s.group():
        for a, b in edges:
            s.line(pts[a][0], pts[a][1], pts[b][0], pts[b][1], "drawn", 1.2)
        d = min(w, h) * 0.22
        for idx, (px, py) in enumerate(pts):
            s.ellipse(px, py, d, d, fill="subject" if idx in highlight else "baseline_pale", edge="drawn", lw=1.1, container=True)


def scale_balance(s: Slide, cx: float, cy: float, w: float, h: float, tilt: float = 0.0) -> None:
    """Trade-off / equilibrium scale pictogram."""
    dy = tilt * 0.14 * h
    left_x, right_x = cx - 0.40 * w, cx + 0.40 * w
    beam_y = cy - 0.22 * h
    with s.group():
        s.line(cx, cy + 0.44 * h, cx, beam_y, "drawn", 1.6)
        s.hline(cx - 0.26 * w, cy + 0.44 * h, 0.52 * w, "drawn", 1.8)
        s.line(left_x, beam_y + dy, right_x, beam_y - dy, "drawn", 1.6)
        for px, py, col in ((left_x, beam_y + dy, "baseline_pale"), (right_x, beam_y - dy, "subject_pale")):
            pan_y = py + 0.34 * h
            s.line(px, py, px - 0.14 * w, pan_y, "drawn", 1.0)
            s.line(px, py, px + 0.14 * w, pan_y, "drawn", 1.0)
            s.path([(px - 0.16 * w, pan_y), (px + 0.16 * w, pan_y), (px + 0.11 * w, pan_y + 0.10 * h), (px - 0.11 * w, pan_y + 0.10 * h)], fill=col, edge="drawn", lw=1.1)


def rivals(s: Slide, cx: float, cy: float, w: float, h: float) -> None:
    """Two competing curves along a shared condition with max divergence marked."""
    t = np.linspace(0, 1, 41)
    x, y = cx - w / 2 + w * t, cy + h / 2
    upper = 0.30 + 0.58 * t**0.8
    lower = upper - 0.62 * np.exp(-(((t - 0.62) / 0.24) ** 2))
    k = int(np.argmax(upper - lower))
    with s.group():
        s.hline(float(x[0]), float(y), w, "drawn", 1.2)
        s.line(float(x[k]), float(y), float(x[k]), float(y - h), "drawn", 1.1, dashed=True)
        for level, col in ((upper, "baseline"), (lower, "subject")):
            s.path([(float(px), float(y - h * lv)) for px, lv in zip(x, level, strict=False)], edge=col, lw=2.2, closed=False)
            s.ellipse(float(x[k]), float(y - h * level[k]), 0.15, 0.15, fill=col, edge="drawn", lw=1.0, container=True)


def waveform(s: Slide, cx: float, cy: float, w: float, h: float, peak: bool = True) -> None:
    """Signal trace over segmented bins."""
    pts = [
        (
            cx - w / 2 + w * t / 40,
            cy + 0.16 * h - 0.10 * h * math.sin(t * 0.9) - (0.62 * h if peak else 0.0) * math.exp(-((t - 20) / 3.2) ** 2),
        )
        for t in range(41)
    ]
    with s.group():
        s.path(pts, edge="subject" if peak else "grey", lw=2.0, closed=False)
        n = 11
        step = w / n
        for k in range(n):
            s.box(cx - w / 2 + k * step, cy + 0.34 * h, step - 0.02, 0.16 * h, fill="subject" if (peak and k == 5) else "border_strong", edge="none", radius=0.0, container=True)


def agent_badge(s: Slide, cx: float, cy: float, d: float, role: str = "worker") -> None:
    """Domain-neutral minimalist autonomous agent emblem in editorial line art."""
    accent = "subject" if role == "worker" else "baseline" if role == "supervisor" else "context"
    with s.group():
        s.ellipse(cx, cy, d, d, fill="bg", edge="drawn", lw=1.5, container=True)
        bw, bh = 0.50 * d, 0.34 * d
        s.box(cx - bw / 2, cy - bh / 2 + 0.04 * d, bw, bh, fill=accent, edge="drawn", lw=1.2, radius=0.06 * d, container=True)
        s.line(cx, cy - bh / 2 + 0.04 * d, cx, cy - 0.32 * d, "drawn", 1.3)
        s.ellipse(cx, cy - 0.34 * d, 0.11 * d, 0.11 * d, fill="white", edge="drawn", lw=1.0, container=True)
        s.dots([(cx - 0.12 * d, cy + 0.03 * d), (cx + 0.12 * d, cy + 0.03 * d)], 0.08 * d, "ink")
        if role == "supervisor":
            state_mark(s, cx + 0.34 * d, cy - 0.34 * d, 0.28 * d, "verified")


def trend_up(s: Slide, cx: float, cy: float, w: float, h: float, color: str = "subject") -> None:
    with s.group():
        s.path([(cx - w / 2, cy - h / 2), (cx - w / 2, cy + h / 2), (cx + w / 2, cy + h / 2)], edge="drawn", lw=1.3, closed=False)
        pts = [(cx - 0.42 * w + 0.84 * w * t, cy + 0.38 * h - 0.76 * h * (1 - math.exp(-3 * t))) for t in np.linspace(0, 1, 21)]
        s.path(pts, edge=color, lw=2.3, closed=False)


# Convenience registry for declarative layouts (23 unique pictograms + aliases)
GLYPHS = {
    "person": person,
    "team": team,
    "doc": doc,
    "docs": docs,
    "database": database,
    "cylinder": cylinder,
    "terminal": terminal,
    "magnifier": magnifier,
    "funnel": funnel,
    "chip": chip,
    "server": server,
    "shield": shield,
    "gate": gate,
    "brain": brain,
    "clock": clock,
    "gear": gear,
    "globe": globe,
    "battery": battery,
    "node_graph": node_graph,
    "scale_balance": scale_balance,
    "rivals": rivals,
    "waveform": waveform,
    "agent": agent_badge,
    "agent_badge": agent_badge,
    "trend_up": trend_up,
}
