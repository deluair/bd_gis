"""Repository-wide AST, privacy, import-safety, and reference-count checks."""
import ast
import importlib
import pathlib
import re
import sys

import config as cfg
import health_risk
import slum_mapping

ROOT = pathlib.Path(__file__).resolve().parent.parent

LEAK_PATTERNS = [
    re.compile(r"/Users/"),
    re.compile(r"/home/[a-zA-Z0-9_.-]+/"),
    re.compile(r"CloudStorage"),
    re.compile(r"UniversityofTennessee"),
    re.compile(r"@gmail\.com"),
    re.compile(r"AKIA[0-9A-Z]{16}"),
    re.compile(r"BEGIN [A-Z ]*PRIVATE KEY"),
]


def test_all_python_files_parse_cleanly():
    py_files = sorted(
        p for p in ROOT.rglob("*.py")
        if ".git" not in p.parts and ".venv" not in p.parts
    )
    assert len(py_files) >= 50
    for path in py_files:
        ast.parse(path.read_text(encoding="utf-8"), filename=str(path))


def test_no_hardcoded_personal_paths_or_secrets_in_python_sources():
    py_files = sorted(
        p for p in ROOT.rglob("*.py")
        if ".git" not in p.parts and ".venv" not in p.parts and p.name != "test_repo_hygiene.py"
    )
    hits = []
    for path in py_files:
        text = path.read_text(encoding="utf-8")
        for pat in LEAK_PATTERNS:
            if pat.search(text):
                hits.append(f"{path.relative_to(ROOT)} matched {pat.pattern}")
    assert hits == [], f"Privacy/path leaks detected: {hits}"


def test_generate_chapter_thumbnails_imports_without_gee_or_fs_side_effects(monkeypatch):
    import ee

    init_called = []
    monkeypatch.setattr(ee, "Initialize", lambda *a, **kw: init_called.append((a, kw)))
    sys.modules.pop("generate_chapter_thumbnails", None)
    mod = importlib.import_module("generate_chapter_thumbnails")
    assert init_called == [], "ee.Initialize() must not execute at import time"
    assert mod.BD_BOUNDS is None


def test_reference_geography_counts_match_documentation():
    assert len(cfg.DIVISIONS) == 8
    assert len(cfg.NATIONAL_RIVERS) == 16
    assert len(cfg.NATIONAL_WETLANDS) == 19
    assert len(cfg.URBAN_CENTERS) == 10
    assert len(cfg.ECONOMIC_ZONES) == 7
    assert len(cfg.EXTREME_FLOOD_YEARS) == 8
    assert len(cfg.CYCLONE_LANDFALL_POINTS) == 8
    assert len(slum_mapping.KNOWN_SLUM_AREAS) == 12
    assert len(health_risk.ARSENIC_HOTSPOTS) == 8
