"""Cross-domain editorial asset pipeline: procedural cover/chapter plates, raster figure
harmonization (palette recoloring + white-background removal), and empirical evidence framing.
"""
from __future__ import annotations

import hashlib
import math
from collections.abc import Sequence
from pathlib import Path
from typing import Literal

import numpy as np
from PIL import Image, ImageDraw

from parchment_deck.engine import Slide
from parchment_deck.theme import PARCHMENT, Rect, Theme

PlateStyle = Literal["contour", "voronoi", "interference", "weave", "bauhaus"]

DEFAULT_RECOLOR_PALETTE: list[tuple[str, str]] = [
    ("#1ba4e6", "baseline"),  # bright cyan/blue -> editorial baseline
    ("#2563eb", "baseline"),  # saturated blue -> editorial baseline
    ("#f9c43f", "context"),   # bright yellow -> warm context
    ("#874ba0", "subject"),   # purple -> subject accent
    ("#ef4444", "clay"),      # bright red -> clay
    ("#4caf6e", "verified"),  # bright green -> verified
]


def _hex_rgb(color: str) -> np.ndarray:
    c = color.removeprefix("#")
    return np.array([int(c[0:2], 16), int(c[2:4], 16), int(c[4:6], 16)], dtype=float)


def _seed_int(seed: int | str) -> int:
    if isinstance(seed, int):
        return seed & 0xFFFFFFFF
    return int.from_bytes(hashlib.blake2b(seed.encode("utf-8"), digest_size=4).digest(), "little")


def _apply_paper_grain(arr: np.ndarray, rng: np.random.Generator, strength: float = 5.5) -> Image.Image:
    noise = rng.normal(0.0, strength, size=arr.shape[:2] + (1,))
    return Image.fromarray(np.clip(arr + noise, 0, 255).astype(np.uint8), mode="RGB")


