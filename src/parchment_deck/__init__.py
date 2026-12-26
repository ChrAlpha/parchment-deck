"""Parchment Deck: editorial warm-parchment dual-target (PDF + native editable PPTX) slide engine."""
from __future__ import annotations

from parchment_deck import assets, charts, glyphs, layouts
from parchment_deck.engine import (
    BuildResult,
    Deck,
    Label,
    Placed,
    Section,
    Slide,
    polar,
    spoken_units,
    text_width,
    wrap,
)
from parchment_deck.lint import DeckLintError, LintIssue, LintReport
from parchment_deck.sheet import build_contact_sheets
from parchment_deck.svg import SvgDocument, SvgItem, load_svg, parse_svg_string
from parchment_deck.theme import PARCHMENT, Rect, Theme

__all__ = [
    "BuildResult",
    "Deck",
    "DeckLintError",
    "Label",
    "LintIssue",
    "LintReport",
    "PARCHMENT",
    "Placed",
    "Rect",
    "Section",
    "Slide",
    "SvgDocument",
    "SvgItem",
    "Theme",
    "assets",
    "build_contact_sheets",
    "charts",
    "glyphs",
    "layouts",
    "load_svg",
    "parse_svg_string",
    "polar",
    "spoken_units",
    "text_width",
    "wrap",
]
