"""End-to-end tests for CLI commands, both cross-domain example decks, and public-repo hygiene."""
from __future__ import annotations

import json
import re
from pathlib import Path

from parchment_deck.cli import main as cli_main

REPO_ROOT = Path(__file__).resolve().parent.parent


def test_cli_init_and_check_both_languages_including_quotes(tmp_path: Path):
    for lang, title in (("en", 'Demo "Quoted" \\ Title'), ("zh", '中文 "引号" 汇报')):
        ws = tmp_path / f"ws-{lang}"
        assert cli_main(["init", str(ws), "--lang", lang, "--title", title]) == 0
        assert (ws / "deck.py").exists()
        assert (ws / "sources" / "manifest.md").exists()
        assert (ws / "data" / "metrics.json").exists()
        assert cli_main(["check", str(ws / "deck.py"), "--strict-palette", "--json"]) == 0


def test_cli_art_harmonize_and_sheet(tmp_path: Path):
    plate_path = tmp_path / "plate.png"
    harm_path = tmp_path / "harm.png"
    assert cli_main(["art", str(plate_path), "--style", "weave", "--seed", "cli-test", "--size", "240"]) == 0
    assert plate_path.exists()
    assert cli_main(["harmonize", str(plate_path), str(harm_path), "--keep-bg"]) == 0
    assert harm_path.exists()

    prev_dir = tmp_path / "previews"
    prev_dir.mkdir()
    (prev_dir / "slide-01.png").write_bytes(plate_path.read_bytes())
    assert cli_main(["sheet", str(prev_dir), "-o", str(tmp_path / "sheets"), "--cols", "1", "--rows", "1"]) == 0
    assert (tmp_path / "sheets" / "sheet-01.png").exists()


def test_cli_build_strict_failure_emits_json_stderr(tmp_path: Path, capsys):
    bad_script = tmp_path / "bad_deck.py"
    bad_script.write_text(
        "from parchment_deck import Deck, Section, Slide\n"
        "def s01(s: Slide):\n"
        "    s.frame('Bad')\n"
        "    s.text(1.0, 2.5, 4.0, 'tiny', 11.0, 'ink')\n"
        "    s.set_speech('Note.')\n"
        "def build_deck():\n"
        "    return Deck([Section('A', [s01])], stem='bad')\n",
        encoding="utf-8",
    )
    out_dir = tmp_path / "out"
    code = cli_main(["build", str(bad_script), "-o", str(out_dir), "--json-report"])
    err = capsys.readouterr().err
    report = json.loads(err)
    assert code == 1
    assert report["ok"] is False
    assert report["error_count"] >= 1
    assert not (out_dir / "bad.pdf").exists()


def test_example_distributed_systems_builds_cleanly(tmp_path: Path, capsys):
    script = REPO_ROOT / "examples" / "distributed_systems" / "deck.py"
    code = cli_main(["build", str(script), "-o", str(tmp_path), "--strict-palette", "--sheet", "--json-report"])
    out = capsys.readouterr().out
    report = json.loads(out)
    assert code == 0, report
    assert report["ok"] is True
    assert report["error_count"] == 0
    assert (tmp_path / "distributed-systems.zh-CN.pdf").exists()
    assert (tmp_path / "distributed-systems.zh-CN.pptx").exists()
    assert (tmp_path / "distributed-systems.zh-CN.speech.md").exists()
    assert (tmp_path / "sheets" / "sheet-01.png").exists()


def test_example_climate_grid_builds_cleanly(tmp_path: Path, capsys):
    script = REPO_ROOT / "examples" / "climate_grid" / "deck.py"
    code = cli_main(["build", str(script), "-o", str(tmp_path), "--strict-palette", "--sheet", "--json-report"])
    out = capsys.readouterr().out
    report = json.loads(out)
    assert code == 0, report
    assert report["ok"] is True
    assert report["error_count"] == 0
    assert (tmp_path / "climate-grid.en.pdf").exists()
    assert (tmp_path / "climate-grid.en.pptx").exists()
    assert (tmp_path / "climate-grid.en.speech.md").exists()
    assert (tmp_path / "sheets" / "sheet-01.png").exists()


def test_public_repo_hygiene_no_local_paths_or_coauthor():
    """Verify no tracked text file leaks local user home paths, AI co-author lines, or unexpected copyright notices."""
    local_path_re = re.compile(r"/(?:home|Users)/[A-Za-z0-9._-]+/")
    coauthor_re = re.compile(r"(?im)^\s*co-authored-by:")
    copyright_symbol = "\u00a9"
    text_suffixes = {".py", ".md", ".toml", ".json", ".txt", ".yml", ".yaml"}
    offenders: list[str] = []

    for path in REPO_ROOT.rglob("*"):
        if any(part in {".git", ".venv", ".pytest_cache", ".ruff_cache", "dist", "__pycache__"} for part in path.parts):
            continue
        if not (path.is_file() and path.suffix in text_suffixes):
            continue
        rel = path.relative_to(REPO_ROOT)
        content = path.read_text(encoding="utf-8", errors="ignore")
        if local_path_re.search(content):
            offenders.append(f"{rel} contains a local user home path")
        if coauthor_re.search(content):
            offenders.append(f"{rel} contains a Co-Authored-By line")
        if copyright_symbol in content and not rel.name.endswith("-OFL.txt"):
            offenders.append(f"{rel} contains an unexpected copyright symbol")
    assert not offenders, "\n".join(offenders)
