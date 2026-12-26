"""Semantic design tokens, theme configuration, and 2D layout geometry."""
from __future__ import annotations

import re
from dataclasses import dataclass, field

W: float = 16.0
H: float = 9.0
MARGIN_X: float = 0.72
CONTENT_W: float = W - 2 * MARGIN_X
RIGHT: float = MARGIN_X + CONTENT_W
TOP: float = 1.98
BOTTOM: float = 8.26
MID_X: float = MARGIN_X + CONTENT_W / 2

_HEX_RE = re.compile(r"^#[0-9a-fA-F]{6}$")


@dataclass(frozen=True)
class Rect:
    """Axis-aligned rectangle in slide inches (origin top-left)."""

    x: float
    y: float
    w: float
    h: float

    @property
    def right(self) -> float:
        return self.x + self.w

    @property
    def bottom(self) -> float:
        return self.y + self.h

    @property
    def cx(self) -> float:
        return self.x + self.w / 2

    @property
    def cy(self) -> float:
        return self.y + self.h / 2

    def inset(self, dx: float = 0.0, dy: float | None = None) -> Rect:
        dy = dx if dy is None else dy
        return Rect(self.x + dx, self.y + dy, max(self.w - 2 * dx, 0.0), max(self.h - 2 * dy, 0.0))

    def pad(self, left: float = 0.0, top: float = 0.0, right: float = 0.0, bottom: float = 0.0) -> Rect:
        return Rect(self.x + left, self.y + top, max(self.w - left - right, 0.0), max(self.h - top - bottom, 0.0))

    def split_h(self, ratio: float = 0.5, gap: float = 0.0) -> tuple[Rect, Rect]:
        left_w = (self.w - gap) * ratio
        right_w = self.w - gap - left_w
        return Rect(self.x, self.y, left_w, self.h), Rect(self.x + left_w + gap, self.y, right_w, self.h)

    def split_v(self, ratio: float = 0.5, gap: float = 0.0) -> tuple[Rect, Rect]:
        top_h = (self.h - gap) * ratio
        bot_h = self.h - gap - top_h
        return Rect(self.x, self.y, self.w, top_h), Rect(self.x, self.y + top_h + gap, self.w, bot_h)

    def columns(self, n: int, gap: float = 0.0) -> list[Rect]:
        cw = (self.w - gap * (n - 1)) / n
        return [Rect(self.x + i * (cw + gap), self.y, cw, self.h) for i in range(n)]

    def rows(self, n: int, gap: float = 0.0) -> list[Rect]:
        rh = (self.h - gap * (n - 1)) / n
        return [Rect(self.x, self.y + i * (rh + gap), self.w, rh) for i in range(n)]


CONTENT_RECT = Rect(MARGIN_X, TOP, CONTENT_W, BOTTOM - TOP)


@dataclass(frozen=True)
class Theme:
    """Editorial warm-parchment palette and semantic visual grammar."""

    name: str = "parchment"

    # Surfaces & neutrals
    bg: str = "#faf9f5"
    surface_1: str = "#f5f4ed"
    surface_2: str = "#f0eee6"
    white: str = "#ffffff"
    border: str = "#dedcd1"
    border_strong: str = "#d1cfc5"
    faint: str = "#b0aea5"
    grey: str = "#87867f"
    muted: str = "#5e5d59"
    drawn: str = "#4d4c48"
    ink2: str = "#3d3d3a"
    ink: str = "#1f1e1d"

    # Semantic accent palette
    clay: str = "#d97757"
    clay_deep: str = "#ba5b3c"
    orange: str = "#e08057"
    pale_orange: str = "#fadfce"
    blue: str = "#557795"
    pale_blue: str = "#cbd9e5"
    yellow: str = "#f0d174"
    pale_yellow: str = "#f8f0c9"
    green: str = "#2f6857"
    pale_green: str = "#d5e3c2"
    amber: str = "#85600f"
    beige: str = "#dedcd1"

    # Typography & guardrails
    body_font_floor: float = 16.0
    word_budget_zh: int = 220
    word_budget_en: int = 120
    faces: dict[str, tuple[str, str]] = field(
        default_factory=lambda: {
            "sans": ("Inter Display", "Noto Sans SC Deck"),
            "serif": ("Newsreader", "Noto Serif SC Deck"),
            "mono": ("JetBrains Mono", "Noto Sans SC Deck"),
        }
    )

    def role_map(self) -> dict[str, str]:
        """Semantic role names mapped to hex colors."""
        return {
            # Semantic roles
            "subject": self.orange,
            "subject_accent": self.clay,
            "subject_text": self.clay_deep,
            "subject_pale": self.pale_orange,
            "baseline": self.blue,
            "baseline_pale": self.pale_blue,
            "context": self.yellow,
            "context_pale": self.pale_yellow,
            "verified": self.green,
            "verified_pale": self.pale_green,
            "in_progress": self.amber,
            "neutral": self.beige,
            # Direct token names
            "bg": self.bg,
            "surface_1": self.surface_1,
            "surface_2": self.surface_2,
            "white": self.white,
            "border": self.border,
            "border_strong": self.border_strong,
            "faint": self.faint,
            "grey": self.grey,
            "muted": self.muted,
            "drawn": self.drawn,
            "ink2": self.ink2,
            "ink": self.ink,
            "clay": self.clay,
            "clay_deep": self.clay_deep,
            "orange": self.orange,
            "pale_orange": self.pale_orange,
            "blue": self.blue,
            "pale_blue": self.pale_blue,
            "yellow": self.yellow,
            "pale_yellow": self.pale_yellow,
            "green": self.green,
            "pale_green": self.pale_green,
            "amber": self.amber,
            "beige": self.beige,
        }

    def palette_hexes(self) -> set[str]:
        return {v.lower() for v in self.role_map().values()}

    def resolve(self, color: str) -> tuple[str, bool]:
        """Resolve a semantic role name or hex color; returns (resolved_hex_or_none, is_in_palette)."""
        if color == "none":
            return "none", True
        roles = self.role_map()
        key = color.strip().lower()
        if key in roles:
            return roles[key].lower(), True
        if _HEX_RE.match(key):
            return key, key in self.palette_hexes()
        raise ValueError(f"Unknown color or semantic role: {color!r}")


PARCHMENT = Theme()

# Convenient module-level constants for default theme ergonomics
BG = PARCHMENT.bg
SURFACE_1 = PARCHMENT.surface_1
SURFACE_2 = PARCHMENT.surface_2
WHITE = PARCHMENT.white
BORDER = PARCHMENT.border
BORDER_STRONG = PARCHMENT.border_strong
FAINT = PARCHMENT.faint
GREY = PARCHMENT.grey
MUTED = PARCHMENT.muted
DRAWN = PARCHMENT.drawn
INK2 = PARCHMENT.ink2
INK = PARCHMENT.ink
CLAY = PARCHMENT.clay
CLAY_DEEP = PARCHMENT.clay_deep
ORANGE = PARCHMENT.orange
PALE_ORANGE = PARCHMENT.pale_orange
BLUE = PARCHMENT.blue
PALE_BLUE = PARCHMENT.pale_blue
YELLOW = PARCHMENT.yellow
PALE_YELLOW = PARCHMENT.pale_yellow
GREEN = PARCHMENT.green
PALE_GREEN = PARCHMENT.pale_green
AMBER = PARCHMENT.amber
BEIGE = PARCHMENT.beige
