"""Tests for SVG style normalization, CSS units, procedural art plates, raster harmonization, and contact sheets."""
from __future__ import annotations

from pathlib import Path

import numpy as np
import pytest
from PIL import Image, ImageDraw

from parchment_deck import (
    PARCHMENT,
    Deck,
    DeckLintError,
    Label,
    Section,
    Slide,
    assets,
    build_contact_sheets,
    parse_svg_string,
)
from parchment_deck.svg import normalize_item_colors

SAMPLE_SVG = """
<svg viewBox="0 0 200 100" xmlns="http://www.w3.org/2000/svg">
  <rect x="10" y="10" width="80" height="80" rx="8" fill="#2563eb" stroke="#000000" stroke-width="2"/>
  <circle cx="150" cy="50" r="30" fill="#ef4444" stroke="#111111" stroke-width="2"/>
  <text x="50" y="55" font-size="16" text-anchor="middle" fill="#ffffff">Node A</text>
</svg>
"""


def test_svg_parse_and_normalize(tmp_path: Path):
    doc = parse_svg_string(SAMPLE_SVG)
    assert doc.viewbox == (0.0, 0.0, 200.0, 100.0)
    assert len(doc.items) == 3

    def s_ok(s: Slide) -> None:
        s.frame(title="SVG Normalization", crumbs=("Assets",))
        placed = s.svg_figure(SAMPLE_SVG, 2.0, 2.5, 6.0, labels={"Node A": Label("Mapped Node")}, normalize=True)
        assert placed.bottom > 4.0
        s.set_speech("Normalized SVG renders cleanly.")

    res = Deck([Section("A", [s_ok])], stem="svg-ok", strict_palette=True).build(tmp_path)
    assert res.report.ok


def test_svg_recolor_is_preserved_under_normalize():
    fill, edge = normalize_item_colors(
        "#ff0000",
        "#000000",
        theme=PARCHMENT,
        recolor={"#ff0000": "clay", "#000000": "ink"},
        normalize=True,
    )
    assert fill == PARCHMENT.clay
    assert edge == PARCHMENT.ink


def test_svg_parses_standard_css_length_units():
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="100pt" height="80pt" viewBox="0 0 100 80">'
        '<rect x="10px" y="10pt" width="60pt" height="40mm" style="fill:#abcdef;stroke:#112233;stroke-width:2pt"/>'
        '<text x="20pt" y="30pt" font-size="12pt">Hi</text>'
        "</svg>"
    )
    doc = parse_svg_string(svg)
    assert len(doc.items) == 2
    assert pytest.approx(doc.items[0].lw, rel=1e-3) == 2.0 * 96.0 / 72.0
    assert pytest.approx(doc.items[1].size, rel=1e-3) == 12.0 * 96.0 / 72.0


def test_svg_missing_label_fails_strict(tmp_path: Path):
    def s_missing(s: Slide) -> None:
        s.frame(title="SVG Missing Label", crumbs=("Assets",))
        s.svg_figure(SAMPLE_SVG, 2.0, 2.5, 6.0, labels={}, normalize=True)
        s.set_speech("Missing label should fail.")

    with pytest.raises(DeckLintError) as exc:
        Deck([Section("A", [s_missing])], stem="svg-fail").build(tmp_path)
    assert any(i.code == "SVG_MISSING_LABELS" for i in exc.value.report.errors)


@pytest.mark.parametrize("style", ["contour", "voronoi", "interference", "weave", "bauhaus"])
def test_procedural_plates_are_deterministic(style: str):
    a = assets.generate_plate(style, seed="same-seed", size=180)
    b = assets.generate_plate(style, seed="same-seed", size=180)
    c = assets.generate_plate(style, seed="other-seed", size=180)
    assert a.size == (180, 180)
    assert np.array_equal(np.asarray(a), np.asarray(b))
    assert not np.array_equal(np.asarray(a), np.asarray(c))


def test_harmonize_raster_removes_white_background_and_recolors():
    img = Image.new("RGB", (120, 120), "#ffffff")
    draw = ImageDraw.Draw(img)
    draw.rectangle([30, 30, 90, 90], fill="#1ba4e6", outline="#000000", width=3)

    out = assets.harmonize_raster(img, remove_bg=True)
    assert out.mode == "RGBA"
    assert out.getpixel((0, 0))[3] == 0
    r, g, b, a = out.getpixel((60, 60))
    assert a == 255
    assert abs(r - 85) < 15 and abs(g - 119) < 15 and abs(b - 149) < 15


def test_contact_sheet_generation(tmp_path: Path):
    previews = []
    for idx in range(1, 5):
        p = tmp_path / f"slide-{idx:02d}.png"
        Image.new("RGB", (320, 180), "#faf9f5").save(p)
        previews.append(p)
    sheets = build_contact_sheets(previews, tmp_path / "sheets", cols=2, rows=2, thumb_width=200)
    assert len(sheets) == 1
    assert sheets[0].exists()
