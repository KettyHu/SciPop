#!/usr/bin/env python3
"""SciPop CLI — one entry point for the science-classroom content engine.

Wraps the skill scripts so a teacher never has to remember six different
filenames. Everything here is standard library only; no install step.

Usage
-----
    python cli/scipop.py doctor
    python cli/scipop.py lint -p wechat -f article.md
    python cli/scipop.py tone -p wechat -f article.md --json
    python cli/scipop.py media --course slides.pdf --photos ./photos --video ./clip.mp4 --out ./media
    python cli/scipop.py pack -f pack.md -o pack.docx --author "Dr. Li" --manifest media/media_manifest.json --require-media
    python cli/scipop.py article -f article.md -o article.docx
    python cli/scipop.py demo
    python cli/scipop.py selftest

Every command forwards its remaining flags to the underlying script, so
`python cli/scipop.py lint --help` shows the full linter contract.

Exit codes: 0 pass, 1 warnings, 2 errors (same as the underlying scripts).
"""

from __future__ import annotations

import argparse
import os
import subprocess
import sys
import tempfile
from pathlib import Path

SKILL_DIR_ENV = "SCIPOP_HOME"

# command -> script file, one-line purpose
COMMANDS = {
    "lint": ("check_post.py", "pre-publish compliance linter (79 rules)"),
    "tone": ("check_tone.py", "de-AI-tone linter (24 rules, diagnose only)"),
    "refs": ("check_references.py", "reference gate: draft citations vs reference manifest"),
    "pack": ("build_content_pack.py", "Markdown pack -> multi-section DOCX"),
    "article": ("build_article_docx.py", "single WeChat article -> DOCX with figures"),
    "notes": ("build_xhs_notes.py", "Xiaohongshu notes -> one folder per note (DOCX + images)"),
    "upgrade": ("upgrade_media.py", "re-pull course images from the original .pptx (keeps ids)"),
    "media": ("extract_media.py", "courseware pages at 200 dpi / photos / video frames -> media/ + manifest"),
    "polish": ("polish_images.py", "pixel-only image clean-up (levels, white balance, denoise, sharpen)"),
    "imagecheck": ("check_media.py", "media gate: provenance and resolution (7 rules)"),
    "exportimg": ("export_docx_images.py", "export a DOCX's pictures at original bytes (never re-encoded)"),
}

DEMO_MD = """# 光合作用这一节课，我们关灯十分钟

同学们好，这期把实验室里那盆绿萝搬到窗边又搬到储物柜，看看它到底靠什么吃饭。

## 一、先看课件说的三件事

光反应、暗反应、色素吸收峰。课件第 3 页那张吸收光谱图，绿光那一段是凹下去的——叶子把绿光反射掉，所以我们看见它是绿的。

## 二、实验：遮光与不遮光

两组叶片，一组套纸袋，一组照常。两小时后碘液检测，遮光那组没有蓝色。

## 三、结果与没做好的地方

第二组纸袋漏光，边缘有一圈淡蓝。下次用铝箔包边。

作者：任课教师
原创声明：本文为课程团队原创内容，转载请注明出处。
素材说明：图片均为课堂实拍与课件截图，未使用 AI 生成图片；课程课件为团队内部资料，禁止外传、禁止盗用。
"""


def skill_dir() -> Path:
    """Locate the bundled skill directory."""
    env = os.environ.get(SKILL_DIR_ENV)
    if env:
        p = Path(env).expanduser().resolve()
        if (p / "SKILL.md").exists():
            return p
        raise SystemExit(f"{SKILL_DIR_ENV} points to a folder without SKILL.md: {p}")

    here = Path(__file__).resolve().parent
    for candidate in (here.parent / "skill" / "scipop", here.parent.parent / "skill" / "scipop"):
        if (candidate / "SKILL.md").exists():
            return candidate

    raise SystemExit(
        "skill/scipop not found next to cli/. "
        f"Set {SKILL_DIR_ENV} to the skill folder, or run from the repo root."
    )


