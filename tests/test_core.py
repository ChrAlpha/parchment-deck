"""Unit and integration tests for engine, font embedding, cmap routing, linter, custom themes, layouts, and charts."""
from __future__ import annotations

import json
import zipfile
from pathlib import Path

import pytest
from pptx import Presentation

from parchment_deck import (
    PARCHMENT,
    Deck,
    DeckLintError,
    Rect,
    Section,
    Slide,
    Theme,
    assets,
    charts,
    glyphs,
    layouts,
    wrap,
)
from parchment_deck.fonts import split_font_runs


def test_theme_semantic_resolution():
    assert PARCHMENT.resolve("subject") == ("#e08057", True)
    assert PARCHMENT.resolve("baseline") == ("#557795", True)
    assert PARCHMENT.resolve("none") == ("none", True)
    assert PARCHMENT.resolve("#123456") == ("#123456", False)
    with pytest.raises(ValueError):
        PARCHMENT.resolve("not-a-color")


def test_rect_subdivision():
    r = Rect(1.0, 2.0, 10.0, 4.0)
    left, right = r.split_h(0.4, gap=1.0)
    assert pytest.approx(left.w) == 3.6
    assert pytest.approx(right.w) == 5.4
    assert pytest.approx(right.x - left.right) == 1.0
    cols = r.columns(4, gap=0.4)
    assert len(cols) == 4
    assert pytest.approx(cols[-1].right) == r.right


def test_wrap_cjk_punctuation_avoidance():
    lines = wrap("测试一段包含中文标点符号（例如括号）和句号的较长句子。", 18.0, False, 3.2)
    assert len(lines) >= 2
    for line in lines[1:]:
        assert not line.startswith(("，", "。", "）", "、"))


def test_cmap_driven_symbol_routing():
    runs = split_font_runs("A → B", "Newsreader", "Noto Serif SC Deck")
    assert any(text == "→" and font == "Noto Serif SC Deck" for text, font in runs)
    assert any("A" in text and font == "Newsreader" for text, font in runs)


def test_dual_target_build_and_eot_embedding(tmp_path: Path):
    def s01(s: Slide) -> None:
        s.frame(title="Hello → World", lede="Subtitle check", crumbs=("Test",))
        s.text(1.0, 2.5, 6.0, "Body text with arrow → and CJK 中文.", 18.0, "ink")
        glyphs.person(s, 10.0, 4.0, 1.0, "baseline")
        s.set_speech("Speaker note for slide one.")

    deck = Deck([Section("Main", [s01])], stem="sample", title="Sample Talk", lang="en")
    res = deck.build(tmp_path)
    assert res.pdf_path.exists() and res.pdf_path.stat().st_size > 1000
    assert res.pptx_path.exists() and res.pptx_path.stat().st_size > 100_000
    assert res.speech_path.exists()
    assert len(res.preview_paths) == 1
    assert res.report.ok

    with zipfile.ZipFile(res.pptx_path) as zf:
        names = zf.namelist()
        assert any(n.startswith("ppt/fonts/font") and n.endswith(".fntdata") for n in names)
        pres_xml = zf.read("ppt/presentation.xml").decode("utf-8")
        assert "embeddedFontLst" in pres_xml
        assert 'embedTrueTypeFonts="1"' in pres_xml

    prs = Presentation(res.pptx_path)
    assert len(prs.slides) == 1
    assert "Speaker note for slide one." in prs.slides[0].notes_slide.notes_text_frame.text


def test_linter_catches_all_rules_and_leaves_no_broken_pdf(tmp_path: Path):
    def s_bad(s: Slide) -> None:
        s.frame(
            title="This is an intentionally far too long single-line editorial title that will overflow the page content width completely",
            crumbs=("Lint",),
        )
        s.text(1.0, 2.2, 5.0, "Too small body text", 12.0, "#ff00ff")
        s.text(1.0, 2.8, 5.0, "Overlapping line A", 18.0, "ink")
        s.text(1.0, 2.82, 5.0, "Overlapping line B", 18.0, "ink")
        s.text(1.0, 3.6, 5.0, "Exceeds max_bottom", 18.0, "ink", max_bottom=3.7)
        s.text(14.5, 4.5, 4.0, "Out of right page bounds text", 18.0, "ink")
        s.text(1.0, 5.2, 13.0, " ".join(["word"] * 130), 16.0, "ink")

    deck = Deck([Section("Lint", [s_bad])], stem="bad", strict=True, strict_palette=True)
    with pytest.raises(DeckLintError) as exc:
        deck.build(tmp_path)

    codes = {issue.code for issue in exc.value.report.issues}
    assert "TITLE_OVERFLOW" in codes
    assert "FONT_TOO_SMALL" in codes
    assert "TEXT_TEXT_OVERLAP" in codes
    assert "TEXT_MAX_BOTTOM" in codes
    assert "TEXT_OUT_OF_BOUNDS" in codes
    assert "UNAPPROVED_COLOR" in codes
    assert "WORD_BUDGET_EXCEEDED" in codes
    assert "MISSING_SPEECH" in codes

    # Strict failure must not leave a broken or clobbered PDF/PPTX behind
    assert not (tmp_path / "bad.pdf").exists()
    assert not (tmp_path / "bad.pptx").exists()
    assert not (tmp_path / "bad.speech.md").exists()

    parsed = json.loads(exc.value.report.to_json())
    assert parsed["ok"] is False
    assert parsed["error_count"] >= 6


