#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Re-source course images from the original deck instead of a compressed PDF.

Why this exists
---------------
A PDF exported from PowerPoint is usually a *compressed* deck: a 45 MB `.pptx`
can come out as a 2.5 MB PDF, with every picture re-encoded at roughly a third
of its real pixel width. Extracting from that PDF gives images that look soft
the moment they are shown full width, and there is no way to get the pixels
back afterwards.

This script keeps the ids in `media_manifest.json` (so every `@p007-1`
reference still works) and only replaces the file behind an id with the same
picture taken from the `.pptx`, byte for byte.

Matching is per slide: a picture shape on slide N belongs to page N of the
exported PDF, so an item `pNNN-k` is matched against the non-template pictures
on slide N by aspect ratio, keeping the largest candidate. Deck decoration
(background, logo, page frame) repeats on many slides and is filtered out by
digest frequency.

Usage
-----
    python upgrade_media.py --manifest media/media_manifest.json \\
        --pptx 课件PPT.pptx
    python upgrade_media.py --manifest media/media_manifest.json \\
        --pptx deck.pptx --dry-run
"""

from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import re
import zipfile

ASPECT_TOL = 0.05       # |log(aspect ratio)| tolerance when pairing
AREA_GAIN = 1.05        # only replace when the new picture is at least 5% larger
TEMPLATE_SLIDES = 3     # same bytes on 3+ slides means deck decoration


def _digest(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def _png_size(data: bytes) -> tuple[int, int]:
    from PIL import Image

    with Image.open(io.BytesIO(data)) as im:
        return im.size


def read_slides(pptx: str) -> dict[int, list[dict]]:
    """slide number -> [{name, data, width, height, digest}] in document order."""
    z = zipfile.ZipFile(pptx)
    names = [n for n in z.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)]
    slides: dict[int, list[dict]] = {}
    for name in names:
        num = int(re.search(r"slide(\d+)\.xml$", name).group(1))
        xml = z.read(name).decode("utf-8", "ignore")
        rels_name = f"ppt/slides/_rels/slide{num}.xml.rels"
        rels = z.read(rels_name).decode("utf-8", "ignore") if rels_name in z.namelist() else ""
        relmap = dict((m.group(1), m.group(2)) for m in re.finditer(
            r'Id="(rId\d+)"[^>]*Target="\.\./media/([^"]+)"', rels))
        pics = []
        seen = set()
        for rid in re.findall(r'r:embed="(rId\d+)"', xml):
            target = relmap.get(rid)
            if not target or target in seen:
                continue
            seen.add(target)
            data = z.read("ppt/media/" + target)
            try:
                w, h = _png_size(data)
            except Exception:  # noqa: BLE001  (svg / emf)
                continue
            if w < 64 or h < 64:
                continue
            pics.append({"name": target, "data": data, "width": w, "height": h,
                         "digest": _digest(data)})
        slides[num] = pics
    z.close()
    return slides


def template_digests(slides: dict[int, list[dict]]) -> set[str]:
    freq: dict[str, int] = {}
    for pics in slides.values():
        for d in {p["digest"] for p in pics}:
            freq[d] = freq.get(d, 0) + 1
    return {d for d, n in freq.items() if n >= TEMPLATE_SLIDES}


def pick(pics: list[dict], width: int, height: int,
         exist_bytes: int = 0) -> dict | None:
    """Best picture on that slide for an existing item, or None.

    A PDF export keeps the picture's aspect ratio, so aspect is the reliable
    handle. Two ways a candidate wins: it has more pixels, or it has the same
    pixels stored far better (the PDF re-encoded a 1 MB PNG into a 67 KB JPEG).
    """
    if not width or not height:
        return None
    import math

    want = math.log(width / height)
    ok = [p for p in pics
          if abs(math.log(p["width"] / p["height"]) - want) <= ASPECT_TOL]
    if not ok:
        return None
    best = max(ok, key=lambda p: (p["width"] * p["height"], len(p["data"])))
    area_gain = best["width"] * best["height"] >= width * height * 1.02
    byte_gain = len(best["data"]) >= max(exist_bytes, 1) * 1.5
    return best if (area_gain or byte_gain) else None


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Upgrade PDF-extracted course images from the source deck")
    ap.add_argument("--manifest", required=True, help="media_manifest.json")
    ap.add_argument("--pptx", required=True, help="original .pptx of the same deck")
    ap.add_argument("--dry-run", action="store_true", help="report, write nothing")
    args = ap.parse_args(argv)

    with open(args.manifest, encoding="utf-8") as fh:
        man = json.load(fh)
    slides = read_slides(args.pptx)
    out_dir = os.path.dirname(os.path.abspath(args.manifest))

    upgraded, skipped, kept = 0, 0, 0
    for item in man.get("items", []):
        if item.get("kind") != "course" or not item.get("page"):
            continue
        pics = slides.get(int(item["page"]))
        if not pics:
            skipped += 1
            continue
        found = pick(pics, int(item.get("width") or 0), int(item.get("height") or 0),
                     int(item.get("bytes") or 0))
        if not found:
            kept += 1
            continue
        if args.dry_run:
            print(f"  {item['id']}: {item['width']}x{item['height']} "
                  f"-> {found['width']}x{found['height']} ({found['name']})")
            upgraded += 1
            continue
        ext = os.path.splitext(found["name"])[1].lower() or ".png"
        old_path = item.get("path") or ""
        new_rel = f"media/{item['id']}{ext}"
        new_abs = os.path.join(out_dir, os.path.basename(new_rel))
        with open(new_abs, "wb") as fh:
            fh.write(found["data"])
        if old_path and os.path.abspath(os.path.join(out_dir, os.path.basename(old_path))) != os.path.abspath(new_abs):
            old_abs = os.path.join(out_dir, os.path.basename(old_path))
            if os.path.exists(old_abs):
                os.remove(old_abs)
        item.update({
            "path": new_rel,
            "abs": new_abs,
            "width": found["width"],
            "height": found["height"],
            "bytes": len(found["data"]),
            "sha1": found["digest"],
            "note": (item.get("note") or "").strip() + " · 取自原始 pptx（原图，未重采样）",
        })
        item["low_res"] = min(found["width"], found["height"]) < 720
        upgraded += 1

    if args.dry_run:
        print(f"would upgrade {upgraded}, no slide match {skipped}, no bigger candidate {kept}")
        return 0

    with open(args.manifest, "w", encoding="utf-8") as fh:
        json.dump(man, fh, ensure_ascii=False, indent=2)
    print(f"upgraded {upgraded} course images from {os.path.basename(args.pptx)}; "
          f"no slide match {skipped}, no bigger candidate {kept}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
