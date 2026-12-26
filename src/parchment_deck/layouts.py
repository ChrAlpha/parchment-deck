"""12 composable editorial layout archetypes for consistent cross-model slide generation.

Each archetype manages page chrome, semantic dividers, typography hierarchy, and safe `Rect`
slot allocation (`SlotRenderer`), resolving all colors dynamically against `s.theme`.
"""
from __future__ import annotations

from collections.abc import Callable, Sequence
from dataclasses import dataclass
from pathlib import Path

from PIL import Image

from parchment_deck.charts import bar
from parchment_deck.engine import Slide
from parchment_deck.glyphs import badge, card, closing, head, small_caps, state_mark
from parchment_deck.theme import BOTTOM, CONTENT_W, MARGIN_X, RIGHT, TOP, Rect, W

SlotRenderer = Callable[[Slide, Rect], None]
ROMAN = ("I", "II", "III", "IV", "V", "VI")


@dataclass(frozen=True)
class ColumnItem:
    title: str
    subtitle: str = ""
    body: str = ""
    render: SlotRenderer | None = None
    badge_label: str | None = None
    badge_state: str = "neutral"


@dataclass(frozen=True)
class RowItem:
    title: str
    subtitle: str = ""
    takeaway: str = ""
    render: SlotRenderer | None = None


@dataclass(frozen=True)
class StageItem:
    title: str
    body: str = ""
    render: SlotRenderer | None = None
    highlight: bool = False


@dataclass(frozen=True)
class LadderRow:
    title: str
    completed_steps: int  # 1-indexed stage achieved (solid up to here, dashed after)
    result_note: str
    open_question: str
    render_icon: SlotRenderer | None = None


def cover_split(
    s: Slide,
    *,
    name: str,
    subtitle: str,
    occasion: str,
    art: Path | Image.Image,
    catalog: tuple[str, str, str] = ("EDITION I", "TECHNICAL BRIEF", "EDITORIAL DECK"),
    crumbs: Sequence[str] = ("COVER",),
    credit: str | None = None,
) -> None:
    """Archetype 1: Left serif title + rule + subtitle; right framed editorial plate."""
    s.frame(title=False, crumbs=crumbs, credit=credit)
    s.set_title(name.replace("\n", " "))
    split = 9.10
    s.line(split, 0.54, split, 8.50)
    left_w = split - 2 * MARGIN_X
    s.text(MARGIN_X, 2.12, left_w, name, 44.0, "ink", face="serif", align="center", lead=1.28, track=0.14)
    s.line(split / 2 - 1.05, 4.16, split / 2 + 1.05, 4.16, "ink", 1.0)
    s.text(MARGIN_X, 4.66, left_w, subtitle, 24.0, "ink", face="serif", align="center", lead=1.34)
    s.text(MARGIN_X, 5.76, left_w, occasion, 18.0, "muted", face="serif", align="center", lead=1.3)

    art_w = 5.20
    art_x = split + (W - split - art_w) / 2
    bottom = s.picture(art, art_x, 0.98, art_w, label="cover_art")
    s.box(art_x, 0.98, art_w, bottom - 0.98, fill="none", edge="border_strong", radius=0.0, lw=0.9, container=True)

    number, field, edition_name = catalog
    mid = art_x + art_w / 2
    small_caps(s, mid - 2.60, bottom + 0.28, 2.38, number, align="right")
    s.line(mid, bottom + 0.25, mid, bottom + 0.52, "border_strong", 1.0, dashed=True)
    small_caps(s, mid + 0.22, bottom + 0.28, 2.38, field, align="left")
    s.text(art_x, bottom + 0.62, art_w, edition_name, 19.0, "ink", face="serif", align="center", lead=1.2, track=0.18)


