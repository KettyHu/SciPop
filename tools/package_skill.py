#!/usr/bin/env python3
"""Package skill/scipop into the release asset users download.

Output: dist/scipop-skill-v<version>.zip containing a single top-level
folder `scipop/`, which is exactly what an AI agent runtime expects after
unzipping into its skills directory.

    python tools/package_skill.py           # build the zip
    python tools/package_skill.py --check   # verify contents only, no zip
"""

from __future__ import annotations

import argparse
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skill" / "scipop"
DIST = ROOT / "dist"

EXCLUDE_DIRS = {"__pycache__", ".git"}
EXCLUDE_SUFFIXES = {".pyc", ".pyo"}


def version() -> str:
    v = (ROOT / "VERSION").read_text(encoding="utf-8").strip()
    return v or "0.0.0"


def skill_files() -> list[Path]:
    out = []
    for p in SKILL.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(SKILL)
        if any(part in EXCLUDE_DIRS for part in rel.parts):
            continue
        if p.suffix in EXCLUDE_SUFFIXES:
            continue
        out.append(p)
    return sorted(out, key=lambda p: str(p.relative_to(SKILL)))


def main() -> int:
    ap = argparse.ArgumentParser(description="Build the SciPop skill release asset")
    ap.add_argument("--check", action="store_true", help="verify contents without writing a zip")
    ap.add_argument("--out-dir", default=str(DIST), help="output folder (default: dist/)")
    args = ap.parse_args()

    if not (SKILL / "SKILL.md").exists():
        print("error: skill/scipop/SKILL.md missing", file=sys.stderr)
        return 1

    files = skill_files()
    if not files:
        print("error: no files to package", file=sys.stderr)
        return 1

    names = {str(f.relative_to(SKILL)).replace("\\", "/") for f in files}
    missing = {"SKILL.md", "scripts/check_post.py"} - names
    if missing:
        print(f"error: package would miss {sorted(missing)}", file=sys.stderr)
        return 1

    if args.check:
        print(f"package check OK — {len(files)} files, version {version()}")
        for n in sorted(names):
            print(f"  {n}")
        return 0

    out_dir = Path(args.out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    out = out_dir / f"scipop-skill-v{version()}.zip"
    with zipfile.ZipFile(out, "w", compression=zipfile.ZIP_DEFLATED) as z:
        for f in files:
            arc = "scipop/" + str(f.relative_to(SKILL)).replace("\\", "/")
            z.write(str(f), arc)

    print(f"built {out} — {len(files)} files, {out.stat().st_size / 1024:.0f} KB")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
