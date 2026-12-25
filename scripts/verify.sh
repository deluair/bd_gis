#!/usr/bin/env bash
# Fast local verification suite for deluair/bd_gis (runs locally, $0 hosted CI).
# Checks: ruff lint + silent-except guard, AST syntax, offline pytest suite,
# privacy/path-leak/secret scan, and relative Markdown link integrity.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"

echo "=== [1/5] Ruff lint (ruff.toml + silent-except guard) ==="
if command -v ruff >/dev/null 2>&1; then
  RUFF=(ruff)
elif command -v uvx >/dev/null 2>&1; then
  RUFF=(uvx ruff)
else
  echo "ERROR: neither ruff nor uvx found in PATH" >&2
  exit 1
fi
"${RUFF[@]}" check .
"${RUFF[@]}" check --select S110,S112 .

echo "=== [2/5] Python syntax check ==="
python3 - <<'PY'
import ast, pathlib
root = pathlib.Path(".")
files = sorted(
    p for p in root.rglob("*.py")
    if ".git" not in p.parts and ".venv" not in p.parts
)
for p in files:
    ast.parse(p.read_text(encoding="utf-8"), filename=str(p))
print(f"Syntax OK: {len(files)} Python files")
PY

echo "=== [3/5] Offline test suite (pytest) ==="
if command -v pytest >/dev/null 2>&1 && python3 -c "import pytest, numpy, ee" >/dev/null 2>&1; then
  pytest -q
elif command -v uv >/dev/null 2>&1; then
  uv run --python 3.12 --with pytest --with numpy --with earthengine-api pytest -q
else
  echo "ERROR: need pytest with numpy+earthengine-api, or uv in PATH" >&2
  exit 1
fi

echo "=== [4/5] Privacy, personal-path, and secret leak scan ==="
python3 - <<'PY'
import pathlib, re, sys

root = pathlib.Path(".")
skip_dirs = {".git", ".venv", "__pycache__", ".pytest_cache", ".ruff_cache", "outputs", "local_data"}
skip_files = {
    pathlib.Path("scripts/verify.sh"),
    pathlib.Path("tests/test_repo_hygiene.py"),
}
patterns = [
    ("macOS home path", re.compile(r"/Users/[A-Za-z0-9_.-]+")),
    ("Linux home path", re.compile(r"/home/[A-Za-z0-9_.-]+")),
    ("Tilde home path", re.compile(r"~/")),
    ("Windows drive path", re.compile(r"[A-Za-z]:\\\\Users\\\\")),
    ("CloudStorage path", re.compile(r"CloudStorage")),
    ("UTK personal path", re.compile(r"UniversityofTennessee")),
    ("Personal email", re.compile(r"[A-Za-z0-9._%+-]+@(?:gmail|yahoo|hotmail|outlook)\.com")),
    ("Internal host/infra", re.compile(r"(?:tailscale|ovh\.us|40\.160\.|\b(?:agentbox\d*|dulalm[45]|macmini)\b)", re.IGNORECASE)),
    ("Personal GCP project ID", re.compile(r"gen-lang-client-")),
    ("AWS access key", re.compile(r"AKIA[0-9A-Z]{16}")),
    ("GitHub token", re.compile(r"gh[pousr]_[A-Za-z0-9]{20,}")),
    ("Private key block", re.compile(r"BEGIN [A-Z ]*PRIVATE KEY")),
]

hits = []
scanned = 0
for p in sorted(root.rglob("*")):
    if not p.is_file():
        continue
    rel = p.relative_to(root)
    if any(part in skip_dirs for part in rel.parts) or rel in skip_files:
        continue
    if p.suffix.lower() in {".png", ".jpg", ".jpeg", ".gif", ".pdf", ".tif", ".zip", ".gz", ".pyc"}:
        continue
    scanned += 1
    try:
        text = p.read_text(encoding="utf-8")
    except UnicodeDecodeError:
        continue
    for lineno, line in enumerate(text.splitlines(), 1):
        for label, pat in patterns:
            if pat.search(line):
                hits.append(f"{rel}:{lineno}: [{label}] {line.strip()[:100]}")

if hits:
    print("FAIL: privacy/path/secret leaks detected:")
    for h in hits:
        print(" ", h)
    sys.exit(1)
print(f"Privacy/secret scan clean across {scanned} text files")
PY

echo "=== [5/5] Relative Markdown link check ==="
python3 - <<'PY'
import pathlib, re, sys

root = pathlib.Path(".")
md_files = [root / "README.md", root / "CLAUDE.md", root / "docs" / "CODEBASE_LEDGER.md"]
broken = []
checked = 0
for md in md_files:
    if not md.exists():
        continue
    text = md.read_text(encoding="utf-8")
    for label, target in re.findall(r"\[([^\]]+)\]\(([^)]+)\)", text):
        if target.startswith(("http://", "https://", "#", "mailto:")):
            continue
        checked += 1
        rel_target = target.split("#")[0]
        if not (md.parent / rel_target).exists():
            broken.append(f"{md.relative_to(root)} -> {target} ({label})")

if broken:
    print("FAIL: broken relative links:")
    for b in broken:
        print(" ", b)
    sys.exit(1)
print(f"Markdown links OK ({checked} relative links verified)")
PY

echo "ALL CHECKS PASSED"
