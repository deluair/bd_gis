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
    re.compile(r"~/"),
    re.compile(r"CloudStorage"),
    re.compile(r"UniversityofTennessee"),
    re.compile(r"@gmail\.com"),
    re.compile(r"tailscale", re.IGNORECASE),
    re.compile(r"ovh\.us", re.IGNORECASE),
    re.compile(r"40\.160\."),
    re.compile(r"\b(?:agentbox\d*|dulalm[45]|macmini)\b", re.IGNORECASE),
    re.compile(r"gen-lang-client-"),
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


def test_no_hardcoded_personal_paths_or_secrets_in_sources_and_docs():
    skip_dirs = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "outputs", "local_data"}
    skip_files = {pathlib.Path("tests/test_repo_hygiene.py"), pathlib.Path("scripts/verify.sh")}
    files = sorted(
        p for p in ROOT.rglob("*")
        if p.is_file()
        and p.suffix in {".py", ".md", ".yml", ".yaml", ".toml", ".txt"}
        and not any(part in skip_dirs for part in p.relative_to(ROOT).parts)
        and p.relative_to(ROOT) not in skip_files
    )
    hits = []
    for path in files:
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
