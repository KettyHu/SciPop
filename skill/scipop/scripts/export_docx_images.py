#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
export_docx_images.py — 把成稿 Word 里的图按正文顺序原样导出来。

为什么要有它：Word 文档本身存的是原图（构建时 `add_picture` 只设显示宽度，
不改像素、不重编码），但**从 Word 里复制图片再粘到别处，剪贴板给的是屏幕
分辨率的位图**（12 cm 宽约 454 px），粘到公众号／小红书编辑器里就糊。
正确做法是从 docx 里把原字节导出来，用文件而不是用品贴。

用法：
    python scripts/export_docx_images.py -d 成稿.docx -o 配图-原图
    python scripts/export_docx_images.py -d 成稿.docx -o 配图-原图 --min-dpi 150 --json

产出：
    配图-原图/01_xxx.png …  与文档里字节一致的副本（不缩放、不重编码）
    配图-原图/配图清单.md    序号、像素、显示宽度、有效 dpi、判断

退出码：0 正常；2 有图片有效分辨率低于 --min-dpi（仍会导出，只是提醒）。
仅用标准库。
"""
from __future__ import annotations

import argparse
import io
import json
import re
import struct
import sys
import zipfile
from pathlib import Path

VERSION = "1.0"
TOOL = "scipop-export-docx-images"

MIN_DPI_DEFAULT = 150

DRAWING = re.compile(r"<w:drawing>.*?</w:drawing>", re.S)
EXTENT = re.compile(r'<wp:extent cx="(\d+)" cy="(\d+)"')
EMBED = re.compile(r'r:embed="(rId\d+)"')
REL = re.compile(r'<Relationship[^>]*Id="(rId\d+)"[^>]*Target="([^"]+)"')


def image_size(blob: bytes):
    """不依赖 Pillow 读 PNG / JPEG / GIF 的像素尺寸；认不出返回 None。"""
    if blob.startswith(b"\x89PNG\r\n\x1a\n") and len(blob) >= 24:
        w, h = struct.unpack(">II", blob[16:24])
        return w, h
    if blob[:2] == b"\xff\xd8":
        i = 2
        n = len(blob)
        while i < n - 9:
            if blob[i] != 0xFF:
                i += 1
                continue
            marker = blob[i + 1]
            if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
                i += 2
                continue
            seg_len = struct.unpack(">H", blob[i + 2:i + 4])[0]
            if marker in (0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                          0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF):
                h, w = struct.unpack(">HH", blob[i + 5:i + 9])
                return w, h
            i += 2 + seg_len
        return None
    if blob[:6] in (b"GIF87a", b"GIF89a"):
        w, h = struct.unpack("<HH", blob[6:10])
        return w, h
    return None


def collect(docx_path: Path):
    with zipfile.ZipFile(docx_path) as z:
        names = set(z.namelist())
        try:
            xml = z.read("word/document.xml").decode("utf-8")
            rels = z.read("word/_rels/document.xml.rels").decode("utf-8")
        except KeyError:
            raise SystemExit(f"不是 Word 文档（缺 document.xml）：{docx_path}")
        rid2target = {}
        for rid, target in REL.findall(rels):
            if target.startswith("../"):
                target = target[3:]
            rid2target[rid] = target if target.startswith("word/") else "word/" + target
        items = []
        for block in DRAWING.findall(xml):
            m_emb = EMBED.search(block)
            m_ext = EXTENT.search(block)
            if not m_emb:
                continue
            rid = m_emb.group(1)
            part = rid2target.get(rid)
            if not part or part not in names:
                continue
            cx, cy = (int(m_ext.group(1)), int(m_ext.group(2))) if m_ext else (0, 0)
            items.append({"rid": rid, "part": part, "cx": cx, "cy": cy})
    return items


def export(docx_path: Path, out_dir: Path, min_dpi: int, warn_small_px: int = 720):
    out_dir.mkdir(parents=True, exist_ok=True)
    items = collect(docx_path)
    rows, seen, low = [], {}, False
    with zipfile.ZipFile(docx_path) as z:
        for idx, it in enumerate(items, 1):
            blob = z.read(it["part"])
            ext = Path(it["part"]).suffix.lower() or ".bin"
            orig = Path(it["part"]).name
            px = image_size(blob)
            w_cm = it["cx"] / 360000 if it["cx"] else 0
            h_cm = it["cy"] / 360000 if it["cy"] else 0
            eff = None
            if px and w_cm > 0:
                eff = round(max(px[0] / (w_cm / 2.54), px[1] / (h_cm / 2.54))) if h_cm else round(px[0] / (w_cm / 2.54))
            dup = seen.get(it["part"])
            note = []
            if dup:
                note.append(f"与第 {dup} 张同一文件，不重复导出")
                fname = f"（同 {dup:02d}）"
            else:
                fname = f"{idx:02d}{ext}"
                seen[it["part"]] = idx
                (out_dir / fname).write_bytes(blob)
            if px and min(px) < warn_small_px:
                note.append(f"源图像素偏小（短边 {min(px)} < {warn_small_px}），铺满版面会糊")
            if eff is not None and eff < min_dpi:
                note.append(f"有效 {eff} dpi < {min_dpi}，显示宽度偏大或源图太小")
                low = True
            rows.append({
                "n": idx, "file": fname, "part": orig,
                "px": f"{px[0]}x{px[1]}" if px else "?", "w_cm": round(w_cm, 1),
                "dpi": eff if eff is not None else "?", "note": "；".join(note) or "原样，可直接用",
            })
    md = ["# 配图清单（从 Word 原样导出）", "",
          f"来源：`{docx_path.name}`　共 {len(rows)} 处插图，导出 {len(seen)} 个文件。",
          "字节与原图一致：没有缩放、没有重编码。发布时**拖文件**进编辑器，"
          "不要从 Word 里 Ctrl+C 图片——剪贴板给的是屏幕分辨率位图，会糊。", "",
          "| # | 文件 | 像素 | 显示宽度 | 有效 dpi | 判断 |", "|---|---|---|---|---|---|"]
    for r in rows:
        md.append(f"| {r['n']} | `{r['file']}` | {r['px']} | {r['w_cm']} cm | {r['dpi']} | {r['note']} |")
    (out_dir / "配图清单.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    return rows, low


def selftest() -> int:
    import tempfile
    png = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
           + struct.pack(">II", 1600, 1200) + b"\x08\x02\x00\x00\x00"
           + b"\x00\x00\x00\x00IEND\xaeB`\x82")
    doc_xml = (
        '<?xml version="1.0" encoding="UTF-8" standalone="yes"?>'
        '<w:document xmlns:w="w" xmlns:wp="wp" xmlns:a="a" xmlns:r="r"><w:body>'
        '<w:p><w:r><w:drawing><wp:inline><wp:extent cx="4320000" cy="3240000"/>'
        '<a:graphic><a:graphicData><a:blip r:embed="rId5"/></a:graphicData></a:graphic>'
        '</wp:inline></w:drawing></w:r></w:p></w:body></w:document>')
    rels = ('<?xml version="1.0" encoding="UTF-8"?><Relationships>'
            '<Relationship Id="rId5" Target="media/image1.png"/></Relationships>')
    checks, fails = [], 0

    def expect(name, cond):
        nonlocal fails
        checks.append((name, bool(cond)))
        if not cond:
            fails += 1

    with tempfile.TemporaryDirectory() as td:
        dp = Path(td) / "t.docx"
        with zipfile.ZipFile(dp, "w") as z:
            z.writestr("word/document.xml", doc_xml)
            z.writestr("word/_rels/document.xml.rels", rels)
            z.writestr("word/media/image1.png", png)
        out = Path(td) / "out"
        rows, low = export(dp, out, MIN_DPI_DEFAULT)
        expect("导出一张", len(rows) == 1)
        expect("文件按序号命名", rows[0]["file"] == "01.png")
        expect("字节与原图一致", (out / "01.png").read_bytes() == png)
        expect("读出像素 1600x1200", rows[0]["px"] == "1600x1200")
        expect("算出有效 dpi 约 339（1600 px / 12 cm）", abs(int(rows[0]["dpi"]) - 339) <= 3)
        expect("清单文件存在", (out / "配图清单.md").exists())
        expect("高分辨率不报低 dpi", low is False)

        # 低分辨率：同样 12 cm 宽，但只有 320 px
        small = (b"\x89PNG\r\n\x1a\n" + b"\x00\x00\x00\rIHDR"
                 + struct.pack(">II", 320, 240) + b"\x08\x02\x00\x00\x00"
                 + b"\x00\x00\x00\x00IEND\xaeB`\x82")
        dp2 = Path(td) / "t2.docx"
        with zipfile.ZipFile(dp2, "w") as z:
            z.writestr("word/document.xml", doc_xml)
            z.writestr("word/_rels/document.xml.rels", rels)
            z.writestr("word/media/image1.png", small)
        out2 = Path(td) / "out2"
        rows2, low2 = export(dp2, out2, MIN_DPI_DEFAULT)
        expect("小图标记低 dpi", low2 is True)
        expect("小图提示源图偏小", "短边" in rows2[0]["note"])

    print(f"export_docx_images v{VERSION} selftest")
    for name, ok in checks:
        print(("  ok   " if ok else "  FAIL ") + name)
    print(("PASS" if not fails else "FAIL") + f" · {len(checks)} 条断言")
    return 0 if not fails else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="把 docx 里的图片按正文顺序原样导出（不缩放、不重编码）")
    ap.add_argument("-d", "--docx", help="成稿 .docx")
    ap.add_argument("-o", "--out", default="配图-原图", help="导出目录（默认 配图-原图）")
    ap.add_argument("--min-dpi", type=int, default=MIN_DPI_DEFAULT, help=f"有效 dpi 下限（默认 {MIN_DPI_DEFAULT}）")
    ap.add_argument("--json", action="store_true", help="输出 JSON")
    ap.add_argument("--selftest", action="store_true")
    ap.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")
    a = ap.parse_args(argv)

    if a.selftest:
        return selftest()
    if not a.docx:
        ap.error("需要 -d/--docx")
    rows, low = export(Path(a.docx), Path(a.out), a.min_dpi)
    if a.json:
        print(json.dumps({"docx": str(a.docx), "out": a.out, "min_dpi": a.min_dpi,
                          "low_dpi": low, "images": rows}, ensure_ascii=False, indent=2))
    else:
        print(f"{TOOL} v{VERSION}")
        for r in rows:
            print(f"  {r['n']:02d} {r['file']:>10s}  {r['px']:>10s}  {r['w_cm']} cm  {r['dpi']} dpi  {r['note']}")
        print(f"→ {a.out}/ 共 {len({r['file'] for r in rows if not r['file'].startswith('（')})} 个文件，字节原样")
        if low:
            print(f"！有图片有效分辨率低于 {a.min_dpi} dpi：换原图，或把显示宽度调窄")
    return 2 if low else 0


if __name__ == "__main__":
    sys.exit(main())
