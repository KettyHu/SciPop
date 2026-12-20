#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Index every usable image from courseware and classroom material.

What it does
------------
1. PDF courseware  -> whole-page renders at a real resolution (200 dpi by
   default) for any page that carries text or vector art, plus every embedded
   raster image that is high enough resolution to stand on its own.
2. PPTX courseware -> every picture shape, tagged with slide number and slide title.
3. Photo folder    -> normalised copies (EXIF rotation fixed) plus capture time.
4. Video folder    -> listed for the "（视频：…）" slots (no frame extraction).

A slide exported to PDF is mostly vector text: extracting the embedded rasters
gives you the 600 px JPEG the author pasted, and a slide screenshot taken off
the screen gives you 80 dpi. Rendering the page at 200 dpi is what actually
keeps the text readable once the picture is 14 cm wide in Word, and it is the
same page the student saw — nothing is redrawn.

Every item gets a stable id (`p012-3`, `p012-page`, `s07-2`, `ph-01`) that the
pack file can reference as `（图片：说明｜@p012-3）`. Duplicate pixels are
collapsed so a logo repeated on 20 slides is reported once.

Usage
-----
    python extract_media.py --course deck.pdf --photos ./photos --out ./media
    python extract_media.py --course deck.pptx --video ./clips --out ./media
    python extract_media.py --course deck.pdf --pdf-dpi 300 --pdf-pages all
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import shutil
import subprocess
import sys
from datetime import datetime

MIN_PX_DEFAULT = 160
PDF_DPI_DEFAULT = 200      # 14 cm wide in Word needs ~220 dpi to look clean
PAGE_TEXT_MIN = 20         # a page with this much real text is a slide, not a photo dump
PAGE_DRAW_MIN = 120        # same for a page drawn with vector shapes
MIN_EFFECTIVE_DPI = 150    # below this the embedded raster loses to a page render
IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
VIDEO_EXT = {".mp4", ".mov", ".m4v", ".avi", ".mkv"}

CATEGORY_HINTS = [
    ("result", ["成果", "成品", "作品", "result", "final", "outcome"]),
    ("procedure", ["操作", "步骤", "过程", "实验", "process", "step", "demo"]),
    ("group", ["合影", "合照", "花絮", "group", "team", "selfie"]),
    ("theory", ["原理", "机制", "示意图", "theory", "mechanism", "diagram"]),
]


