"""Reproducibly fetch and instantiate the SIL OFL 1.1 font bundle.

Downloads Newsreader, Inter Display, JetBrains Mono, Noto Serif SC, and Noto Sans SC from
upstream GitHub releases, subsets CJK faces to GB 2312 + Latin punctuation so PPTX files stay
compact and editable, and renames the CJK families so Windows PowerPoint uses the embedded
instances instead of thin system variable Noto fonts.
"""
from __future__ import annotations

import io
import urllib.request
import zipfile
from pathlib import Path

from fontTools import subset
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont

HERE = Path(__file__).resolve().parent
GOOGLE = "https://raw.githubusercontent.com/google/fonts/ba5b6e57f9ba58c967fbe54dafb5eaa12fcc77c9/ofl"
INTER = "https://github.com/rsms/inter/releases/download/v4.1/Inter-4.1.zip"

INSTANCES: dict[str, tuple[str, dict[str, int], str, str]] = {
    "Newsreader-Regular.ttf": ("newsreader/Newsreader%5Bopsz,wght%5D.ttf", {"opsz": 16, "wght": 400}, "Newsreader", "Regular"),
    "JetBrainsMono-Regular.ttf": ("jetbrainsmono/JetBrainsMono%5Bwght%5D.ttf", {"wght": 400}, "JetBrains Mono", "Regular"),
    "NotoSerifSC-Regular.ttf": ("notoserifsc/NotoSerifSC%5Bwght%5D.ttf", {"wght": 400}, "Noto Serif SC Deck", "Regular"),
    "NotoSansSC-Regular.ttf": ("notosanssc/NotoSansSC%5Bwght%5D.ttf", {"wght": 400}, "Noto Sans SC Deck", "Regular"),
    "NotoSansSC-Bold.ttf": ("notosanssc/NotoSansSC%5Bwght%5D.ttf", {"wght": 700}, "Noto Sans SC Deck", "Bold"),
}


def _fetch(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def _gb2312_codepoints() -> set[int]:
    pairs = (bytes((row, cell)) for row in range(0xA1, 0xF8) for cell in range(0xA1, 0xFF))
    base = {ord(c) for pair in pairs for c in pair.decode("gb2312", "ignore")}
    # Include ASCII, Latin-1 supplement, general punctuation, and common arrows/math operators
    return base | set(range(0x20, 0x7F)) | set(range(0xA0, 0x100)) | set(range(0x2010, 0x2027)) | set(range(0x2190, 0x219A)) | {0x2248, 0x2260, 0x2264, 0x2265}


def _rename_instance(font: TTFont, family: str, style: str) -> None:
    table = font["name"]
    for name_id in (16, 17, 21, 22, 25):
        table.removeNames(nameID=name_id)
    for name_id, value in {
        1: family,
        2: style,
        3: f"{family} {style}",
        4: f"{family} {style}",
        6: f"{family.replace(' ', '')}-{style}",
    }.items():
        table.removeNames(nameID=name_id)
        table.setName(value, name_id, 3, 1, 0x409)
    bold = style == "Bold"
    font["OS/2"].usWeightClass = 700 if bold else 400
    font["OS/2"].fsSelection = (font["OS/2"].fsSelection & ~0x61) | (0x20 if bold else 0x40)
    font["head"].macStyle = int(bold)


def fetch_fonts(dest: Path = HERE) -> list[Path]:
    """Download and build all bundled OFL fonts into `dest`."""
    dest.mkdir(parents=True, exist_ok=True)
    sources: dict[str, bytes] = {}
    written: list[Path] = []
    for filename, (rel_path, axes, family, style) in INSTANCES.items():
        folder = rel_path.partition("/")[0]
        if rel_path not in sources:
            sources[rel_path] = _fetch(f"{GOOGLE}/{rel_path}")
            (dest / f"{filename.partition('-')[0]}-OFL.txt").write_bytes(_fetch(f"{GOOGLE}/{folder}/OFL.txt"))
        font = TTFont(io.BytesIO(sources[rel_path]), recalcTimestamp=False)
        if folder.startswith("noto"):
            subsetter = subset.Subsetter(subset.Options(name_IDs=["*"], notdef_outline=True))
            subsetter.populate(unicodes=_gb2312_codepoints())
            subsetter.subset(font)
        font = instantiateVariableFont(font, axes)
        _rename_instance(font, family, style)
        out_path = dest / filename
        font.save(out_path)
        written.append(out_path)

    with zipfile.ZipFile(io.BytesIO(_fetch(INTER))) as archive:
        for style in ("Regular", "Bold", "Italic"):
            out_path = dest / f"InterDisplay-{style}.ttf"
            out_path.write_bytes(archive.read(f"extras/ttf/InterDisplay-{style}.ttf"))
            written.append(out_path)
        (dest / "InterDisplay-OFL.txt").write_bytes(archive.read("LICENSE.txt"))
    return written


if __name__ == "__main__":
    files = fetch_fonts()
    print(f"Fetched {len(files)} font files into {HERE}")
