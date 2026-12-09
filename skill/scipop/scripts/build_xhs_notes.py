#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build one .docx + one image folder per Xiaohongshu note.

Why this exists: a single Markdown bundle is hard to open and can't be handed
to someone who only wants note 3 with its pictures. This script turns the
bundle into a folder tree where each note owns its own Word file and its own
copies of every image that note uses.

Output shape
------------
    小红书-精油/
      01 原理篇 精油不是油/
        01 原理篇 精油不是油.docx
        配图/
          01_ph-03_成品花形蜡烛.jpg
          02_p007-1_光合作用示意.jpg
      02 提取篇 液体黄金/
        02 提取篇 液体黄金.docx
        配图/…

Usage
-----
    python build_xhs_notes.py -f xhs_notes.md -o 小红书-精油 \
        --manifest media/media_manifest.json --author "任课教师"

    # 单篇 md 也可以直接出
    python build_xhs_notes.py -f note1.md -o 某目录 --single

Notes are split on "## " headings (same rule as check_post.py --collection).
Sections named 发布排期 / 封面方案 / 说明 are skipped.
Supported image references, in first-appearance order:
  （配图：ph-03 成品花形蜡烛；p007-1 光合作用示意）   ← bundle style
  （图片：成品花形蜡烛｜@ph-03）                      ← article style
