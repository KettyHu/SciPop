#!/usr/bin/env python
# -*- coding: utf-8 -*-
"""Build a single-article .docx (公众号推文整篇) from a Markdown draft.

Unlike build_content_pack.py (five-part delivery pack), this renders one
article: title, summary, chaptered body, inline photos with captions, and
the declaration block at the end.

Usage
-----
    python build_article_docx.py -f 公众号-新版.md -o 公众号-新版.docx \
        --manifest media-新版/media_manifest.json --author "任课教师"

Image slots in the draft:  （图片：图注｜@素材id）
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys

try:
    from docx import Document
    from docx.enum.text import WD_ALIGN_PARAGRAPH
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError:  # pragma: no cover
    sys.exit("need python-docx: python -m pip install python-docx pillow")

SLOT = re.compile(r"（图片：(?P<desc>[^｜|）]*)[｜|](?P<ref>@[^）]+)）")
BOLD = re.compile(r"\*\*(.+?)\*\*")
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"}

MEDIA: dict[str, str] = {}
STATS = {"slots": 0, "inserted": 0, "missing": 0}
FONT = "微软雅黑"


def set_font(run, size=10.5, bold=False, color=(0x22, 0x22, 0x22)):
    run.font.size = Pt(size)
    run.bold = bold
    run.font.color.rgb = RGBColor(*color)
    run.font.name = FONT
    run._element.rPr.rFonts.set(qn("w:eastAsia"), FONT)


def load_media(path: str | None) -> int:
    if not path or not os.path.exists(path):
        print(f"warn: manifest not found ({path})", file=sys.stderr)
        return 0
    with open(path, "r", encoding="utf-8") as fh:
        body = json.load(fh)
    n = 0
    for item in body.get("items", []):
        p = item.get("abs") or item.get("file")
        if not p or not os.path.exists(p):
            print(f"warn: asset missing for {item.get('id')}", file=sys.stderr)
            continue
        MEDIA[item["id"]] = p
        MEDIA[os.path.basename(p)] = p
        n += 1
    return n


def resolve(ref: str) -> str | None:
    ref = ref.lstrip("@").strip()
    if ref in MEDIA:
        return MEDIA[ref]
    base = os.path.basename(ref)
    if base in MEDIA:
        return MEDIA[base]
    low = base.lower()
    for k, v in MEDIA.items():
        if os.path.basename(k).lower() == low:
            return v
    return None


DPI_FLOOR = 180          # below this a picture starts to look soft in Word
NARROWED: list[tuple[str, int, float]] = []


def photo_width(path: str) -> float:
    try:
        from PIL import Image
        with Image.open(path) as im:
            px = im.width
            ratio = im.width / im.height if im.height else 1.6
    except Exception:  # noqa: BLE001
        px, ratio = 0, 1.6
    if ratio < 0.85:
        target = 8.6
    elif ratio > 1.75:
        target = 14.0
    else:
        target = 12.5
    if not px:
        return target
    # 放大只会更糊：显示宽度不超过"原生像素 / 180 dpi"的物理宽度
    cap = px / DPI_FLOOR * 2.54
    if cap < target - 0.05:
        width = max(6.0, round(cap, 1))
        NARROWED.append((os.path.basename(path), px, width))
        return width
    return target


def add_rich(par, text):
    pos = 0
    for m in BOLD.finditer(text):
        if m.start() > pos:
            set_font(par.add_run(text[pos:m.start()]))
        set_font(par.add_run(m.group(1)), bold=True)
        pos = m.end()
    if pos < len(text):
        set_font(par.add_run(text[pos:]))


def insert_image(doc, desc: str, path: str):
    STATS["slots"] += 1
    STATS["inserted"] += 1
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(14)
    par.paragraph_format.space_after = Pt(3)
    par.paragraph_format.keep_with_next = True
    par.add_run().add_picture(path, width=Cm(photo_width(path)))
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(18)
    set_font(cap.add_run(f"图 {STATS['inserted']}｜{desc}"), size=9, color=(0x88, 0x88, 0x88))


def missing(doc, desc: str, ref: str):
    STATS["slots"] += 1
    STATS["missing"] += 1
    par = doc.add_paragraph()
    set_font(par.add_run(f"（图片：{desc}｜缺图 {ref}）"), size=9, color=(0x99, 0x99, 0x99))


def body_text(doc, text: str):
    slot = SLOT.search(text)
    if not slot:
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(8)
        add_rich(par, text)
        return
    before = text[:slot.start()].strip()
    after = text[slot.end():].strip()
    if before:
        body_text(doc, before)
    ref = slot.group("ref")
    path = resolve(ref)
    if path and os.path.splitext(path)[1].lower() in IMAGE_EXT:
        insert_image(doc, slot.group("desc").strip(), path)
    else:
        missing(doc, slot.group("desc").strip(), ref)
    if after:
        body_text(doc, after)


def build(md_path: str, out_path: str, author: str) -> str:
    lines = open(md_path, encoding="utf-8").read().splitlines()
    doc = Document()
    sec = doc.sections[0]
    sec.top_margin = Cm(2.2)
    sec.bottom_margin = Cm(2.2)
    sec.left_margin = Cm(2.4)
    sec.right_margin = Cm(2.4)
    normal = doc.styles["Normal"]
    normal.font.name = FONT
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), FONT)

    title = ""
    for ln in lines:
        s = ln.strip()
        if s.startswith("# "):
            title = s[2:].strip()
            break
    if title:
        p = doc.add_paragraph()
        p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(14)
        set_font(p.add_run(title), size=20, bold=True, color=(0x14, 0x14, 0x14))
        p2 = doc.add_paragraph()
        p2.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p2.paragraph_format.space_after = Pt(16)
        set_font(p2.add_run("{机构}"), size=9,
                 color=(0x8a, 0x8a, 0x8a))

    for raw in lines:
        s = raw.strip()
        if not s or s.startswith("# "):
            continue
        if s.startswith("### "):
            h = doc.add_paragraph()
            h.paragraph_format.space_before = Pt(14)
            h.paragraph_format.space_after = Pt(8)
            h.paragraph_format.keep_with_next = True
            set_font(h.add_run(s[4:].strip()), size=11.5, bold=True, color=(0x33, 0x33, 0x33))
            continue
        if s.startswith("## "):
            h = doc.add_paragraph()
            h.paragraph_format.space_before = Pt(20)
            h.paragraph_format.space_after = Pt(10)
            h.paragraph_format.keep_with_next = True
            set_font(h.add_run(s[3:].strip()), size=15, bold=True, color=(0x14, 0x5a, 0x40))
            continue
        if s.startswith(">"):
            q = doc.add_paragraph()
            q.paragraph_format.left_indent = Cm(0.6)
            q.paragraph_format.space_after = Pt(8)
            set_font(q.add_run(s.lstrip("> ").strip()), size=10.5, bold=True, color=(0x1f, 0x3b, 0x57))
            continue
        if s.startswith("- "):
            b = doc.add_paragraph()
            b.paragraph_format.left_indent = Cm(0.5)
            b.paragraph_format.space_after = Pt(3)
            set_font(b.add_run("· " + s[2:].strip()))
            continue
        if re.match(r"^\d+\.\s", s):
            n = doc.add_paragraph()
            n.paragraph_format.left_indent = Cm(0.5)
            n.paragraph_format.space_after = Pt(3)
            set_font(n.add_run(s))
            continue
        body_text(doc, s)

    # 页脚：作者 + 页码
    foot = sec.footer.paragraphs[0]
    foot.alignment = WD_ALIGN_PARAGRAPH.CENTER
    set_font(foot.add_run(f"{author}"), size=8.5, color=(0x99, 0x99, 0x99))

    for par in doc.paragraphs:
        if par.paragraph_format.line_spacing is None:
            par.paragraph_format.line_spacing = 1.45

    doc.save(out_path)
    return out_path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Markdown article → single .docx")
    ap.add_argument("-f", "--file", required=True, help="markdown draft")
    ap.add_argument("-o", "--out", required=True, help="output .docx")
    ap.add_argument("--manifest", default=None, help="asset manifest from extract_media.py")
    ap.add_argument("--author", default="任课教师")
    ap.add_argument("--require-media", action="store_true", help="fail if any slot is unresolved")
    args = ap.parse_args(argv)

    n = load_media(args.manifest)
    build(args.file, args.out, args.author)
    size = os.path.getsize(args.out) / 1024
    print(f"built {args.out} ({size:.0f} KB) · assets {n} · "
          f"images {STATS['inserted']}/{STATS['slots']} · missing {STATS['missing']}")
    if NARROWED:
        print(f"  ! {len(NARROWED)} 张图按原生像素收窄了显示宽度（不放大，放大必糊）：")
        for name, px, width in NARROWED[:8]:
            print(f"    {name} 宽 {px}px -> 显示 {width} cm")
    if args.require_media and STATS["missing"]:
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
