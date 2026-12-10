#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""release_notes.py — turn one CHANGELOG section into a GitHub Release body.

The Release body used to be a fixed sentence, so a reader landing on the
release page learned the version number and nothing else. This script reads the
entry for the version being tagged and appends the install steps, so the page
says what actually changed.

Usage:
    python tools/release_notes.py --version 1.3.9 --out RELEASE_NOTES.md
    python tools/release_notes.py --selftest

Exit codes: 0 wrote the body, 1 no section for that version, 2 cannot read.
Standard library only.
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

TOOL = "scipop-release-notes"
VERSION = "1.0"
REPO = "https://github.com/KettyHu/SciPop"


def extract_section(text: str, version: str):
    """Body of `## [version]`, up to the next `## [`, without the heading."""
    pat = re.compile(r"^##\s*\[v?%s\][^\n]*\n(.*?)(?=^##\s*\[|\Z)"
                     % re.escape(version), re.S | re.M)
    m = pat.search(text)
    if not m:
        return None
    body = re.sub(r"\n\s*-{3,}\s*$", "", m.group(1).strip()).strip()
    return body or None


def build_body(section: str, version: str) -> str:
    return (
        f"## SciPop v{version}\n\n"
        f"{section}\n\n"
        "---\n\n"
        f"**Install · 安装**\n\n"
        f"1. Download `scipop-skill-v{version}.zip` below. 下载下面的 zip。\n"
        "2. Unzip: one folder, `scipop/`, holding `SKILL.md` and everything it needs. "
        "解压得到一个 `scipop/` 目录。\n"
        "3. Drop that folder into your agent's skills directory and restart. "
        "整个放进技能目录，重启后直接说人话。\n\n"
        f"Every change, one page · 全部版本：[CHANGELOG.md]({REPO}/blob/main/CHANGELOG.md) "
        f"· [site]({REPO.replace('github.com', 'kettyhu.github.io')}/)\n"
    )


def selftest() -> int:
    checks, fails = [], 0

    def expect(name, cond):
        nonlocal fails
        checks.append((name, bool(cond)))
        if not cond:
            fails += 1

    text = ("# Changelog\n\n## [Unreleased]\n\n- none\n\n"
            "## [2.0.0] — 2026-01-02\n\n- New thing.\n\n---\n\n"
            "## [1.0.0] — 2026-01-01\n\n- Old thing.\n")

    expect("finds the requested section", (extract_section(text, "1.0.0") or "").strip() == "- Old thing.")
    expect("stops at the next heading", "Old thing" not in (extract_section(text, "2.0.0") or "Old thing"))
    expect("drops a trailing rule", not (extract_section(text, "2.0.0") or "").rstrip().endswith("---"))
    expect("missing version returns None", extract_section(text, "9.9.9") is None)
    body = build_body(extract_section(text, "2.0.0"), "2.0.0")
    expect("body carries version and install line",
           "v2.0.0" in body and "scipop-skill-v2.0.0.zip" in body)

    print(f"{TOOL} v{VERSION} selftest")
    for name, ok in checks:
        print(("  ok   " if ok else "  FAIL ") + name)
    print(("PASS" if not fails else "FAIL") + f" · {len(checks)} 条断言")
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build a Release body from the CHANGELOG")
    ap.add_argument("--version", help="x.y.z being released (the tag is v<version>)")
    ap.add_argument("--changelog", default="CHANGELOG.md")
    ap.add_argument("--out", default="RELEASE_NOTES.md")
    ap.add_argument("--selftest", action="store_true")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    if not a.version:
        print("--version is required")
        return 2

    src = Path(a.changelog)
    if not src.exists():
        print(f"changelog not found: {src}")
        return 2
    section = extract_section(src.read_text(encoding="utf-8"), a.version)
    if not section:
        print(f"no CHANGELOG section for {a.version}; refusing to publish a silent release")
        return 1
    body = build_body(section, a.version)
    Path(a.out).write_text(body, encoding="utf-8")
    print(f"{TOOL}: wrote {a.out} ({len(body)} chars) for v{a.version}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