Every resolved image is copied into that note's 配图/ folder and embedded in
the .docx under a 配图 section, numbered in the same order as the folder.
"""

from __future__ import annotations

import argparse
import os
import re
import shutil
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import build_article_docx as art  # noqa: E402  (image styling helpers)
import check_post as cp  # noqa: E402  (collection splitter, same rule as linter)

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt
except ImportError:  # pragma: no cover
    sys.exit("need python-docx: python -m pip install python-docx pillow")

BAD_NAME = re.compile(r'[\\/:*?"<>|\n\r\t]+')
SKIP_SECTION = re.compile(r"^(发布排期|发布计划|封面方案|选题|说明|注意)")
TAG_LINE = re.compile(r"^(#[^\s#]+)(\s+#[^\s#]+)+\s*$")
FIELD = re.compile(r"^\*{0,2}(标题|作者|原创声明|建议发布|配图)\*{0,2}\s*[：:]\s*(.*)$")
PAREN_PIC = re.compile(r"^[（(]\s*配图\s*[：:]\s*(.+?)\s*[）)]\s*$")
STYLE_LINE = re.compile(r"^`?[A-H]\d?`?\s*[｜|]")  # 标题风格表残留


def safe_name(text: str, limit: int = 40) -> str:
    text = BAD_NAME.sub(" ", text).strip()
    text = re.sub(r"\s+", " ", text)
    return text[:limit].strip() or "笔记"


def clean_heading(heading: str) -> str:
    h = re.sub(r"^笔记\s*\d+\s*[｜|:：]\s*", "", heading.strip())
    return h or "笔记"


def clear_images(folder: str) -> int:
    """Drop old copies so a rebuild never leaves two versions of one picture."""
    if not os.path.isdir(folder):
        return 0
    removed = 0
    for name in os.listdir(folder):
        if os.path.splitext(name)[1].lower() in {".jpg", ".jpeg", ".png", ".webp"}:
            os.remove(os.path.join(folder, name))
            removed += 1
    return removed


def parse_note(heading: str, body: str) -> dict:
    note = {"heading": heading, "title": "", "author": "", "decl": "",
            "publish": "", "tags": "", "images": [], "paras": []}
    for raw in body.splitlines():
        s = raw.strip()
        if not s:
            continue
        if s.startswith("#") and TAG_LINE.match(s):
            note["tags"] = s
            continue
        pm = PAREN_PIC.match(s)
        if pm:
            note["images"].extend(parse_images(pm.group(1)))
            continue
        m = FIELD.match(s)
        if m:
            key, val = m.group(1), m.group(2).strip()
            if key == "标题":
                note["title"] = re.sub(r"^\*\*推荐\*\*\s*[：:]\s*", "", val).strip()
            elif key == "作者":
                note["author"] = val
            elif key == "原创声明":
                note["decl"] = val
            elif key == "建议发布":
                note["publish"] = val
            elif key == "配图":
                note["images"] = parse_images(val)
            continue
        if s.startswith("（图片：") or s.startswith("(图片："):
            note["images"].extend(parse_slots(s))
            continue
        if STYLE_LINE.match(s) or s.startswith("|"):
            continue
        note["paras"].append(s)
    if not note["title"]:
        note["title"] = clean_heading(heading)
    return note


def parse_images(val: str) -> list[tuple[str, str]]:
    """（配图：ph-03 成品花形蜡烛；p007-1 光合作用示意） → [(ref, desc)]"""
    val = val.strip().strip("（）()")
    val = re.sub(r"^配图\s*[：:]\s*", "", val)
    out: list[tuple[str, str]] = []
    for chunk in re.split(r"[；;]", val):
        chunk = chunk.strip()
        if not chunk:
            continue
        parts = chunk.split(None, 1)
        ref = parts[0].lstrip("@").strip()
        desc = parts[1].strip() if len(parts) > 1 else ref
        desc = re.sub(r"作封面$", "（封面）", desc)
        out.append((ref, desc))
    return out


def parse_slots(line: str) -> list[tuple[str, str]]:
    out = []
    for m in art.SLOT.finditer(line):
        out.append((m.group("ref").lstrip("@").strip(), m.group("desc").strip()))
    return out


def resolve_asset(ref: str) -> str | None:
    """manifest id / basename / stem（ph-03 → ph-03.jpeg）都能命中。"""
    path = art.resolve(ref)
    if path:
        return path
    low = ref.lower()
    for key, val in art.MEDIA.items():
        stem = os.path.splitext(os.path.basename(key))[0].lower()
        if low in (os.path.basename(key).lower(), stem):
            return val
    return None


def build_docx(note: dict, out_path: str, author: str) -> tuple[int, int, list[str]]:
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)
    normal = doc.styles["Normal"]
    normal.font.name = art.FONT
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), art.FONT)

    def para(text="", size=10.5, bold=False, color=(0x22, 0x22, 0x22),
             before=0, after=8, align=None):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(before)
        p.paragraph_format.space_after = Pt(after)
        if align is not None:
            p.alignment = align
        if text:
            art.set_font(p.add_run(text), size=size, bold=bold, color=color)
        return p

    def section(text):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(14)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.keep_with_next = True
        art.set_font(p.add_run(text), size=12.5, bold=True, color=(0x14, 0x5a, 0x40))

    para(note["title"], size=19, bold=True, color=(0x14, 0x14, 0x14), after=4,
         align=WD_ALIGN_PARAGRAPH.CENTER)
    para(clean_heading(note["heading"]), size=9, color=(0x8a, 0x8a, 0x8a), after=14,
         align=WD_ALIGN_PARAGRAPH.CENTER)

    for s in note["paras"]:
        art.body_text(doc, s)

    inserted = missing = 0
    miss_refs: list[str] = []
    if note["images"]:
        section(f"配图（{len(note['images'])} 张，见 配图 文件夹）")
        for idx, (ref, desc) in enumerate(note["images"], start=1):
            path = resolve_asset(ref)
            if not path or not os.path.exists(path):
                missing += 1
                miss_refs.append(ref)
                para(f"（缺图：{ref} {desc}）", size=9, color=(0x99, 0x99, 0x99))
                continue
            doc.add_picture(path, width=Cm(art.photo_width(path)))
            doc.paragraphs[-1].alignment = WD_ALIGN_PARAGRAPH.CENTER
            cap = para(f"图 {idx}｜{desc}", size=9, color=(0x88, 0x88, 0x88), after=10,
                       align=WD_ALIGN_PARAGRAPH.CENTER)
            cap.paragraph_format.keep_with_next = False
            inserted += 1

    if note["tags"]:
        section("标签")
        para(note["tags"])

    if note["publish"]:
        section("建议发布")
        para(note["publish"])

    section("作者与声明")
    para(f"作者：{author}", size=9.5, after=4)
    if note["decl"]:
        para(note["decl"], size=9.5, after=4)

    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    art.set_font(foot.add_run(f"小红书笔记 · {author}"), size=8.5, color=(0x99, 0x99, 0x99))

    for p in doc.paragraphs:
        if p.paragraph_format.line_spacing is None:
            p.paragraph_format.line_spacing = 1.45
    doc.save(out_path)
    return inserted, missing, miss_refs


def copy_images(note: dict, img_dir: str) -> tuple[int, list[str]]:
    os.makedirs(img_dir, exist_ok=True)
    clear_images(img_dir)
    copied = 0
    miss: list[str] = []
    for idx, (ref, desc) in enumerate(note["images"], start=1):
        path = resolve_asset(ref)
        if not path or not os.path.exists(path):
            miss.append(ref)
            continue
        ext = os.path.splitext(path)[1].lower() or ".jpg"
        target = os.path.join(img_dir, f"{idx:02d}_{safe_name(ref, 16)}_{safe_name(desc, 18)}{ext}")
        shutil.copy2(path, target)
        copied += 1
    return copied, miss


def split_notes(raw: str) -> list[tuple[str, str]]:
    """按「## 」切分，保留原篇名（不像 check_post 那样换成标题）。"""
    chunks = re.split(r"^\s*##\s+", raw.replace("\r\n", "\n"), flags=re.M)[1:]
    out: list[tuple[str, str]] = []
    for c in chunks:
        lines = c.split("\n")
        heading = lines[0].strip()
        body = "\n".join(lines[1:])
        looks_note = ("**标题**" in body) or ("标题：" in body) or len(body.strip()) > 80
        if not looks_note and SKIP_SECTION.match(heading):
            continue
        if SKIP_SECTION.match(heading):
            continue
        out.append((heading, body))
    return out


