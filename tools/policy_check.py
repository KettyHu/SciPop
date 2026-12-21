#!/usr/bin/env python3
"""Repository policy check — keeps the project honest and publishable.

Two things are enforced on every push:

1. Skill shape: skill/scipop/ must contain SKILL.md with valid frontmatter
   plus the reference / script / asset folders the pipeline depends on.
2. Content policy: no platform-growth tactics in any shipped text or code.
   SciPop teaches structure, compliance and readability — never how to
   game a feed.

Exit code 0 = clean, 1 = violation.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SKILL = ROOT / "skill" / "scipop"

REQUIRED = [
    "SKILL.md",
    "references/compliance.md",
    "references/checklist.md",
    "references/content-pack.md",
    "references/human-signal.md",
    "references/media-pipeline.md",
    "references/platform-specs.md",
    "references/prompts.md",
    "references/wechat.md",
    "references/xiaohongshu.md",
    "references/science-track.md",
    "references/literature-track.md",
    "references/short-video-editing.md",
    "assets/pack-template.md",
    "scripts/check_post.py",
    "scripts/check_tone.py",
    "scripts/check_references.py",
    "scripts/build_reference_excel.py",
    "scripts/build_content_pack.py",
    "scripts/build_article_docx.py",
    "scripts/extract_media.py",
]

# Terms that describe feed manipulation rather than content craft.
BANNED = [
    "涨粉", "刷量", "买量", "水军", "流量密码", "权重", "限流",
    "互赞", "爆款", "算法推荐", "养号", "蹭热点",
]

# A term inside a prohibition ("禁止水军") is a rule, not advocacy.
PROHIBITION_CUES = ("禁止", "不得", "杜绝", "拒绝", "反对", "不参与", "严禁", "打击", "不互动", "举报")

SCAN_SUFFIXES = {".md", ".py", ".yaml", ".yml", ".txt", ".json"}
SKIP_DIRS = {".git", "dist", "media", "__pycache__", ".venv"}
SKIP_FILES = {"tools/policy_check.py", "RELEASE_NOTES.md"}


def check_skill_shape(errors: list[str]) -> None:
    if not SKILL.is_dir():
        errors.append(f"missing skill folder: {SKILL}")
        return

    for rel in REQUIRED:
        if not (SKILL / rel).exists():
            errors.append(f"missing required file: skill/scipop/{rel}")

    skill_md = SKILL / "SKILL.md"
    if skill_md.exists():
        text = skill_md.read_text(encoding="utf-8")
        if not text.startswith("---"):
            errors.append("SKILL.md must start with YAML frontmatter")
        fm = text.split("---", 2)[1] if text.count("---") >= 2 else ""
        if "name: scipop" not in fm:
            errors.append("SKILL.md frontmatter must declare name: scipop")
        if "description:" not in fm:
            errors.append("SKILL.md frontmatter must declare a description")
        if "display_name" not in fm:
            errors.append("SKILL.md frontmatter should carry metadata.display_name")


def iter_text_files():
    for p in ROOT.rglob("*"):
        if not p.is_file() or p.suffix.lower() not in SCAN_SUFFIXES:
            continue
        rel = p.relative_to(ROOT)
        if any(part in SKIP_DIRS for part in rel.parts):
            continue
        if str(rel).replace("\\", "/") in SKIP_FILES:
            continue
        yield p, rel


def check_content_policy(errors: list[str]) -> None:
    for p, rel in iter_text_files():
        try:
            text = p.read_text(encoding="utf-8")
        except UnicodeDecodeError:
            continue
        for term in BANNED:
            for m in re.finditer(re.escape(term), text):
                window = text[max(0, m.start() - 40):m.start() + 40]
                if any(cue in window for cue in PROHIBITION_CUES):
                    continue
                line = text.count("\n", 0, m.start()) + 1
                errors.append(f"banned term '{term}' at {rel}:{line}")


def main() -> int:
    errors: list[str] = []
    check_skill_shape(errors)
    check_content_policy(errors)

    if errors:
        print(f"policy check FAILED — {len(errors)} issue(s)")
        for e in errors:
            print(f"  - {e}")
        return 1

    files = sum(1 for _ in iter_text_files())
    print(f"policy check OK — skill shape valid, {files} text files clean of feed tactics")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