def generate_plate(
    style: PlateStyle = "voronoi",
    *,
    seed: int | str = "editorial",
    size: int = 720,
    theme: Theme = PARCHMENT,
) -> Image.Image:
    """Generate a deterministic, print-textured editorial art plate in the active Theme's palette.

    Use for cover art and chapter medallions when no domain photography or custom illustration exists.
    """
    rng = np.random.default_rng(_seed_int(seed))
    palette = [
        _hex_rgb(theme.bg),
        _hex_rgb(theme.surface_2),
        _hex_rgb(theme.pale_blue),
        _hex_rgb(theme.blue),
        _hex_rgb(theme.pale_orange),
        _hex_rgb(theme.orange),
        _hex_rgb(theme.clay),
        _hex_rgb(theme.pale_yellow),
        _hex_rgb(theme.yellow),
        _hex_rgb(theme.pale_green),
        _hex_rgb(theme.green),
    ]
    ink_rgb = _hex_rgb(theme.drawn)

    yy, xx = np.mgrid[0:size, 0:size]
    nx = (xx / size) * 2 - 1
    ny = (yy / size) * 2 - 1

    if style == "contour":
        # Smooth topographic heightfield with mineral color bands and crisp isolines
        field = np.zeros((size, size), dtype=float)
        for _ in range(7):
            cx, cy = rng.uniform(-0.85, 0.85, 2)
            sigma = rng.uniform(0.28, 0.72)
            amp = rng.uniform(-1.0, 1.2)
            field += amp * np.exp(-((nx - cx) ** 2 + (ny - cy) ** 2) / (2 * sigma**2))
        field = (field - field.min()) / max(field.max() - field.min(), 1e-6)
        band_colors = np.array([palette[0], palette[2], palette[3], palette[9], palette[7], palette[8], palette[4], palette[5], palette[6]])
        levels = 9
        scaled = field * levels
        idx = np.clip(scaled.astype(int), 0, levels - 1)
        canvas = band_colors[idx].copy()
        # crisp contour isolines
        frac = scaled - np.floor(scaled)
        line_mask = (frac < 0.045) | (frac > 0.955)
        canvas[line_mask] = 0.65 * canvas[line_mask] + 0.35 * ink_rgb
        return _apply_paper_grain(canvas, rng)

    if style == "voronoi":
        # Organic botanical / cellular mosaic with warm rings and hairline cell borders
        n_pts = 26
        pts = rng.uniform(-0.95, 0.95, size=(n_pts, 2))
        dists = np.sqrt((nx[..., None] - pts[:, 0]) ** 2 + (ny[..., None] - pts[:, 1]) ** 2)
        order = np.argsort(dists, axis=-1)
        d0 = np.take_along_axis(dists, order[..., :1], axis=-1)[..., 0]
        d1 = np.take_along_axis(dists, order[..., 1:2], axis=-1)[..., 0]
        owner = order[..., 0]
        cell_palette = np.array([palette[2], palette[3], palette[4], palette[5], palette[6], palette[7], palette[8], palette[9], palette[1]])
        cell_col = cell_palette[rng.integers(0, len(cell_palette), size=n_pts)]
        canvas = cell_col[owner].copy()
        # subtle concentric ring inside each cell
        ring = np.abs(np.sin(d0 * 24.0)) < 0.08
        canvas[ring] = 0.82 * canvas[ring] + 0.18 * palette[0]
        # hairline cell walls
        edge = (d1 - d0) < 0.014
        canvas[edge] = 0.30 * canvas[edge] + 0.70 * ink_rgb
        return _apply_paper_grain(canvas, rng)

    if style == "interference":
        # Duotone wave interference pattern (systems, physics, energy, computation)
        field = np.zeros((size, size), dtype=float)
        for _ in range(4):
            cx, cy = rng.uniform(-0.9, 0.9, 2)
            freq = rng.uniform(10.0, 18.0)
            phase = rng.uniform(0, 2 * math.pi)
            r = np.sqrt((nx - cx) ** 2 + (ny - cy) ** 2)
            field += np.cos(freq * r + phase)
        field = (field - field.min()) / max(field.max() - field.min(), 1e-6)
        stops = np.array([palette[3], palette[2], palette[0], palette[7], palette[4], palette[5], palette[6]])
        pos = field * (len(stops) - 1)
        lo = np.clip(np.floor(pos).astype(int), 0, len(stops) - 2)
        frac = (pos - lo)[..., None]
        canvas = stops[lo] * (1 - frac) + stops[lo + 1] * frac
        nodal = np.abs(field - 0.5) < 0.012
        canvas[nodal] = 0.45 * canvas[nodal] + 0.55 * ink_rgb
        return _apply_paper_grain(canvas, rng)

    if style == "weave":
        # Bauhaus / textile geometric weave
        img = Image.new("RGB", (size, size), theme.bg)
        draw = ImageDraw.Draw(img)
        n = 8
        step = size / n
        fills = [theme.pale_blue, theme.blue, theme.pale_orange, theme.orange, theme.pale_yellow, theme.yellow, theme.surface_2, theme.pale_green]
        for r in range(n):
            for c in range(n):
                x0, y0 = int(c * step), int(r * step)
                x1, y1 = int((c + 1) * step), int((r + 1) * step)
                bg_c = fills[int(rng.integers(0, len(fills)))]
                draw.rectangle([x0, y0, x1, y1], fill=bg_c, outline=theme.drawn, width=2)
                fg_c = fills[int(rng.integers(0, len(fills)))]
                motif = int(rng.integers(0, 4))
                if motif == 0:
                    draw.pieslice([x0, y0, x1, y1], 0, 90, fill=fg_c, outline=theme.drawn, width=2)
                elif motif == 1:
                    draw.pieslice([x0, y0, x1, y1], 180, 270, fill=fg_c, outline=theme.drawn, width=2)
                elif motif == 2:
                    pad = int(step * 0.18)
                    draw.ellipse([x0 + pad, y0 + pad, x1 - pad, y1 - pad], fill=fg_c, outline=theme.drawn, width=2)
                else:
                    draw.polygon([(x0, y1), (x1, y0), (x1, y1)], fill=fg_c, outline=theme.drawn)
        return _apply_paper_grain(np.asarray(img, dtype=float), rng)

    # style == "bauhaus": architectural arcs & overlapping balanced blocks
    img = Image.new("RGB", (size, size), theme.surface_1)
    draw = ImageDraw.Draw(img)
    accents = [theme.blue, theme.pale_blue, theme.orange, theme.pale_orange, theme.yellow, theme.pale_yellow, theme.green, theme.clay]
    for _ in range(12):
        kind = int(rng.integers(0, 3))
        col = accents[int(rng.integers(0, len(accents)))]
        cx = int(rng.uniform(0.1, 0.9) * size)
        cy = int(rng.uniform(0.1, 0.9) * size)
        r = int(rng.uniform(0.14, 0.42) * size)
        if kind == 0:
            draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=col, outline=theme.drawn, width=3)
        elif kind == 1:
            start = int(rng.choice([0, 90, 180, 270]))
            draw.pieslice([cx - r, cy - r, cx + r, cy + r], start, start + 180, fill=col, outline=theme.drawn, width=3)
        else:
            w, h = int(rng.uniform(0.15, 0.55) * size), int(rng.uniform(0.08, 0.28) * size)
            draw.rectangle([cx - w // 2, cy - h // 2, cx + w // 2, cy + h // 2], fill=col, outline=theme.drawn, width=3)
    # delicate editorial grid overlay
    for k in range(1, 4):
        pos = int(k * size / 4)
        draw.line([(pos, 0), (pos, size)], fill=theme.drawn, width=1)
        draw.line([(0, pos), (size, pos)], fill=theme.drawn, width=1)
    return _apply_paper_grain(np.asarray(img, dtype=float), rng)


def harmonize_raster(
    source: Path | Image.Image,
    *,
    theme: Theme = PARCHMENT,
    palette: Sequence[tuple[str, str]] | None = None,
    remove_bg: bool = True,
    bg_thresh: int = 30,
) -> Image.Image:
    """Recolor a white-background technical/paper figure into the active editorial palette.

    Decomposes every pixel as a linear mixture of white, neutral ink, and the closest source accent,
    then re-synthesizes it using the theme's warm ink and semantic colors. Optionally removes the
    outer white margin via corner flood-fill so the figure floats cleanly on parchment slides.
    """
    img = Image.open(source) if isinstance(source, Path) else source
    data = np.asarray(img.convert("RGB"), dtype=float)
    absorbed = 255.0 - data
    grey = absorbed.mean(-1, keepdims=True) * np.ones(3)
    warm_ink = _hex_rgb(theme.ink)
    out = 255.0 - grey / 255.0 * (255.0 - warm_ink)

    mapping = list(palette) if palette is not None else list(DEFAULT_RECOLOR_PALETTE)
    mapping.append((theme.clay, theme.clay))

    best = np.full(data.shape[:2], 9.0 * 255.0)
    coloured = (data.max(-1) - data.min(-1)) > 18.0
    for old_hex, new_hex in mapping:
        old_rgb = _hex_rgb(old_hex)
        new_rgb = _hex_rgb(theme.resolve(new_hex)[0])
        basis = np.stack([255.0 - old_rgb, np.full(3, 255.0)], axis=1)
        mix = np.clip(absorbed @ np.linalg.pinv(basis).T, 0.0, None)
        error = np.linalg.norm(mix @ basis.T - absorbed, axis=-1)
        fits = coloured & (error < best)
        best[fits] = error[fits]
        out[fits] = (255.0 - mix @ np.stack([255.0 - new_rgb, 255.0 - warm_ink]))[fits]

    result = Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), mode="RGB")
    if remove_bg:
        rgba = result.convert("RGBA")
        w, h = rgba.size
        for corner in ((0, 0), (w - 1, 0), (0, h - 1), (w - 1, h - 1)):
            ImageDraw.floodfill(rgba, corner, (255, 255, 255, 0), thresh=bg_thresh)
        return rgba
    return result