def run(src: str, out_root: str, author: str, collection: bool) -> int:
    raw = open(src, encoding="utf-8").read().replace("\r\n", "\n")
    if collection:
        chunks = split_notes(raw)
        if not chunks:
            chunks = [(os.path.splitext(os.path.basename(src))[0], raw)]
    else:
        m = re.search(r"^#\s+(.+)$", raw, re.M)
        chunks = [(m.group(1).strip() if m else os.path.splitext(os.path.basename(src))[0], raw)]

    os.makedirs(out_root, exist_ok=True)
    notes = imgs = miss_total = 0
    for i, (heading, body) in enumerate(chunks, start=1):
        note = parse_note(heading, body)
        label = safe_name(clean_heading(heading), 30)
        folder = os.path.join(out_root, f"{i:02d} {label}")
        os.makedirs(folder, exist_ok=True)
        docx_path = os.path.join(folder, f"{i:02d} {label}.docx")

        built, missing, miss_refs = build_docx(note, docx_path, author)
        copied, copy_miss = copy_images(note, os.path.join(folder, "配图"))

        notes += 1
        imgs += copied
        miss_total += len(copy_miss)
        flag = "" if not copy_miss else f" · 缺图 {len(copy_miss)}：{', '.join(copy_miss[:4])}"
        print(f"{i:02d} {label} · {os.path.getsize(docx_path) // 1024} KB · "
              f"正文图 {built} · 配图文件夹 {copied}/{len(note['images'])}{flag}")

    print(f"完成 {notes} 篇 · 配图 {imgs} 张 · 缺图 {miss_total} · 输出 {out_root}")
    return 0 if not miss_total else 2


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="小红书笔记 → 每篇一个 docx + 一个配图文件夹")
    ap.add_argument("-f", "--file", required=True, help="笔记 md（合集或单篇）")
    ap.add_argument("-o", "--out", required=True, help="输出根目录，如 小红书-精油")
    ap.add_argument("--manifest", default=None, help="extract_media.py 产出的 media_manifest.json")
    ap.add_argument("--author", default="任课教师")
    ap.add_argument("--collection", action="store_true", help="强制按「## 」切分多篇")
    ap.add_argument("--single", action="store_true", help="强制按单篇处理")
    ap.add_argument("--require-media", action="store_true", help="有配图缺失时以退出码 3 失败")
    args = ap.parse_args(argv)

    n = art.load_media(args.manifest)
    if not n:
        print("warn: manifest 未加载，配图可能全部缺失", file=sys.stderr)
    collection = args.collection or (not args.single and raw_is_collection(args.file))
    code = run(args.file, args.out, args.author, collection)
    if args.require_media and code != 0:
        return 3
    return code


def raw_is_collection(path: str) -> bool:
    text = open(path, encoding="utf-8").read()
    return len(re.findall(r"^##\s+\S", text, re.M)) > 1


if __name__ == "__main__":
    sys.exit(main())
