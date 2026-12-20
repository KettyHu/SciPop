#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Build the science-classroom Word delivery pack from a Markdown pack file.

Input : a Markdown pack written to the layout in assets/pack-template.md
Output: one .docx with cover page, part headings, styled image slots,
        tables, and an optional lint report appendix.

Usage
-----
    python build_content_pack.py -f pack.md -o 发布包.docx
    python build_content_pack.py -f pack.md -o 发布包.docx --lint lint.txt
    python build_content_pack.py -f pack.md -o 发布包.docx --author "任课教师"
"""

from __future__ import annotations

import argparse
import os
import re
import sys

try:
    from docx import Document
    from docx.enum.table import WD_TABLE_ALIGNMENT
    from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
    from docx.oxml import OxmlElement
    from docx.oxml.ns import qn
    from docx.shared import Cm, Pt, RGBColor
except ImportError:  # pragma: no cover
    sys.stderr.write("python-docx is required: pip install python-docx\n")
    raise

CJK_BODY = "宋体"
CJK_HEAD = "微软雅黑"
ACCENT = RGBColor(0x1F, 0x6F, 0x54)
MUTED = RGBColor(0x66, 0x66, 0x66)

INLINE_BOLD = re.compile(r"\*\*(.+?)\*\*")
INLINE_CODE = re.compile(r"`([^`]+)`")
IMAGE_SLOT = re.compile(r"（\s*图片[^）]*）")
VIDEO_SLOT = re.compile(r"（\s*视频[^）]*）")
SLOT_ASSET = re.compile(r"（\s*图片\s*[:：]\s*(?P<desc>[^｜|）]*)\s*[｜|]\s*@(?P<ref>[^）]+)）")
TABLE_ROW = re.compile(r"^\s*\|(.+)\|\s*$")

MEDIA: dict[str, str] = {}
MEDIA_STATS = {"inserted": 0, "missing": 0, "slots": 0}
NARROWED: list[tuple[str, int, float]] = []   # 原生像素不够铺满、按 dpi 收窄的图


def set_cjk_font(run, name: str = CJK_BODY) -> None:
    """Apply a CJK font to both ascii and east-asian slots."""
    run.font.name = name
    rpr = run._element.get_or_add_rPr()
    rfonts = rpr.find(qn("w:rFonts"))
    if rfonts is None:
        rfonts = OxmlElement("w:rFonts")
        rpr.append(rfonts)
    rfonts.set(qn("w:eastAsia"), name)
    rfonts.set(qn("w:ascii"), name)
    rfonts.set(qn("w:hAnsi"), name)


def add_run(par, text: str, *, bold=False, italic=False, size=None,
            color=None, font=CJK_BODY) -> None:
    run = par.add_run(text)
    run.bold = bold
    run.italic = italic
    if size:
        run.font.size = Pt(size)
    if color:
        run.font.color.rgb = color
    set_cjk_font(run, font)


def add_inline(par, text: str, *, size=None, color=None) -> None:
    """Render **bold** and `code` spans inside a paragraph."""
    tokens = re.split(r"(\*\*.+?\*\*|`[^`]+`)", text)
    for tok in tokens:
        if not tok:
            continue
        if tok.startswith("**") and tok.endswith("**"):
            add_run(par, tok[2:-2], bold=True, size=size, color=color)
        elif tok.startswith("`") and tok.endswith("`"):
            run = par.add_run(tok[1:-1])
            run.font.name = "Consolas"
            run.font.size = Pt((size or 10.5) - 0.5)
            run.font.color.rgb = ACCENT
        else:
            add_run(par, tok, size=size, color=color)


def shade(cell, hex_fill: str) -> None:
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear")
    shd.set(qn("w:fill"), hex_fill)
    tc_pr.append(shd)


def add_page_number_footer(section, label: str) -> None:
    footer = section.footer
    par = footer.paragraphs[0]
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(par, label + "　·　第 ", size=9, color=MUTED)
    fld = OxmlElement("w:fldSimple")
    fld.set(qn("w:instr"), "PAGE")
    run_el = OxmlElement("w:r")
    text_el = OxmlElement("w:t")
    text_el.text = "1"
    run_el.append(text_el)
    fld.append(run_el)
    par._p.append(fld)
    add_run(par, " 页", size=9, color=MUTED)


def setup_document() -> Document:
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21), Cm(29.7)
    sec.left_margin = sec.right_margin = Cm(2.4)
    sec.top_margin = sec.bottom_margin = Cm(2.2)

    normal = doc.styles["Normal"]
    normal.font.name = CJK_BODY
    normal.font.size = Pt(10.5)
    normal.font.color.rgb = RGBColor(0x22, 0x22, 0x22)
    normal._element.rPr.rFonts.set(qn("w:eastAsia"), CJK_BODY)
    pf = normal.paragraph_format
    pf.line_spacing = 1.35
    pf.space_after = Pt(5)
    return doc


def parse_meta(lines):
    meta = {}
    for line in lines:
        line = line.strip().lstrip("-").strip()
        m = re.match(r"([^：:]{1,12})[：:]\s*(.+)", line)
        if m:
            meta[m.group(1).strip()] = m.group(2).strip()
    return meta


def cover(doc, title: str, meta: dict, author: str) -> None:
    for _ in range(4):
        doc.add_paragraph()
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(par, title, bold=True, size=26, color=ACCENT, font=CJK_HEAD)

    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(par, "社媒发布包 · 公众号 + 小红书", size=12, color=MUTED, font=CJK_HEAD)

    doc.add_paragraph()
    for key in ("主题", "素材", "生成日期", "平台", "自检"):
        if key in meta:
            par = doc.add_paragraph()
            par.alignment = WD_ALIGN_PARAGRAPH.CENTER
            add_run(par, f"{key}：{meta[key]}", size=10.5, color=MUTED)

    for _ in range(6):
        doc.add_paragraph()
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(par, f"{机构}", size=10.5)
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    add_run(par, f"制作：{author}　　团队内部文件，禁止外传", size=9, color=MUTED)
    doc.add_page_break()


def contents_page(doc, parts) -> None:
    if not parts:
        return
    par = doc.add_paragraph()
    par.paragraph_format.space_after = Pt(10)
    add_run(par, "目 录", bold=True, size=16, color=ACCENT, font=CJK_HEAD)
    for idx, name in enumerate(parts, 1):
        line = doc.add_paragraph()
        line.paragraph_format.space_after = Pt(6)
        add_run(line, f"{idx:02d}　{name}", size=11)
    doc.add_page_break()


def part_heading(doc, text: str, break_before: bool = False) -> None:
    par = doc.add_paragraph()
    par.paragraph_format.page_break_before = break_before
    par.paragraph_format.space_before = Pt(6)
    par.paragraph_format.space_after = Pt(10)
    add_run(par, text, bold=True, size=17, color=ACCENT, font=CJK_HEAD)
    border = OxmlElement("w:pBdr")
    bottom = OxmlElement("w:bottom")
    bottom.set(qn("w:val"), "single")
    bottom.set(qn("w:sz"), "8")
    bottom.set(qn("w:color"), "1F6F54")
    border.append(bottom)
    par._p.get_or_add_pPr().append(border)


def sub_heading(doc, text: str, level: int = 2) -> None:
    sizes = {2: 13.5, 3: 11.5, 4: 10.5}
    par = doc.add_paragraph()
    par.paragraph_format.space_before = Pt(20 if level == 2 else 12)
    par.paragraph_format.space_after = Pt(10)
    par.paragraph_format.keep_with_next = True
    add_run(par, text, bold=True, size=sizes.get(level, 10.5), font=CJK_HEAD)
    if level == 2:
        for r in par.runs:
            r.font.color.rgb = RGBColor(0x11, 0x11, 0x11)


def load_media(manifest_path: str | None) -> int:
    """Register every indexed asset under its id, file name and full path."""
    if not manifest_path or not os.path.exists(manifest_path):
        print(f"warn: manifest not found ({manifest_path}) — image slots stay as placeholders",
              file=sys.stderr)
        return 0
    import json

    with open(manifest_path, "r", encoding="utf-8") as fh:
        body = json.load(fh)
    registered = 0
    for item in body.get("items", []):
        path = item.get("abs") or item.get("file")
        if not path or not os.path.exists(path):
            print(f"warn: asset file missing for {item.get('id')}: {path}", file=sys.stderr)
            continue
        MEDIA[item["id"]] = path
        MEDIA[os.path.basename(path)] = path
        MEDIA[path] = path
        registered += 1
    return registered


def resolve_asset(ref: str) -> str | None:
    ref = ref.strip()
    if ref in MEDIA:
        return MEDIA[ref]
    base = os.path.basename(ref)
    if base in MEDIA:
        return MEDIA[base]
    lowered = base.lower()
    for key, path in MEDIA.items():
        if os.path.basename(key).lower() == lowered:
            return path
    return None


def photo_width_cm(path: str) -> float:
    try:
        from PIL import Image

        with Image.open(path) as im:
            w, h = im.size
        aspect = w / h if h else 1.6
    except Exception:  # noqa: BLE001
        w, aspect = 0, 1.6
    if aspect < 0.85:      # tall phone shot (3:4 / 9:16)
        target = 9.5
    elif aspect > 1.75:    # slide screenshot / banner (16:9)
        target = 14.5
    else:
        target = 12.0
    if not w:
        return target
    # 放大只会更糊：显示宽度不超过"原生像素 / 180 dpi"的物理宽度
    cap = w / 180 * 2.54
    if cap < target - 0.05:
        width = max(6.0, round(cap, 1))
        NARROWED.append((os.path.basename(path), w, width))
        return width
    return target


def insert_photo(doc, desc: str, path: str) -> None:
    par = doc.add_paragraph()
    par.alignment = WD_ALIGN_PARAGRAPH.CENTER
    par.paragraph_format.space_before = Pt(14)
    par.paragraph_format.space_after = Pt(2)
    par.paragraph_format.keep_with_next = True
    run = par.add_run()
    run.add_picture(path, width=Cm(photo_width_cm(path)))

    MEDIA_STATS["inserted"] += 1
    cap = doc.add_paragraph()
    cap.alignment = WD_ALIGN_PARAGRAPH.CENTER
    cap.paragraph_format.space_after = Pt(18)
    add_run(cap, f"图 {MEDIA_STATS['inserted']}｜{desc}", size=9, color=MUTED)


IMAGE_EXT = {".jpg", ".jpeg", ".png", ".gif", ".bmp", ".tif", ".tiff", ".webp"}


def body_paragraph(doc, text: str) -> None:
    slot = SLOT_ASSET.search(text)
    if slot:
        MEDIA_STATS["slots"] += 1
        desc = slot.group("desc").strip() or "素材"
        path = resolve_asset(slot.group("ref"))
        if path and os.path.splitext(path)[1].lower() in IMAGE_EXT:
            insert_photo(doc, desc, path)
            return
        MEDIA_STATS["missing"] += 1
        par = doc.add_paragraph()
        add_inline(par, f"（图片：{desc}｜缺图 @{slot.group('ref')}）", size=10, color=MUTED)
        for r in par.runs:
            r.italic = True
        return
    par = doc.add_paragraph()
    par.paragraph_format.first_line_indent = None
    if IMAGE_SLOT.search(text) or VIDEO_SLOT.search(text):
        add_inline(par, text, size=10, color=MUTED)
        for r in par.runs:
            r.italic = True
        return
    add_inline(par, text)


def bullet(doc, text: str, numbered: bool = False, index: int = 1) -> None:
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.6)
    par.paragraph_format.space_after = Pt(3)
    marker = f"{index}. " if numbered else "· "
    add_run(par, marker, bold=numbered)
    add_inline(par, text)


def table(doc, rows) -> None:
    header, body = rows[0], rows[1:]
    tbl = doc.add_table(rows=1 + len(body), cols=len(header))
    tbl.style = "Table Grid"
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    weights = []
    for j in range(len(header)):
        cells = [header[j]] + [row[j] if j < len(row) else "" for row in body]
        avg = sum(len(re.sub(r"[*`]", "", c)) for c in cells) / max(len(cells), 1)
        weights.append(max(4.0, min(38.0, avg)))
    total_w = 16.2
    col_w = [total_w * w / sum(weights) for w in weights]
    for j, col in enumerate(tbl.columns):
        col.width = Cm(col_w[j])
    for row in tbl.rows:
        for j, cell in enumerate(row.cells):
            cell.width = Cm(col_w[j])
    for j, cell_text in enumerate(header):
        cell = tbl.rows[0].cells[j]
        cell.text = ""
        add_inline(cell.paragraphs[0], cell_text, size=9.5)
        for r in cell.paragraphs[0].runs:
            r.bold = True
        shade(cell, "E8F1EC")
    for i, row in enumerate(body, 1):
        for j in range(len(header)):
            cell = tbl.rows[i].cells[j]
            cell.text = ""
            value = row[j] if j < len(row) else ""
            add_inline(cell.paragraphs[0], value, size=9.5)
    doc.add_paragraph()


def quote(doc, text: str) -> None:
    par = doc.add_paragraph()
    par.paragraph_format.left_indent = Cm(0.8)
    add_inline(par, text, size=10, color=MUTED)
    for r in par.runs:
        r.italic = True


def code_block(doc, lines) -> None:
    for line in lines:
        par = doc.add_paragraph()
        par.paragraph_format.left_indent = Cm(0.6)
        par.paragraph_format.space_after = Pt(0)
        run = par.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(9)
        run.font.color.rgb = RGBColor(0x33, 0x33, 0x33)


def split_table_row(line: str):
    inner = line.strip().strip("|")
    return [c.strip() for c in re.split(r"\|", inner)]


def is_separator(line: str) -> bool:
    return bool(re.match(r"^\s*\|[\s:|-]+\|\s*$", line))


def render_markdown(doc, md: str) -> None:
    lines = md.replace("\r\n", "\n").replace("\r", "\n").split("\n")
    i, n = 0, len(lines)
    first_part = True
    in_code = False
    code_buf = []
    meta_zone = True  # cover metadata is already printed on the cover page

    while i < n:
        line = lines[i]
        stripped = line.strip()

        if stripped.startswith("```"):
            if in_code:
                code_block(doc, code_buf)
                code_buf = []
                in_code = False
            else:
                in_code = True
            i += 1
            continue
        if in_code:
            code_buf.append(line.rstrip())
            i += 1
            continue

        if not stripped:
            i += 1
            continue

        if stripped.startswith("<!--"):
            i += 1
            continue

        if meta_zone and re.match(r"^[-*]?\s*[^：:]{1,12}[：:]", stripped):
            i += 1
            continue
        if meta_zone:
            # 封面信息块到此结束：后面的「（图片：…）」「小标题：正文」不能被当成元数据吞掉
            meta_zone = False

        m = re.match(r"^(#{1,4})\s+(.+)", stripped)
        if m:
            level = len(m.group(1))
            text = m.group(2).strip()
            if level == 1:
                i += 1
                continue
            if level == 2:
                meta_zone = False
                part_heading(doc, text, break_before=not first_part)
                first_part = False
            else:
                sub_heading(doc, text, level=min(level, 4))
            i += 1
            continue

        if stripped.startswith("|") and i + 1 < n and is_separator(lines[i + 1]):
            rows = [split_table_row(stripped)]
            i += 2
            while i < n and TABLE_ROW.match(lines[i]):
                rows.append(split_table_row(lines[i]))
                i += 1
            table(doc, rows)
            continue

        if stripped.startswith(">"):
            quote(doc, stripped.lstrip("> ").strip())
            i += 1
            continue

        m = re.match(r"^(\d+)[.、)]\s+(.+)", stripped)
        if m:
            bullet(doc, m.group(2), numbered=True, index=int(m.group(1)))
            i += 1
            continue

        if re.match(r"^[-*+]\s+", stripped):
            bullet(doc, re.sub(r"^[-*+]\s+", "", stripped))
            i += 1
            continue

        if stripped.startswith("---") and len(stripped) >= 3:
            i += 1
            continue

        body_paragraph(doc, stripped)
        i += 1

    if in_code and code_buf:
        code_block(doc, code_buf)


def add_lint_appendix(doc, lint_text: str) -> None:
    doc.add_page_break()
    part_heading(doc, "附：机器自检原始输出")
    for line in lint_text.replace("\r\n", "\n").split("\n"):
        par = doc.add_paragraph()
        par.paragraph_format.space_after = Pt(0)
        run = par.add_run(line if line else " ")
        run.font.name = "Consolas"
        run.font.size = Pt(8.5)
        run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)


def build(pack_path: str, out_path: str, author: str,
          lint_path: str | None = None, manifest_path: str | None = None) -> str:
    raw = open(pack_path, "r", encoding="utf-8").read()
    lines = raw.split("\n")
    load_media(manifest_path)

    title = "社媒发布包"
    for line in lines:
        m = re.match(r"^#\s+(.+)", line.strip())
        if m:
            title = m.group(1).strip()
            break

    meta_lines = []
    collecting = True
    for line in lines:
        s = line.strip()
        if not s or s.startswith("#"):
            if s.startswith("## "):
                break
            continue
        if collecting and re.match(r"^[-*]?\s*[^：:]{1,12}[：:]", s):
            meta_lines.append(s)
        else:
            collecting = False
    meta = parse_meta(meta_lines)

    parts = [l.strip()[3:].strip() for l in lines if l.strip().startswith("## ")]

    doc = setup_document()
    cover(doc, title, meta, author)
    contents_page(doc, parts)
    render_markdown(doc, raw)

    if lint_path and os.path.exists(lint_path):
        add_lint_appendix(doc, open(lint_path, "r", encoding="utf-8").read())

    add_page_number_footer(doc.sections[0], "社媒发布包")

    core = doc.core_properties
    core.title = title
    core.author = author
    core.comments = "science-classroom social media delivery pack"

    os.makedirs(os.path.dirname(os.path.abspath(out_path)), exist_ok=True)
    doc.save(out_path)
    return out_path


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Build science-classroom Word delivery pack from Markdown")
    ap.add_argument("-f", "--file", required=True, help="Markdown pack file")
    ap.add_argument("-o", "--out", required=True, help="output .docx path")
    ap.add_argument("--author", default="任课教师", help="byline on the cover (role only, no student names)")
    ap.add_argument("--lint", help="optional linter output appended as an appendix")
    ap.add_argument("--manifest", default="media_manifest.json",
                    help="asset manifest from extract_media.py (default: ./media_manifest.json)")
    ap.add_argument("--require-media", action="store_true",
                    help="fail with exit 3 when any （图片：…｜@id） slot cannot be resolved")
    args = ap.parse_args(argv)

    if not os.path.exists(args.file):
        print(f"pack file not found: {args.file}", file=sys.stderr)
        return 2
    if not args.out.lower().endswith(".docx"):
        args.out += ".docx"

    path = build(args.file, args.out, args.author, args.lint, args.manifest)
    size = os.path.getsize(path) / 1024
    print(f"built {path} ({size:.0f} KB) · images {MEDIA_STATS['inserted']}/{MEDIA_STATS['slots']}"
          f" · missing {MEDIA_STATS['missing']}")
    if NARROWED:
        print(f"  ! {len(NARROWED)} 张图按原生像素收窄了显示宽度（不放大，放大必糊）：")
        for name, px, width in NARROWED[:8]:
            print(f"    {name} 宽 {px}px -> 显示 {width} cm")
    if args.require_media and MEDIA_STATS["missing"]:
        print("unresolved image slots — fix the @id references or add the missing photos",
              file=sys.stderr)
        return 3
    return 0


if __name__ == "__main__":
    sys.exit(main())
