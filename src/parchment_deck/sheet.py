"""Contact-sheet compositor for rapid visual QA by humans and multimodal agents."""
from __future__ import annotations

import math
from collections.abc import Sequence
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from parchment_deck.fonts import bundled_font_paths
from parchment_deck.theme import PARCHMENT, Theme


def _label_font(size: int) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in bundled_font_paths():
        if "JetBrainsMono" in path.name:
            return ImageFont.truetype(str(path), size=size)
    return ImageFont.load_default()


def build_contact_sheets(
    previews: Sequence[Path],
    out_dir: Path,
    *,
    cols: int = 3,
    rows: int = 3,
    thumb_width: int = 640,
    theme: Theme = PARCHMENT,
    stem: str = "sheet",
) -> list[Path]:
    """Tile per-slide preview PNGs into numbered contact-sheet PNGs."""
    paths = sorted(Path(p) for p in previews)
    if not paths:
        return []
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    per_sheet = cols * rows
    pad = 28
    header_h = 30
    with Image.open(paths[0]) as sample:
        thumb_h = round(thumb_width * sample.height / sample.width)

    sheet_w = pad + cols * (thumb_width + pad)
    sheet_h = pad + rows * (thumb_h + header_h + pad)
    font = _label_font(20)
    written: list[Path] = []

    for sheet_idx in range(math.ceil(len(paths) / per_sheet)):
        chunk = paths[sheet_idx * per_sheet : (sheet_idx + 1) * per_sheet]
        canvas = Image.new("RGB", (sheet_w, sheet_h), theme.surface_2)
        draw = ImageDraw.Draw(canvas)
        for i, p in enumerate(chunk):
            r, c = divmod(i, cols)
            x = pad + c * (thumb_width + pad)
            y = pad + r * (thumb_h + header_h + pad)
            with Image.open(p) as im:
                thumb = im.convert("RGB").resize((thumb_width, thumb_h), Image.Resampling.LANCZOS)
            draw.text((x + 4, y + 2), p.stem, fill=theme.ink, font=font)
            canvas.paste(thumb, (x, y + header_h))
            draw.rectangle([x, y + header_h, x + thumb_width - 1, y + header_h + thumb_h - 1], outline=theme.border_strong, width=2)
        out_path = out_dir / f"{stem}-{sheet_idx + 1:02d}.png"
        canvas.save(out_path, optimize=True)
        written.append(out_path)
    return written