def section_opening(
    s: Slide,
    *,
    part_label: str,
    title: str,
    topic: str,
    art: Path | Image.Image,
    items: Sequence[tuple[str, SlotRenderer | None]],
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 2: Left circular medallion + serif part title; right Roman-numeral visual TOC."""
    s.frame(title=False, crumbs=crumbs or (part_label,), credit=credit)
    s.set_title(title)
    cx, d = 3.95, 3.36
    small_caps(s, cx - 3.0, 1.46, 6.0, part_label, 15.0)
    s.picture(art, cx - d / 2, 2.02, d, round_=True, label="section_art")
    s.text(cx - 3.4, 5.78, 6.8, title, 32.0, "ink", face="serif", align="center", lead=1.2, track=0.10)
    s.line(cx - 1.05, 6.70, cx + 1.05, 6.70, "ink", 1.0)
    s.text(cx - 3.0, 6.98, 6.0, topic, 18.0, "muted", face="serif", align="center", lead=1.2)

    x = 7.55
    n = max(len(items), 1)
    row = 7.30 / n
    for i, (label, renderer) in enumerate(items):
        y = 0.98 + i * row
        if i:
            s.hline(x, y, RIGHT - x, dashed=True)
        s.text(x, y + 0.26, 0.95, ROMAN[i], 28.0, "ink", face="serif", lead=1.1)
        s.text(x + 1.15, y + 0.30, RIGHT - x - 1.15, label, 21.0, "ink", face="serif", lead=1.2)
        if renderer is not None:
            slot = Rect(x + 1.15, y + 0.84, RIGHT - x - 1.25, max(row - 0.98, 0.55))
            renderer(s, slot)


def columns(
    s: Slide,
    items: Sequence[ColumnItem],
    *,
    title: str | bool = True,
    lede: str | None = None,
    takeaway: str | None = None,
    numbered: bool = False,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 3: 2 to 5 balanced columns separated by dashed vertical rules."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    base = closing(s, takeaway) if takeaway else BOTTOM
    n = len(items)
    col_w = CONTENT_W / max(n, 1)

    for i, item in enumerate(items):
        x = MARGIN_X + i * col_w
        cx = x + col_w / 2
        if i:
            s.line(x, TOP + 0.05, x, base - 0.18, dashed=True)

        pad_x = 0.16
        inner_x, inner_w = x + pad_x, col_w - 2 * pad_x
        cursor = TOP + 0.04
        heading = f"{i + 1}  {item.title}" if numbered else item.title
        cursor = head(s, inner_x, cursor, inner_w, heading, 20.0 if n <= 4 else 18.0, align="center")
        if item.subtitle:
            cursor = s.text(inner_x, cursor + 0.04, inner_w, item.subtitle, 16.0, "muted", align="center", lead=1.2)

        body_reserve = 1.45 if item.body else 0.20
        badge_reserve = 0.58 if item.badge_label else 0.0
        visual_top = cursor + 0.16
        visual_bot = base - 0.18 - body_reserve - badge_reserve
        if item.render is not None and visual_bot > visual_top + 0.40:
            item.render(s, Rect(inner_x, visual_top, inner_w, visual_bot - visual_top))

        text_y = visual_bot + 0.14
        if item.body:
            text_y = s.text(inner_x, text_y, inner_w, item.body, 16.5, "ink", align="center", lead=1.35, max_bottom=base - badge_reserve - 0.04)
        if item.badge_label:
            badge(s, cx, min(text_y + 0.14, base - 0.52), item.badge_label, item.badge_state)


def split_compare(
    s: Slide,
    *,
    left: SlotRenderer | None = None,
    right: SlotRenderer | None = None,
    ratio: float = 0.52,
    left_head: str | None = None,
    right_head: str | None = None,
    title: str | bool = True,
    lede: str | None = None,
    takeaway: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> tuple[Rect, Rect]:
    """Archetype 4: Asymmetric left/right comparison with dashed divider; returns `(left_slot, right_slot)`."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    base = closing(s, takeaway) if takeaway else BOTTOM
    gap = 0.72
    body = Rect(MARGIN_X, TOP + 0.02, CONTENT_W, base - 0.16 - TOP)
    l_rect, r_rect = body.split_h(ratio, gap=gap)
    split_x = l_rect.right + gap / 2
    s.line(split_x, TOP + 0.05, split_x, base - 0.18, dashed=True)

    if left_head:
        ly = head(s, l_rect.x, l_rect.y, l_rect.w, left_head, 18.5)
        l_rect = Rect(l_rect.x, ly + 0.12, l_rect.w, max(l_rect.bottom - ly - 0.12, 0.5))
    if right_head:
        ry = head(s, r_rect.x, r_rect.y, r_rect.w, right_head, 18.5)
        r_rect = Rect(r_rect.x, ry + 0.12, r_rect.w, max(r_rect.bottom - ry - 0.12, 0.5))

    if left is not None:
        left(s, l_rect)
    if right is not None:
        right(s, r_rect)
    return l_rect, r_rect


def pipeline(
    s: Slide,
    stages: Sequence[StageItem],
    *,
    title: str | bool = True,
    lede: str | None = None,
    show_gates: bool = False,
    gate_caption: str | None = None,
    bottom_render: SlotRenderer | None = None,
    takeaway: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> Rect | None:
    """Archetype 5: Horizontal 3–5 stage workflow with arrows, optional gates, and bottom detail band."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    base = closing(s, takeaway) if takeaway else BOTTOM
    n = len(stages)
    has_bottom = bottom_render is not None
    has_stage_body = any(st.body for st in stages)
    stage_top = TOP + 0.04
    stage_h = 2.65 if has_bottom else (base - 0.18 - stage_top)
    gap = 0.54
    sw = (CONTENT_W - gap * (n - 1)) / max(n, 1)
    body_bottom = stage_top + 0.78

    for i, st in enumerate(stages):
        x = MARGIN_X + i * (sw + gap)
        cx = x + sw / 2
        if has_bottom:
            bh = 0.76
            s.box(x, stage_top, sw, bh, fill="subject_pale" if st.highlight else "baseline_pale", edge="drawn", lw=1.0, container=True)
            s.centred(cx, stage_top + bh / 2, f"{i + 1}  {st.title}", 18.0, face="serif")
            if st.body:
                b_end = s.text(x, stage_top + bh + 0.14, sw, st.body, 16.0, "ink2", align="center", lead=1.25, max_bottom=stage_top + stage_h)
                body_bottom = max(body_bottom, b_end)
            arrow_y = stage_top + bh / 2
        else:
            s.text(x, stage_top, sw, ROMAN[i], 22.0, "ink", face="serif", align="center", lead=1.15)
            head(s, x, stage_top + 0.44, sw, st.title, 20.0, align="center")
            vis_slot = Rect(x + 0.08, stage_top + 1.02, sw - 0.16, 1.95)
            if st.render is not None:
                st.render(s, vis_slot)
            if st.body:
                s.text(x, stage_top + 3.12, sw, st.body, 16.5, "ink", align="center", lead=1.38, max_bottom=base - 0.10)
            arrow_y = vis_slot.cy

        if i < n - 1:
            s.arrow(x + sw + 0.06, arrow_y, x + sw + gap - 0.06, arrow_y)
            if show_gates and has_bottom:
                s.box(x + sw + gap / 2 - 0.05, stage_top - 0.08, 0.10, 0.92, fill="verified", edge="none", radius=0.0, container=True)

    if gate_caption and has_bottom:
        cap_y = (body_bottom + 0.10) if has_stage_body else (stage_top + 0.96)
        body_bottom = s.text(MARGIN_X, cap_y, CONTENT_W, gate_caption, 16.0, "verified", lead=1.2)

    if has_bottom:
        bot_y = max(body_bottom + 0.14, stage_top + 1.25)
        s.hline(MARGIN_X, bot_y, CONTENT_W, dashed=True)
        bot_slot = Rect(MARGIN_X, bot_y + 0.16, CONTENT_W, base - bot_y - 0.22)
        bottom_render(s, bot_slot)
        return bot_slot
    return None


def funnel_flow(
    s: Slide,
    *,
    sources: Sequence[tuple[str, SlotRenderer | None]],
    stages: Sequence[tuple[str, str, SlotRenderer | None, bool]],
    output: tuple[str, str, SlotRenderer | None],
    group_spans: Sequence[tuple[int, int, str]] = (),
    bottom_cards: Sequence[tuple[str, str, SlotRenderer | None]] = (),
    title: str | bool = True,
    lede: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 6: Multi-source input -> tapered funnel stages -> outcome + bottom enabler strip."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    has_bottom = bool(bottom_cards)
    funnel_cy = TOP + (1.88 if has_bottom else 2.65)
    h0, h1 = 2.85, 1.22

    src_n = max(len(sources), 1)
    src_span = 2.55
    for i, (label, renderer) in enumerate(sources):
        sy = funnel_cy - src_span / 2 + (i + 0.5) * (src_span / src_n)
        if renderer is not None:
            renderer(s, Rect(MARGIN_X, sy - 0.42, 0.96, 0.84))
        s.text(MARGIN_X + 1.06, sy - 0.14, 1.65, label, 16.0, "ink", lead=1.2)

    x0, x1 = 3.92, 13.05
    s.arrow(3.42, funnel_cy, x0 - 0.08, funnel_cy)
    n_st = len(stages)
    cuts = [x0 + (x1 - x0) * i / max(n_st, 1) for i in range(n_st + 1)]

    def height_at(x: float) -> float:
        return h0 + (h1 - h0) * (x - x0) / max(x1 - x0, 1e-6)

    for i, (metric, label, renderer, highlight) in enumerate(stages):
        a, b = cuts[i], cuts[i + 1] - 0.06
        ha, hb = height_at(a), height_at(b)
        s.path(
            [(a, funnel_cy - ha / 2), (b, funnel_cy - hb / 2), (b, funnel_cy + hb / 2), (a, funnel_cy + ha / 2)],
            fill="context_pale" if highlight else "baseline_pale",
            edge="drawn",
            lw=1.0,
        )
        if renderer is not None:
            renderer(s, Rect(a + 0.18, funnel_cy - min(ha, hb) / 2 + 0.10, b - a - 0.36, min(ha, hb) - 0.20))
        s.text(a, funnel_cy + h0 / 2 + 0.22, b - a, metric, 22.0, "ink", face="serif", align="center", lead=1.1)
        s.text(a, funnel_cy + h0 / 2 + 0.60, b - a, label, 16.0, "ink2", align="center", lead=1.2)

    for start_i, end_i, grp_label in group_spans:
        ga, gb = cuts[start_i], cuts[end_i] - 0.06
        s.text(ga, TOP - 0.02, gb - ga, grp_label, 17.0, "ink", face="serif", align="center", lead=1.2)
        s.hline(ga, TOP + 0.30, gb - ga, "drawn", 1.0)

    s.arrow(x1 + 0.04, funnel_cy, x1 + 0.46, funnel_cy)
    out_metric, out_label, out_renderer = output
    if out_renderer is not None:
        out_renderer(s, Rect(13.68, funnel_cy - 0.68, 1.48, 1.36))
    s.text(13.50, funnel_cy + h0 / 2 + 0.22, 1.78, out_metric, 22.0, "ink", face="serif", align="center", lead=1.1)
    s.text(13.50, funnel_cy + h0 / 2 + 0.60, 1.78, out_label, 16.0, "ink2", align="center", lead=1.2)

    if has_bottom:
        by = TOP + 4.58
        s.hline(MARGIN_X, by, CONTENT_W, dashed=True)
        bc_n = len(bottom_cards)
        bw = CONTENT_W / bc_n
        for i, (name, desc, renderer) in enumerate(bottom_cards):
            bx = MARGIN_X + i * bw
            if i:
                s.line(bx, by + 0.16, bx, BOTTOM, dashed=True)
            inner_x = bx + (0.34 if i else 0.0)
            if renderer is not None:
                renderer(s, Rect(inner_x, by + 0.22, 1.85, BOTTOM - by - 0.28))
                tx = inner_x + 2.08
            else:
                tx = inner_x
            head(s, tx, by + 0.34, bx + bw - tx - 0.16, name, 21.0)
            s.text(tx, by + 0.84, bx + bw - tx - 0.16, desc, 16.5, "ink2", max_bottom=BOTTOM + 0.04)


def loop_architecture(
    s: Slide,
    *,
    top_cards: Sequence[tuple[str, str, str, SlotRenderer | None, bool]],
    operators: Sequence[str] = ("+", "="),
    loop_head: str,
    loop_steps: Sequence[tuple[str, SlotRenderer | None]],
    loop_range: tuple[int, int] | None = None,
    loop_label: str = "Iterate until convergence",
    title: str | bool = True,
    lede: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 7: Top compositional equation cards + bottom iterative feedback loop."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    top = TOP + 0.02
    ch = 3.56
    gap = 0.72
    n = len(top_cards)
    cw = (CONTENT_W - gap * (n - 1)) / max(n, 1)

    for i, (heading, bold_sub, note, renderer, shaded) in enumerate(top_cards):
        x = MARGIN_X + i * (cw + gap)
        card(s, x, top, cw, ch, fill="surface_1" if shaded else "bg")
        head(s, x, top + 0.14, cw, heading, 23.0, align="center")
        if renderer is not None:
            renderer(s, Rect(x + 0.24, top + 0.64, cw - 0.48, 1.92))
        s.text(x + 0.12, top + 2.66, cw - 0.24, bold_sub, 17.5, "ink", bold=True, align="center", lead=1.2)
        s.text(x + 0.12, top + 3.04, cw - 0.24, note, 16.0, "ink2", align="center", lead=1.2, max_bottom=top + ch)
        if i < n - 1 and i < len(operators):
            s.text(x + cw, top + 1.32, gap, operators[i], 38.0, "ink2", face="serif", align="center", lead=1.1)

    ly = top + ch + 0.22
    head(s, MARGIN_X, ly, 9.0, loop_head, 19.0)
    m = len(loop_steps)
    if m == 0:
        return
    xs = [MARGIN_X + 1.15 + i * ((CONTENT_W - 2.30) / max(m - 1, 1)) for i in range(m)] if m > 1 else [MARGIN_X + CONTENT_W / 2]
    cy = ly + 1.04
    low = ly + 2.12

    if loop_range is None:
        lo_i, hi_i = (1, m - 2) if m >= 4 else (0, max(m - 1, 0))
    else:
        lo_i, hi_i = loop_range
        if not (0 <= lo_i <= hi_i < m):
            raise ValueError(f"loop_range {loop_range} out of bounds for {m} loop_steps")

    card(s, xs[lo_i] - 1.15, ly + 0.44, xs[hi_i] - xs[lo_i] + 2.30, BOTTOM + 0.04 - ly - 0.44, fill="surface_1")
    for i, (label, renderer) in enumerate(loop_steps):
        cx = xs[i]
        if renderer is not None:
            renderer(s, Rect(cx - 0.52, cy - 0.44, 1.04, 0.88))
        s.text(cx - 1.05, cy + 0.48, 2.10, label, 16.5, "ink", align="center", lead=1.2)
        if i < m - 1:
            pad_l = 1.22 if i == hi_i else 0.62
            pad_r = 1.22 if (i + 1) == lo_i else 0.62
            s.arrow(xs[i] + pad_l, cy, xs[i + 1] - pad_r, cy)

    if hi_i > lo_i:
        s.path([(xs[hi_i], cy + 0.80), (xs[hi_i], low), (xs[lo_i], low)], edge="drawn", lw=1.4, closed=False, dashed=True)
        s.arrow(xs[lo_i], low, xs[lo_i], cy + 0.80)
        s.text(xs[lo_i] + 0.2, low - 0.34, xs[hi_i] - xs[lo_i] - 0.4, loop_label, 16.0, "muted", align="center", lead=1.2)


def quadrant_matrix(
    s: Slide,
    *,
    axes: dict[str, str],
    quads: Sequence[tuple[str, Sequence[tuple[str, SlotRenderer | None, bool]]]],
    title: str | bool = True,
    lede: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 8: 2x2 semantic surface cards framed by bidirectional axes."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    y0, y1 = TOP + 0.36, BOTTOM - 0.30
    x0, x1 = 2.22, 13.78
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2

    for q, (qtitle, items) in enumerate(quads[:4]):
        qx = x0 if q % 2 == 0 else cx + 0.12
        qy = y0 if q // 2 == 0 else cy + 0.12
        qw = cx - 0.12 - x0
        qh = cy - 0.12 - y0
        s.box(qx, qy, qw, qh, fill="surface_1", edge="none", container=True)
        head(s, qx + 0.24, qy + 0.16, qw - 0.4, qtitle, 19.0)
        iw = (qw - 0.24) / max(len(items), 1)
        for i, (label, renderer, verified) in enumerate(items):
            ix = qx + 0.12 + (i + 0.5) * iw
            if renderer is not None:
                renderer(s, Rect(ix - iw * 0.42, qy + 0.68, iw * 0.84, 1.06))
            if verified:
                state_mark(s, ix + iw * 0.30, qy + 0.82, 0.22, "verified")
            s.text(ix - iw / 2 + 0.06, qy + 1.88, iw - 0.12, label, 16.0, "ink", align="center", lead=1.25, max_bottom=qy + qh)

    for a, b in [((cx, y1 + 0.02), (cx, y0 - 0.04)), ((cx, y0), (cx, y1 + 0.06)), ((x1, cy), (x0 - 0.12, cy)), ((x0, cy), (x1 + 0.12, cy))]:
        s.arrow(*a, *b)
    s.text(cx - 1.8, y0 - 0.36, 3.6, axes["top"], 17.0, "ink", face="serif", align="center", lead=1.2)
    s.text(cx - 1.8, y1 + 0.08, 3.6, axes["bottom"], 17.0, "ink", face="serif", align="center", lead=1.2)
    s.text(MARGIN_X - 0.10, cy - 0.22, 1.40, axes["left"], 17.0, "ink", face="serif", align="center", lead=1.25)
    s.text(RIGHT - 1.24, cy - 0.22, 1.34, axes["right"], 17.0, "ink", face="serif", align="center", lead=1.25)


def row_strip(
    s: Slide,
    rows: Sequence[RowItem],
    *,
    title: str | bool = True,
    lede: str | None = None,
    takeaway: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 9: 2–4 horizontal comparison rows (left title/detail, center visual, right takeaway)."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    base = closing(s, takeaway) if takeaway else BOTTOM
    n = max(len(rows), 1)
    rh = (base - 0.12 - TOP) / n

    for i, row in enumerate(rows):
        y = TOP + i * rh
        cy = y + rh / 2
        if i:
            s.hline(MARGIN_X, y, CONTENT_W, dashed=True)
        head(s, MARGIN_X, cy - 0.44, 3.4, row.title, 21.0)
        if row.subtitle:
            s.text(MARGIN_X, cy + 0.06, 3.5, row.subtitle, 16.0, "ink2", lead=1.25)
        if row.render is not None:
            row.render(s, Rect(4.45, y + 0.14, 6.85, rh - 0.28))
        if row.takeaway:
            lines = row.takeaway.count("\n") + 1
            s.text(11.65, cy - 0.18 * lines, RIGHT - 11.65, row.takeaway, 17.5, "ink", face="serif", lead=1.35)


def evidence_ladder(
    s: Slide,
    *,
    stages: Sequence[tuple[str, SlotRenderer | None]],
    rows: Sequence[LadderRow],
    question_head: str = "Open Question",
    title: str | bool = True,
    lede: str | None = None,
    takeaway: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 10: Progress track comparing achieved (solid) vs remaining (dashed) stages across cases."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    base = closing(s, takeaway) if takeaway else BOTTOM
    n_st = len(stages)
    track_x0, track_x1 = 4.40, 10.65
    xs = [track_x0 + (track_x1 - track_x0) * i / max(n_st - 1, 1) for i in range(n_st)]
    ask_x = 12.05
    cy_head = TOP + 0.36

    for cx, (name, renderer) in zip(xs, stages, strict=False):
        if renderer is not None:
            renderer(s, Rect(cx - 0.45, cy_head - 0.36, 0.90, 0.72))
        s.text(cx - 0.95, cy_head + 0.44, 1.9, name, 16.5, "ink", face="serif", align="center", lead=1.2)
    s.text(ask_x, cy_head + 0.44, RIGHT - ask_x, question_head, 16.5, "ink", face="serif", lead=1.2)

    top = TOP + 1.18
    rh = (base - 0.08 - top) / max(len(rows), 1)
    for i, row in enumerate(rows):
        y = top + i * rh
        cy = y + 0.42
        s.hline(MARGIN_X, y, CONTENT_W, dashed=True)
        if row.render_icon is not None:
            row.render_icon(s, Rect(MARGIN_X, y + 0.14, 1.0, rh - 0.24))
            title_x = MARGIN_X + 1.16
        else:
            title_x = MARGIN_X
        s.text(title_x, y + rh / 2 - 0.16, track_x0 - title_x - 0.35, row.title, 18.0, "ink", face="serif", lead=1.2)

        done_idx = max(0, min(row.completed_steps - 1, n_st - 1))
        if done_idx > 0:
            s.line(xs[0], cy, xs[done_idx], cy, "subject", 3.0)
        if done_idx < n_st - 1:
            s.line(xs[done_idx] + 0.12, cy, xs[-1], cy, "subject", 1.6, dashed=True)
        for j, cx in enumerate(xs):
            if j < done_idx:
                s.ellipse(cx, cy, 0.22, 0.22, fill="subject", edge="drawn", lw=1.0, container=True)
            elif j == done_idx:
                state_mark(s, cx, cy, 0.30, "verified")
            else:
                s.ellipse(cx, cy, 0.24, 0.24, fill="bg", edge="subject", lw=1.4, dashed=True, container=True)
        note_w = 2.60
        note_x = min(xs[done_idx] - note_w / 2, ask_x - 0.28 - note_w)
        s.text(note_x, cy + 0.22, note_w, row.result_note, 16.0, "ink", align="center", lead=1.2, max_bottom=y + rh)
        s.text(ask_x, y + rh / 2 - 0.28, RIGHT - ask_x, row.open_question, 16.0, "ink", lead=1.34)


def timeline_track(
    s: Slide,
    *,
    left_render: SlotRenderer,
    milestones: Sequence[tuple[str, str, str, SlotRenderer | None]],
    bottom_head: str | None = None,
    bottom_tiers: tuple[tuple[str, Sequence[str]], tuple[str, Sequence[str]]] | None = None,
    bottom_notes: Sequence[str] = (),
    title: str | bool = True,
    lede: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 11: Left feature panel + right horizontal milestone timeline + optional comparative tier bars."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    left_w = 4.00
    left_render(s, Rect(MARGIN_X, TOP + 0.08, left_w, BOTTOM - TOP - 0.16))

    px = MARGIN_X + left_w + 0.50
    pw = RIGHT - px
    n = max(len(milestones), 1)
    sw = pw / n
    xs = [px + (i + 0.5) * sw for i in range(n)]
    line_y = TOP + 0.68
    s.hline(xs[0], line_y, xs[-1] - xs[0], "border_strong", 1.4)

    for cx, (when, place, what, renderer) in zip(xs, milestones, strict=False):
        s.ellipse(cx, line_y, 0.17, 0.17, fill="subject", edge="drawn", lw=1.0, container=True)
        s.text(cx - sw / 2, TOP + 0.12, sw, when, 16.5, "ink", face="serif", align="center", lead=1.2)
        if renderer is not None:
            renderer(s, Rect(cx - sw * 0.42, line_y + 0.26, sw * 0.84, 1.12))
        s.text(cx - sw / 2, line_y + 1.50, sw, place, 17.5, "ink", bold=True, align="center", lead=1.2)
        s.text(cx - sw / 2, line_y + 1.86, sw, what, 16.0, "ink2", align="center", lead=1.28)

    if bottom_tiers is not None:
        y = line_y + 2.86
        s.hline(px, y, pw, dashed=True)
        if bottom_head:
            head(s, px, y + 0.16, pw, bottom_head, 19.0)
        (row_a, levels_a), (row_b, levels_b) = bottom_tiers
        lx, step, bh = px + 1.20, 1.24, 0.48
        base_y, my = y + 1.82, y + 1.94
        s.text(px, base_y - 0.36, 1.10, row_a, 16.5, "ink", lead=1.2)
        s.text(px, my + 0.10, 1.10, row_b, 16.5, "ink", lead=1.2)
        for k, (la, lb) in enumerate(zip(levels_a, levels_b, strict=False)):
            bx = lx + k * step
            sh = bh + 0.18 * k
            bar(s, bx, base_y - sh, step - 0.06, sh, "baseline_pale")
            s.text(bx, base_y - 0.36, step - 0.06, la, 16.0, "ink", align="center", lead=1.2)
            bar(
                s,
                bx,
                my,
                step - 0.06,
                bh,
                "bg" if k == len(levels_b) - 1 else "subject" if k == len(levels_b) - 2 else "subject_pale",
                dashed=(k == len(levels_b) - 1),
            )
            s.text(bx, my + 0.10, step - 0.06, lb, 16.0, "ink", align="center", lead=1.2)
        nx = lx + len(levels_a) * step + 0.28
        for note, ny in zip(bottom_notes, (base_y - 0.66, my - 0.04), strict=False):
            s.text(nx, ny, RIGHT - nx, note, 16.0, "ink2", lead=1.32, max_bottom=BOTTOM + 0.06)


def closing_summary(
    s: Slide,
    *,
    parts: Sequence[tuple[str, str, str, str, Path | Image.Image, SlotRenderer | None]],
    title: str | bool = True,
    lede: str | None = None,
    crumbs: Sequence[str] | None = None,
    credit: str | None = None,
) -> None:
    """Archetype 12: Three-column synthesis mirroring the talk structure (part, question, answer, thread, art, visual)."""
    s.frame(title=title, lede=lede, crumbs=crumbs, credit=credit)
    n = max(len(parts), 1)
    w = CONTENT_W / n
    for i, (part, question, answer, thread, art, renderer) in enumerate(parts):
        cx = MARGIN_X + (i + 0.5) * w
        if i:
            s.line(cx - w / 2, TOP + 0.05, cx - w / 2, BOTTOM - 0.05, dashed=True)
        small_caps(s, cx - w / 2, TOP + 0.02, w, part, 13.5)
        s.picture(art, cx - 0.58, TOP + 0.36, 1.16, round_=True, label=f"summary_art_{i}")
        s.text(cx - w / 2 + 0.12, TOP + 1.70, w - 0.24, question, 17.5, "muted", face="serif", align="center", lead=1.2)
        s.text(cx - w / 2 + 0.12, TOP + 2.08, w - 0.24, answer, 20.5, "ink", face="serif", align="center", lead=1.32)
        s.hline(cx - 0.60, TOP + 3.16, 1.20, "ink", 1.0)
        if renderer is not None:
            renderer(s, Rect(cx - w / 2 + 0.24, TOP + 3.38, w - 0.48, 1.66))
        s.text(cx - w / 2 + 0.12, BOTTOM - 1.02, w - 0.24, thread, 17.5, "ink", face="serif", align="center", lead=1.35, max_bottom=BOTTOM + 0.08)
