"""Bundled SIL OFL 1.1 fonts and deterministic Matplotlib / cmap registration."""
from __future__ import annotations

import logging
from functools import cache
from pathlib import Path

import matplotlib.pyplot as plt
from fontTools.ttLib import TTFont
from matplotlib import font_manager

FONTS_DIR = Path(__file__).resolve().parent
_REGISTERED = False


def bundled_font_paths() -> list[Path]:
    """Return sorted paths to all bundled TTF files."""
    return sorted(FONTS_DIR.glob("*.ttf"))


def ensure_fonts_registered(default_sans: tuple[str, str] = ("Inter Display", "Noto Sans SC Deck")) -> list[Path]:
    """Register only the bundled fonts into Matplotlib so rendering is machine-independent."""
    global _REGISTERED
    paths = bundled_font_paths()
    if not paths:
        raise FileNotFoundError(
            f"No bundled .ttf files found in {FONTS_DIR}. Run `pdeck fetch-fonts` to download them."
        )
    if not _REGISTERED:
        logging.getLogger("fontTools").setLevel(logging.ERROR)
        font_manager.fontManager.ttflist.clear()
        for font_path in paths:
            font_manager.fontManager.addfont(str(font_path))
        plt.rcParams.update(
            {
                "pdf.fonttype": 3,
                "font.family": list(default_sans),
                "text.hinting": "none",
            }
        )
        _REGISTERED = True
    return paths


@cache
def family_cmaps() -> dict[str, frozenset[int]]:
    """Map font family name -> union of Unicode codepoints supported by its bundled TTF files."""
    cmaps: dict[str, set[int]] = {}
    for path in bundled_font_paths():
        tt = TTFont(path)
        family = tt["name"].getDebugName(1) or ""
        cmap = tt.getBestCmap() or {}
        cmaps.setdefault(family, set()).update(cmap.keys())
        tt.close()
    return {family: frozenset(codes) for family, codes in cmaps.items()}


def split_font_runs(text: str, latin_family: str, fallback_family: str) -> list[tuple[str, str]]:
    """Split text into contiguous runs choosing `latin_family` where supported, else `fallback_family`.

    Prevents PowerPoint from silently pulling unembedded system fonts when a symbol (such as an arrow
    or math operator) is absent from the Latin display face.
    """
    if not text:
        return [("", latin_family)]
    latin_cmap = family_cmaps().get(latin_family)
    if not latin_cmap:
        return [(text, latin_family)]

    runs: list[tuple[str, str]] = []
    current_chars: list[str] = []
    current_font: str | None = None

    for ch in text:
        code = ord(ch)
        # CJK ranges always route via PowerPoint <a:ea>, while non-ASCII symbols missing
        # from the Latin cmap explicitly switch run.font.name to the embedded fallback font.
        is_cjk = (0x2E80 <= code <= 0x9FFF) or (0xF900 <= code <= 0xFAFF) or (0xFF00 <= code <= 0xFFEF)
        target = latin_family if (is_cjk or code in latin_cmap or ch.isspace()) else fallback_family
        if current_font is None:
            current_font = target
            current_chars.append(ch)
        elif target == current_font:
            current_chars.append(ch)
        else:
            runs.append(("".join(current_chars), current_font))
            current_font = target
            current_chars = [ch]

    if current_chars and current_font is not None:
        runs.append(("".join(current_chars), current_font))
    return runs
