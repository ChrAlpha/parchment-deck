"""Wrap a TrueType file as Embedded OpenType (EOT) for PowerPoint font embedding."""
from __future__ import annotations

import struct
from pathlib import Path

from fontTools.ttLib import TTFont


def wrap(path: Path) -> tuple[str, str, bytes]:
    """Return (family, style, eot_bytes) for a TTF file.

    `style` is normalized to lower-case ('regular', 'bold', or 'italic').
    """
    data = path.read_bytes()
    font = TTFont(path)
    os2, names = font["OS/2"], font["name"]
    family, style, version, full = (names.getDebugName(i) or "" for i in (1, 2, 5, 4))
    panose = os2.panose
    header = struct.pack("<II", 0x00020002, 0)  # version 2.2, uncompressed, non-subset
    header += bytes(
        getattr(panose, key)
        for key in (
            "bFamilyType",
            "bSerifStyle",
            "bWeight",
            "bProportion",
            "bContrast",
            "bStrokeVariation",
            "bArmStyle",
            "bLetterForm",
            "bMidline",
            "bXHeight",
        )
    )
    header += struct.pack("<BBIHH", 1, style == "Italic", os2.usWeightClass, os2.fsType, 0x504C)
    header += struct.pack(
        "<6I",
        os2.ulUnicodeRange1,
        os2.ulUnicodeRange2,
        os2.ulUnicodeRange3,
        os2.ulUnicodeRange4,
        os2.ulCodePageRange1,
        os2.ulCodePageRange2,
    )
    header += struct.pack("<I16x", font["head"].checkSumAdjustment)
    for value in (family, style, version, full, ""):  # empty root string = unrestricted
        text = value.encode("utf-16-le")
        header += struct.pack("<HH", 0, len(text)) + text
    header += struct.pack("<IIHHII", 0x50475342, 0, 0, 0, 0, 0)
    return family, style.lower(), struct.pack("<II", len(header) + 8 + len(data), len(data)) + header + data