def evidence_frame(
    s: Slide,
    source: Path | Image.Image,
    slot: Rect,
    *,
    crop: tuple[int, int, int, int] | None = None,
    border: bool = True,
    top_labels: Sequence[tuple[str, float]] = (),
    left_marks: Sequence[tuple[str, float]] = (),
    caption_text: str | None = None,
    label: str = "evidence",
) -> float:
    """Place an empirical figure/photo/screenshot inside `slot` with aligned lane/row callouts.

    `top_labels` is a sequence of (text, fraction_x in [0, 1]);
    `left_marks` is a sequence of (text, fraction_y in [0, 1]).
    Returns the bottom y coordinate of the rendered image.
    """
    top_pad = 0.62 if top_labels else 0.0
    left_pad = 1.35 if left_marks else 0.0
    bot_pad = 0.48 if caption_text else 0.0

    img = Image.open(source) if isinstance(source, Path) else source
    if crop:
        img = img.crop(crop)

    avail_w = max(slot.w - left_pad, 0.5)
    avail_h = max(slot.h - top_pad - bot_pad, 0.5)
    aspect = img.width / max(img.height, 1)
    draw_w = min(avail_w, avail_h * aspect)
    draw_h = draw_w / aspect
    ix = slot.x + left_pad + (avail_w - draw_w) / 2
    iy = slot.y + top_pad + (avail_h - draw_h) / 2

    bottom = s.picture(img, ix, iy, draw_w, label=label)
    if border:
        s.box(ix, iy, draw_w, draw_h, fill="none", edge="drawn", radius=0.0, lw=1.0, container=True)

    from parchment_deck.engine import wrap

    for text, fx in top_labels:
        cx = ix + fx * draw_w
        lw_box = 2.4
        lines = wrap(text, 16.0, False, lw_box, theme=s.theme)
        step = 16.0 * 1.2 / 72
        ty = iy - 0.10 - len(lines) * step
        s.text(cx - lw_box / 2, ty, lw_box, text, 16.0, "ink", align="center", lead=1.2)

    for text, fy in left_marks:
        my = iy + fy * draw_h
        s.text(slot.x, my - 0.14, left_pad - 0.14, text, 16.0, "ink", align="right", lead=1.2)

    if caption_text:
        s.text(ix, bottom + 0.12, draw_w, caption_text, 16.0, "ink2", align="center", lead=1.25, max_bottom=slot.bottom + 0.06)

    return bottom