def test_linter_catches_text_graphic_overlap(tmp_path: Path):
    img = assets.generate_plate("contour", seed="t", size=200)

    def s_collide(s: Slide) -> None:
        s.frame(title="Collision Test", crumbs=("Lint",))
        s.picture(img, 2.0, 2.5, 3.0, label="plate")
        s.text(2.5, 3.5, 3.0, "Text colliding directly on top of picture", 18.0, "ink")
        s.set_speech("Note.")

    deck = Deck([Section("Lint", [s_collide])], stem="collide", strict=True)
    with pytest.raises(DeckLintError) as exc:
        deck.build(tmp_path)
    assert any(i.code == "TEXT_GRAPHIC_OVERLAP" for i in exc.value.report.errors)


def test_custom_theme_passes_strict_palette_across_all_layers(tmp_path: Path):
    ocean = Theme(
        name="ocean",
        bg="#f2f6fa",
        surface_1="#e6eef5",
        surface_2="#d9e5f0",
        border="#c3d3e3",
        border_strong="#a8bfd4",
        faint="#8ca4ba",
        grey="#647d94",
        muted="#486075",
        drawn="#33485c",
        ink2="#243545",
        ink="#111d29",
        clay="#c94a38",
        clay_deep="#a33829",
        orange="#d95b43",
        pale_orange="#f7d5cd",
        blue="#2a628f",
        pale_blue="#c2daed",
        yellow="#e6b84c",
        pale_yellow="#f7eac6",
        green="#236b52",
        pale_green="#c5e3d6",
        amber="#8a5a10",
        beige="#d4dce3",
    )

    def s01_cover(s: Slide) -> None:
        plate = assets.generate_plate("contour", seed="ocean", size=360, theme=ocean)
        layouts.cover_split(s, name="Ocean Theme", subtitle="Custom palette test", occasion="2026", art=plate)
        s.set_speech("Cover note.")

    def s02_mixed(s: Slide) -> None:
        plate = assets.generate_plate("weave", seed="ocean-ev", size=320, theme=ocean)
        layouts.split_compare(
            s,
            title="Custom Theme Compliance",
            left_head="Glyphs & Evidence",
            right_head="Charts",
            left=lambda sl, r: (
                glyphs.server(sl, r.x + 1.0, r.y + 0.9, 0.8, 0.9),
                glyphs.badge(sl, r.x + 3.6, r.y + 0.7, "Verified", "verified"),
                assets.evidence_frame(sl, plate, Rect(r.x, r.y + 1.7, r.w, r.h - 1.8), caption_text="Ocean evidence"),
            ),
            right=lambda sl, r: (
                charts.horizontal_bars(sl, Rect(r.x, r.y, r.w, r.h * 0.45), [("Base", 42, "baseline"), ("New", 88, "subject")], max_value=100),
                charts.heatmap_matrix(sl, Rect(r.x, r.y + r.h * 0.50, r.w, r.h * 0.50), ["A", "B"], [[1.0, 0.75], [0.75, 1.0]]),
            ),
            takeaway="Every higher layer resolves colors dynamically through s.theme.",
        )
        s.set_speech("Mixed custom theme slide.")

    res = Deck([Section("Ocean", [s01_cover, s02_mixed])], stem="ocean", theme=ocean, strict=True, strict_palette=True).build(tmp_path)
    assert res.report.ok
    assert not res.report.errors


def test_loop_architecture_short_steps_and_multiline_line_chart(tmp_path: Path):
    def s_loop(s: Slide) -> None:
        layouts.loop_architecture(
            s,
            top_cards=[
                ("A", "Sub A", "Note A", None, False),
                ("B", "Sub B", "Note B", None, True),
            ],
            operators=("→",),
            loop_head="Short 3-step loop",
            loop_steps=[
                ("Plan", lambda sl, r: glyphs.GLYPHS["agent_badge"](sl, r.cx, r.cy, 0.72)),
                ("Execute", lambda sl, r: glyphs.terminal(sl, r.cx, r.cy, 0.76)),
                ("Check", lambda sl, r: glyphs.state_mark(sl, r.cx, r.cy, 0.56, "verified")),
            ],
            title="Three-step loop works without explicit loop_range",
        )
        s.set_speech("Loop speech.")

    def s_lines(s: Slide) -> None:
        s.frame(title="Multi-line End Labels & Crowded Annotations", crumbs=("Charts",))
        charts.line_chart(
            s,
            Rect(0.8, 2.2, 14.0, 5.4),
            ["2022", "2024", "2026", "2028"],
            [
                ("Very Long Series Name Alpha", [90, 75, 62, 60], "subject", 2.8),
                ("Very Long Series Name Beta", [85, 78, 66, 59], "baseline", 1.8),
            ],
            y_max=100,
            unit="%",
            annotate_series="Very Long Series Name Alpha",
        )
        s.set_speech("Line chart speech.")

    res = Deck([Section("Edge", [s_loop, s_lines])], stem="edge", strict=True, strict_palette=True).build(tmp_path)
    assert res.report.ok