def version() -> str:
    """Single source of truth: the VERSION file at the repo root."""
    root = Path(__file__).resolve().parent.parent
    v = root / "VERSION"
    if v.exists():
        return v.read_text(encoding="utf-8").strip()
    return "0.0.0-dev"


def script_path(name: str) -> Path:
    p = skill_dir() / "scripts" / name
    if not p.exists():
        raise SystemExit(f"missing script: {p}")
    return p


def run_script(name: str, argv: list[str]) -> int:
    """Run a skill script in a child process and mirror its exit code."""
    cmd = [sys.executable, str(script_path(name))] + list(argv)
    return subprocess.call(cmd)


def cmd_doctor() -> int:
    sd = skill_dir()
    print(f"python      : {sys.version.split()[0]} ({sys.executable})")
    ok_py = sys.version_info >= (3, 9)
    print(f"skill dir   : {sd}")
    print(f"skill entry : {(sd / 'SKILL.md').stat().st_size} bytes SKILL.md")

    scripts = sorted((sd / "scripts").glob("*.py"))
    print(f"scripts     : {len(scripts)}")
    for s in scripts:
        print(f"              {s.name}")

    refs = sorted((sd / "references").glob("*.md"))
    print(f"references  : {len(refs)}")

    third_party = []
    for s in scripts:
        text = s.read_text(encoding="utf-8")
        for mod in ("docx", "PIL", "pptx", "fitz", "requests"):
            if f"import {mod}" in text or f"from {mod} " in text:
                third_party.append(f"{s.name} -> {mod}")
    if third_party:
        print("optional imports found:")
        for t in third_party:
            print(f"              {t}")
    else:
        print("deps        : standard library only")

    print("status      : " + ("OK" if ok_py else "python 3.9+ required"))
    return 0 if ok_py else 2


def cmd_selftest() -> int:
    rc_lint = run_script("check_post.py", ["--selftest"])
    rc_tone = run_script("check_tone.py", ["--selftest"])
    rc_refs = run_script("check_references.py", ["--selftest"])
    ok = rc_lint == 0 and rc_tone == 0 and rc_refs == 0
    print("\nselftest: " + ("all green" if ok else "FAILED"))
    return 0 if ok else 2


def cmd_demo() -> int:
    with tempfile.TemporaryDirectory() as td:
        md = Path(td) / "demo-note.md"
        md.write_text(DEMO_MD, encoding="utf-8")
        print(f"demo file: {md}\n")
        print("== compliance ==")
        rc1 = run_script("check_post.py", ["-p", "wechat", "-f", str(md)])
        print("\n== de-AI tone ==")
        rc2 = run_script("check_tone.py", ["-p", "wechat", "-f", str(md)])
        print(f"\ndemo exit: compliance={rc1} tone={rc2}")
        return 2 if max(rc1, rc2) >= 2 else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="scipop",
        description="SciPop — turn a science lesson into publish-ready posts.",
        epilog="Run `scipop <command> --help` for the full flag list of each step.",
    )
    sub = parser.add_subparsers(dest="command")

    sub.add_parser("doctor", help="check python, skill folder and scripts")
    sub.add_parser("selftest", help="run all script selftests")
    sub.add_parser("demo", help="lint a bundled sample article (no files needed)")

    for name, (_, desc) in COMMANDS.items():
        sub.add_parser(name, help=desc, add_help=False)

    return parser


def main(argv: list[str] | None = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)

    if not argv or argv[0] in {"-h", "--help", "help"}:
        build_parser().print_help()
        return 0
    if argv[0] in {"-v", "--version"}:
        print(f"scipop {version()}")
        return 0

    command, rest = argv[0], argv[1:]

    if command == "doctor":
        return cmd_doctor()
    if command == "selftest":
        return cmd_selftest()
    if command == "demo":
        return cmd_demo()

    if command in COMMANDS:
        script, _ = COMMANDS[command]
        if rest and rest[0] in {"-h", "--help"}:
            return run_script(script, ["--help"])
        return run_script(script, rest)

    print(f"unknown command: {command}\n", file=sys.stderr)
    build_parser().print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