def sha1_bytes(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def guess_category(name: str) -> str:
    low = name.lower()
    for cat, words in CATEGORY_HINTS:
        if any(w in low for w in words):
            return cat
    return "unclassified"


class Index:
    def __init__(self, out_dir: str):
        self.out_dir = out_dir
        self.items = []
        self.seen = {}
        self.serial = {"course": 0, "photo": 0, "video": 0}
        os.makedirs(out_dir, exist_ok=True)

    def add(self, *, kind: str, data: bytes | None, ext: str, src: str,
            page: int | None = None, slide: int | None = None,
            title: str = "", width: int = 0, height: int = 0,
            category: str = "", captured: str = "", note: str = "",
            item_id: str | None = None) -> dict:
        digest = sha1_bytes(data) if data else ""
        if digest and digest in self.seen:
            original = self.seen[digest]
            original["occurrences"] += 1
            return {"duplicate_of": original["id"], "id": original["id"]}

        if item_id:
            pass
        elif kind == "course":
            prefix = f"p{page:03d}" if page else f"s{(slide or 0):02d}"
            self.serial[prefix] = self.serial.get(prefix, 0) + 1
            item_id = f"{prefix}-{self.serial[prefix]}"
        elif kind == "photo":
            self.serial["photo"] += 1
            item_id = f"ph-{self.serial['photo']:02d}"
        else:
            self.serial["video"] += 1
            item_id = f"vd-{self.serial['video']:02d}"

        rel = f"media/{item_id}{ext}"
        abs_path = os.path.join(self.out_dir, os.path.basename(rel))
        if kind == "video" and not data:
            # 视频不复制、不嵌 Word：只登记原片位置，帧图另存
            rel = os.path.basename(src)
            abs_path = os.path.abspath(src)
        if data:
            with open(abs_path, "wb") as fh:
                fh.write(data)

        item = {
            "id": item_id,
            "kind": kind,
            "origin": {"course": "course", "photo": "photo",
                       "frame": "video_frame"}.get(kind, kind),
            "path": rel,
            "file": abs_path,
            "source": os.path.basename(src),
            "page": page,
            "slide": slide,
            "slide_title": title,
            "width": width,
            "height": height,
            "bytes": len(data) if data else 0,
            "sha1": digest,
            "category": category or guess_category(item_id),
            "captured": captured,
            "note": note,
            "occurrences": 1,
            "low_res": bool(width and height and min(width, height) < 720),
        }
        if digest and kind != "video":
            self.seen[digest] = item
        self.items.append(item)
        return item


def _effective_dpi(page, xref: int, width: int) -> float:
    """How many pixels per inch this raster actually lands at on the page."""
    try:
        rects = page.get_image_rects(xref)
    except Exception:  # noqa: BLE001
        return 0.0
    if not rects:
        return 0.0
    widest_pt = max(getattr(r, "width", 0) or 0 for r in rects)
    if not widest_pt:
        return 0.0
    return width / (widest_pt / 72.0)


def _pdfium_open(path: str):
    """Optional PDFium backend. MuPDF paints PowerPoint's soft-mask shapes as
    solid white rectangles; PDFium applies the mask, so prefer it when present."""
    try:
        import pypdfium2 as pdfium
    except Exception:  # noqa: BLE001
        return None
    try:
        return pdfium.PdfDocument(path)
    except Exception:  # noqa: BLE001
        return None


def _pdfium_render(doc, page_index: int, dpi: int):
    """(png bytes, width, height) from PDFium, or None to fall back."""
    if doc is None:
        return None
    try:
        img = doc[page_index].render(scale=dpi / 72).to_pil()
        buf = io.BytesIO()
        img.save(buf, "PNG")
        return buf.getvalue(), img.width, img.height
    except Exception:  # noqa: BLE001
        return None


def extract_pdf(path: str, idx: Index, min_px: int,
                pages: str = "auto", pdf_dpi: int = PDF_DPI_DEFAULT) -> list[str]:
    import pymupdf

    notes = []
    doc = pymupdf.open(path)
    pdfium_doc = _pdfium_open(path)
    if pdfium_doc is None:
        notes.append("%s: 渲染后端 pymupdf（`pip install pypdfium2` 可避免 PowerPoint "
                     "软遮罩被画成白框）" % os.path.basename(path))
    for page_index in range(doc.page_count):
        page = doc[page_index]
        embeds = page.get_images(full=True)
        has_text = len(page.get_text().strip()) >= PAGE_TEXT_MIN
        try:
            drawings = len(page.get_drawings())
        except Exception:  # noqa: BLE001
            drawings = 0
        render = pages == "all" or (
            pages == "auto" and (has_text or drawings >= PAGE_DRAW_MIN))
        if render:
            shot = _pdfium_render(pdfium_doc, page_index, pdf_dpi)
            backend = "pdfium"
            if shot is None:
                pix = page.get_pixmap(dpi=pdf_dpi)
                shot = (pix.tobytes("png"), pix.width, pix.height)
                backend = "pymupdf"
            data, pixel_w, pixel_h = shot
            idx.add(kind="course", data=data, ext=".png", src=path,
                    page=page_index + 1, item_id="p%03d-page" % (page_index + 1),
                    width=pixel_w, height=pixel_h,
                    note="整页 %d dpi 渲染（%s，矢量页别抽压缩图）" % (pdf_dpi, backend))
        for img in embeds:
            xref, smask, width, height = img[0], img[1], img[2], img[3]
            if width < min_px or height < min_px:
                continue
            eff = _effective_dpi(page, xref, width)
            if render and 0 < eff < MIN_EFFECTIVE_DPI:
                notes.append("p%d: 内嵌图 %s 只有 %.0f dpi，整页渲染里已经有了，跳过"
                             % (page_index + 1, xref, eff))
                continue
            try:
                pix = doc.extract_image(xref)
            except Exception as exc:  # noqa: BLE001
                notes.append(f"{os.path.basename(path)} p{page_index + 1}: extract failed ({exc})")
                continue
            data = pix["image"]
            ext = "." + pix.get("ext", "png")
            if smask:
                try:
                    base = pymupdf.Pixmap(doc, xref)
                    if base.colorspace and base.colorspace.n > 3:
                        base = pymupdf.Pixmap(pymupdf.csRGB, base)
                    mask = pymupdf.Pixmap(doc, smask)
                    merged = pymupdf.Pixmap(base, mask)
                    data = merged.tobytes("png")
                    ext = ".png"
                except Exception:  # noqa: BLE001
                    pass
            idx.add(kind="course", data=data, ext=ext, src=path,
                    page=page_index + 1, width=width, height=height)
    doc.close()
    return notes


def _iter_pictures(shapes):
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    for shape in shapes:
        if shape.shape_type == MSO_SHAPE_TYPE.PICTURE:
            yield shape
        elif shape.shape_type == MSO_SHAPE_TYPE.GROUP:
            yield from _iter_pictures(shape.shapes)


def extract_pptx(path: str, idx: Index, min_px: int) -> list[str]:
    from pptx import Presentation

    notes = []
    prs = Presentation(path)
    for slide_index, slide in enumerate(prs.slides, 1):
        title = ""
        try:
            if slide.shapes.title and slide.shapes.title.has_text_frame:
                title = slide.shapes.title.text_frame.text.strip()
        except Exception:  # noqa: BLE001
            title = ""
        for shape in _iter_pictures(slide.shapes):
            blob = shape.image.blob
            ext = "." + shape.image.ext
            w, h = shape.image.size
            if w < min_px or h < min_px:
                continue
            idx.add(kind="course", data=blob, ext=ext, src=path,
                    slide=slide_index, title=title, width=w, height=h)
    return notes


def index_photos(folder: str, idx: Index, min_px: int) -> list[str]:
    from PIL import Image, ImageOps

    notes = []
    for root, _dirs, files in os.walk(folder):
        for name in sorted(files):
            ext = os.path.splitext(name)[1].lower()
            if ext not in IMAGE_EXT:
                continue
            src = os.path.join(root, name)
            try:
                with Image.open(src) as im:
                    im = ImageOps.exif_transpose(im)
                    width, height = im.size
                    if min(width, height) < min_px:
                        continue
                    captured = ""
                    try:
                        exif = im.getexif()
                        stamp = exif.get(36867) or exif.get(306)
                        if stamp:
                            captured = str(stamp).replace(":", "-", 2)
                    except Exception:  # noqa: BLE001
                        pass
                    orientation = im.getexif().get(274, 1) or 1
                    if orientation == 1:
                        # 原图直通：不重采样、不二次压缩，发布要用的就是这些像素
                        with open(src, "rb") as fh:
                            data = fh.read()
                        out_ext = ext if ext in {".jpg", ".jpeg", ".png", ".webp"} else ".png"
                    else:
                        buf = io.BytesIO()
                        if im.mode not in ("RGB", "L"):
                            im = im.convert("RGB")
                        im.save(buf, format="PNG")
                        data = buf.getvalue()
                        out_ext = ".png"
                        notes.append(f"{name}: 按 EXIF 转了方向，另存为 PNG（无损）")
            except Exception as exc:  # noqa: BLE001
                notes.append(f"{name}: unreadable ({exc})")
                continue
            result = idx.add(kind="photo", data=data, ext=out_ext, src=src,
                             width=width, height=height, captured=captured,
                             category=guess_category(name))
            if result.get("duplicate_of"):
                notes.append(f"{name}: 与 {result['id']} 重复，已跳过")
    return notes


def _ffmpeg_exe() -> str | None:
    exe = shutil.which("ffmpeg")
    if exe:
        return exe
    try:
        import imageio_ffmpeg

        return imageio_ffmpeg.get_ffmpeg_exe()
    except Exception:  # noqa: BLE001
        return None


def _probe_duration(ffmpeg: str, path: str) -> float:
    proc = subprocess.run([ffmpeg, "-i", path], capture_output=True, text=True,
                          errors="ignore")
    m = re.search(r"Duration:\s*(\d+):(\d+):(\d+(?:\.\d+)?)", proc.stderr or "")
    if not m:
        return 0.0
    return int(m.group(1)) * 3600 + int(m.group(2)) * 60 + float(m.group(3))


def index_videos(folder: str, idx: Index, thumbs: int = 3) -> list[str]:
    """List clips and pull a few frames so the agent can see what is inside."""
    notes = []
    ffmpeg = _ffmpeg_exe()
    for root, _dirs, files in os.walk(folder):
        for name in sorted(files):
            if os.path.splitext(name)[1].lower() not in VIDEO_EXT:
                continue
            src = os.path.join(root, name)
            stat = os.stat(src)
            duration = _probe_duration(ffmpeg, src) if ffmpeg else 0.0
            item = idx.add(kind="video", data=None, ext=os.path.splitext(name)[1].lower(),
                           src=src, category=guess_category(name),
                           captured=datetime.fromtimestamp(stat.st_mtime).strftime("%Y-%m-%d %H:%M"),
                           note=f"{stat.st_size / 1e6:.1f} MB"
                                + (f" · {int(duration // 60)}:{int(duration % 60):02d}" if duration else ""))
            if not ffmpeg or duration <= 0:
                notes.append(f"{name}: 未找到 ffmpeg 或无时长，视频只能人工看片选帧")
                continue
            for k, frac in enumerate((0.12, 0.45, 0.78)[:thumbs], 1):
                stamp = max(0.05, duration * frac)
                frame_path = os.path.join(idx.out_dir, f"{item['id']}f{k}.jpg")
                subprocess.run(
                    [ffmpeg, "-y", "-ss", f"{stamp:.2f}", "-i", src, "-frames:v", "1",
                     "-q:v", "2", frame_path],
                    capture_output=True)
                if os.path.exists(frame_path):
                    with open(frame_path, "rb") as fh:
                        data = fh.read()
                    from PIL import Image
                    with Image.open(frame_path) as im:
                        w, h = im.size
                    idx.add(kind="frame", data=data, ext=".jpg", src=src,
                            item_id=f"{item['id']}f{k}", width=w, height=h,
                            captured=f"00:{int(stamp // 60):02d}:{int(stamp % 60):02d}",
                            note=f"来自 {os.path.basename(src)}")
    return notes


def write_outputs(idx: Index, out_dir: str, manifest_path: str) -> None:
    body = {
        "generated": datetime.now().strftime("%Y-%m-%d %H:%M"),
        "counts": {
            "course": sum(1 for i in idx.items if i["kind"] == "course"),
            "photo": sum(1 for i in idx.items if i["kind"] == "photo"),
            "video": sum(1 for i in idx.items if i["kind"] == "video"),
            "frame": sum(1 for i in idx.items if i["kind"] == "frame"),
        },
        "items": [{k: v for k, v in i.items() if k != "file"} | {"abs": i["file"]}
                  for i in idx.items],
    }
    with open(manifest_path, "w", encoding="utf-8") as fh:
        json.dump(body, fh, ensure_ascii=False, indent=2)

    lines = ["| id | 类型 | 来源 | 页/片 | 尺寸 | 分类 |", "|---|---|---|---|---|---|"]
    for item in idx.items:
        loc = f"p{item['page']}" if item["page"] else (f"s{item['slide']}" if item["slide"] else "—")
        lines.append(f"| `{item['id']}` | {item['kind']} | {item['source']} | {loc} | "
                     f"{item['width']}×{item['height']} | {item['category']} |")
    with open(os.path.join(out_dir, "media_index.md"), "w", encoding="utf-8") as fh:
        fh.write("# 素材索引\n\n" + "\n".join(lines) + "\n")


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Index images from courseware / photo folders")
    ap.add_argument("--course", action="append", default=[], help="PDF or PPTX (repeatable)")
    ap.add_argument("--photos", help="folder with classroom photos")
    ap.add_argument("--video", help="folder with classroom video clips")
    ap.add_argument("--out", default="media", help="output folder (default: ./media)")
    ap.add_argument("--manifest", default=None,
                    help="manifest path (default: <out>/media_manifest.json)")
    ap.add_argument("--min-px", type=int, default=MIN_PX_DEFAULT, help="skip images smaller than this")
    ap.add_argument("--pdf-pages", default="auto", choices=["auto", "all", "none"],
                    help="render whole PDF pages: auto = only pages carrying text or "
                         "vector art; none = only pull embedded rasters")
    ap.add_argument("--pdf-dpi", type=int, default=PDF_DPI_DEFAULT,
                    help="page render resolution (default %d, use 300 for print)"
                         % PDF_DPI_DEFAULT)
    args = ap.parse_args(argv)
    manifest_path = args.manifest or os.path.join(args.out, "media_manifest.json")

    idx = Index(args.out)
    notes = []
    courses = []
    for path in args.course:
        stem, ext = os.path.splitext(path)
        if ext.lower() == ".pdf":
            twin = stem + ".pptx"
            if os.path.exists(twin):
                notes.append(f"{os.path.basename(path)}: 同目录有 {os.path.basename(twin)}，改用原始 pptx 抽图"
                             "（PDF 是压缩导出版，图会糊）")
                path = twin
                ext = ".pptx"
        courses.append((path, ext))
    for path, ext in courses:
        if not os.path.exists(path):
            notes.append(f"missing: {path}")
            continue
        if ext.lower() == ".pdf":
            notes += extract_pdf(path, idx, args.min_px, args.pdf_pages, args.pdf_dpi)
        elif ext in (".pptx", ".ppt"):
            try:
                notes += extract_pptx(path, idx, args.min_px)
            except ImportError:
                # 没有 python-pptx 就回退到同目录的 PDF，而不是一张图都不出
                fallback = os.path.splitext(path)[0] + ".pdf"
                notes.append(f"{os.path.basename(path)}: 缺 python-pptx"
                             "（`pip install python-pptx` 可抽原始图）")
                if os.path.exists(fallback):
                    notes.append(f"  → 回退用 {os.path.basename(fallback)} 整页渲染，"
                                 f"{args.pdf_dpi} dpi")
                    notes += extract_pdf(fallback, idx, args.min_px,
                                         args.pdf_pages, args.pdf_dpi)
                else:
                    notes.append("  → 同目录也没有 PDF，这个课件抽不出图")
            except Exception as exc:  # noqa: BLE001
                notes.append(f"{os.path.basename(path)}: PPTX 读取失败（{exc}），"
                             "先另存为新版 .pptx")
                fallback = os.path.splitext(path)[0] + ".pdf"
                if os.path.exists(fallback):
                    notes.append(f"  → 回退用 {os.path.basename(fallback)} 整页渲染")
                    notes += extract_pdf(fallback, idx, args.min_px,
                                         args.pdf_pages, args.pdf_dpi)
        else:
            notes.append(f"unsupported course file: {path}")
    if args.photos:
        notes += index_photos(args.photos, idx, args.min_px)
    if args.video:
        notes += index_videos(args.video, idx)

    write_outputs(idx, args.out, manifest_path)
    counts = {k: sum(1 for i in idx.items if i["kind"] == k)
              for k in ("course", "photo", "video", "frame")}
    dup = sum(1 for i in idx.items if i["occurrences"] > 1)
    print(f"indexed: course {counts['course']}, photo {counts['photo']}, "
          f"video {counts['video']} (+{counts['frame']} frames), deduped {dup} -> {manifest_path}")
    for line in notes[:12]:
        print(f"  ! {line}")
    if not idx.items:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
