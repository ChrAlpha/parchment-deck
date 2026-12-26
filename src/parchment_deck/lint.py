"""Deterministic layout, typography, and palette linter with JSON diagnostics."""
from __future__ import annotations

import json
from dataclasses import asdict, dataclass, field
from typing import Literal

from parchment_deck.theme import H, W

Severity = Literal["error", "warning"]


@dataclass(frozen=True)
class LintIssue:
    slide: int
    code: str
    severity: Severity
    message: str
    bbox: tuple[float, float, float, float] | None = None
    detail: dict[str, object] = field(default_factory=dict)


@dataclass
class LintReport:
    issues: list[LintIssue] = field(default_factory=list)

    def add(
        self,
        slide: int,
        code: str,
        severity: Severity,
        message: str,
        bbox: tuple[float, float, float, float] | None = None,
        **detail: object,
    ) -> None:
        self.issues.append(LintIssue(slide=slide, code=code, severity=severity, message=message, bbox=bbox, detail=detail))

    @property
    def errors(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "error"]

    @property
    def warnings(self) -> list[LintIssue]:
        return [i for i in self.issues if i.severity == "warning"]

    @property
    def ok(self) -> bool:
        return not self.errors

    def to_dict(self) -> dict[str, object]:
        return {
            "ok": self.ok,
            "error_count": len(self.errors),
            "warning_count": len(self.warnings),
            "issues": [asdict(i) for i in self.issues],
        }

    def to_json(self, indent: int = 2) -> str:
        return json.dumps(self.to_dict(), ensure_ascii=False, indent=indent)

    def format_text(self) -> str:
        if not self.issues:
            return "Lint passed: 0 errors, 0 warnings."
        lines = [f"Lint report: {len(self.errors)} error(s), {len(self.warnings)} warning(s)"]
        for issue in self.issues:
            lines.append(f"  [{issue.severity.upper()}] slide {issue.slide:02d} ({issue.code}): {issue.message}")
        return "\n".join(lines)


class DeckLintError(RuntimeError):
    """Raised when strict rendering fails deterministic layout or style checks."""

    def __init__(self, report: LintReport):
        self.report = report
        super().__init__(report.format_text())


def check_slide_geometry(
    report: LintReport,
    slide_number: int,
    text_lines: list[tuple[float, float, float, float, str, bool]],
    graphics: list[tuple[float, float, float, float, str]],
) -> None:
    """Run boundary, pairwise text collision, and text-vs-graphic collision checks."""
    # 1. Page boundary checks
    for x0, y0, x1, y1, text, _meta in text_lines:
        if x0 < 0.05 or x1 > W - 0.05 or y0 < 0.0 or y1 > H:
            report.add(
                slide_number,
                "TEXT_OUT_OF_BOUNDS",
                "error",
                f"Text leaves page bounds ({x0:.2f}, {y0:.2f}, {x1:.2f}, {y1:.2f}): {text[:32]!r}",
                bbox=(x0, y0, x1, y1),
            )

    # 2. Pairwise text-text collision
    for i, (ax0, ay0, ax1, ay1, a, _) in enumerate(text_lines):
        for bx0, by0, bx1, by1, b, _ in text_lines[i + 1 :]:
            dx = min(ax1, bx1) - max(ax0, bx0)
            dy = min(ay1, by1) - max(ay0, by0)
            if dx >= 0.03 and dy >= 0.03:
                report.add(
                    slide_number,
                    "TEXT_TEXT_OVERLAP",
                    "error",
                    f"Texts {a[:22]!r} and {b[:22]!r} overlap ({dx:.2f}\" × {dy:.2f}\")",
                    bbox=(max(ax0, bx0), max(ay0, by0), min(ax1, bx1), min(ay1, by1)),
                )

    # 3. Non-meta text vs non-container graphic collision (pictures, icons)
    for tx0, ty0, tx1, ty1, text, is_meta in text_lines:
        if is_meta:
            continue
        for gx0, gy0, gx1, gy1, label in graphics:
            dx = min(tx1, gx1) - max(tx0, gx0)
            dy = min(ty1, gy1) - max(ty0, gy0)
            if dx >= 0.06 and dy >= 0.06:
                report.add(
                    slide_number,
                    "TEXT_GRAPHIC_OVERLAP",
                    "error",
                    f"Text {text[:24]!r} overlaps graphic {label!r} ({dx:.2f}\" × {dy:.2f}\")",
                    bbox=(max(tx0, gx0), max(ty0, gy0), min(tx1, gx1), min(ty1, gy1)),
                )
