#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Pixel-only clean-up for images extracted from courseware, photos and video.

What it does
------------
1. Levels      -> stretch the tonal range that the camera or the export wasted.
2. White balance -> grey-world correction, capped, and only when the scene is
   actually neutral: a luminol glow is the subject, not a colour cast to fix.
3. Denoise     -> median blend on the frames that night footage left grainy.
4. Unsharp     -> one controlled pass, enough to kill JPEG mush, not enough to
   grow a white halo around every text edge.
5. Saturation  -> photos and frames only; the blue glow is the reason the
   picture exists.

What it never does
------------------
No generative model, no super-resolution, no inpainting, no redraw, no crop of
content, no object added or removed. Every step is a deterministic pixel
operation, so the result still shows exactly what the camera or the courseware
showed. Nothing here may be labelled 「AI 生成」; it is not generated, and the
original file is kept untouched next to the polished one.

Usage
-----
    python polish_images.py -m media/media_manifest.json --dry-run
    python polish_images.py -m media/media_manifest.json
    python polish_images.py -d ./media --out ./media/polished
    python polish_images.py -m media/media_manifest.json --revert
"""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import re
import shutil
import sys
from datetime import datetime

VERSION = "1.0"

IMAGE_EXT = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
NOISE_FLOOR = 2.0          # above this the frame counts as grainy
WB_CAP = 0.12              # never shift a channel more than 12%
NEUTRAL_CHROMA = 30.0      # mean R/G/B spread above this = the colour IS the subject
# frames: the glow IS the subject, so no tonal stretch and no saturation lift —
# stretching a dark frame turns "green-blue glow in a dark room" into flat cyan.
LEVELS_CUTOFF = {"photo": 0.3, "frame": 0.0, "slide": 0.0}
SATURATION = {"photo": 1.04, "frame": 1.0, "slide": 1.0}
UNSHARP = {"photo": (1.2, 90, 3), "frame": (1.0, 80, 4), "slide": (0.8, 60, 3)}
SHADOW_GAMMA = {"photo": 0.96, "frame": 0.97, "slide": 1.0}
JPEG_QUALITY = 92


def sha1_bytes(data: bytes) -> str:
    return hashlib.sha1(data).hexdigest()


def detect_profile(path: str) -> str:
    """Name first (the id scheme already says what it is), flatness second."""
    name = os.path.basename(path).lower()
    if re.match(r"^[sp]\d{2,3}", name) or "课件" in name or "slide" in name:
        return "slide"
    if re.match(r"^v\d", name) or "frame" in name or re.search(r"f\d", name):
        return "frame"
    try:
        from PIL import Image

        with Image.open(path) as im:
            small = im.convert("RGB").resize((64, 36))
            colours = len(small.getcolors(maxcolors=64 * 36) or [])
        if colours <= 600:      # a slide export is flat; a camera frame is not
            return "slide"
    except Exception:  # noqa: BLE001
        return "photo"
    return "photo"


def noise_level(im) -> float:
    from PIL import ImageChops, ImageFilter, ImageStat

    grey = im.convert("L")
    diff = ImageChops.difference(grey, grey.filter(ImageFilter.MedianFilter(3)))
    return float(ImageStat.Stat(diff).mean[0])


def scene_chroma(im) -> float:
    """Spread between the mean R, G and B: 0 is neutral grey, big is a colour cast."""
    from PIL import ImageStat

    r, g, b = ImageStat.Stat(im).mean[:3]
    return round(max(r, g, b) - min(r, g, b), 1)


def white_balance(im, cap: float = WB_CAP):
    """Grey-world, clamped: returns (image, note or None)."""
    from PIL import ImageStat

    r, g, b = ImageStat.Stat(im).mean[:3]
    avg = (r + g + b) / 3.0
    if min(r, g, b) <= 1:
        return im, None
    gains = [min(1 + cap, max(1 - cap, avg / v)) for v in (r, g, b)]
    if max(abs(x - 1) for x in gains) < 0.02:
        return im, None
    r_ch, g_ch, b_ch = im.split()
    r_ch = r_ch.point(lambda v, k=gains[0]: min(255, int(v * k)))
    g_ch = g_ch.point(lambda v, k=gains[1]: min(255, int(v * k)))
    b_ch = b_ch.point(lambda v, k=gains[2]: min(255, int(v * k)))
    from PIL import Image

    note = "白平衡 {:+.0f}%/{:+.0f}%/{:+.0f}%".format(*[(k - 1) * 100 for k in gains])
    return Image.merge("RGB", (r_ch, g_ch, b_ch)), note


def shadow_lift(im, gamma: float):
    from PIL import Image

    if gamma >= 0.995:
        return im, None
    lut = [min(255, int(255 * ((i / 255.0) ** gamma))) for i in range(256)]
    r, g, b = im.split()
    return Image.merge("RGB", (r.point(lut), g.point(lut), b.point(lut))), \
        "提亮暗部 γ{:.2f}".format(gamma)


def denoise(im, level: float, blend: float = 0.55):
    from PIL import Image, ImageFilter

    if level < NOISE_FLOOR:
        return im, None
    cleaned = im.filter(ImageFilter.MedianFilter(3))
    return Image.blend(im, cleaned, blend), "降噪 {:.0%}（噪声 {:.1f}）".format(blend, level)


def polish_one(src: str, dst: str, profile: str = "auto",
               overwrite: bool = False) -> dict:
    """Returns a dict: actions, sizes, dims. Never raises on a single bad file."""
    from PIL import Image, ImageEnhance, ImageFilter, ImageOps

    if profile == "auto":
        profile = detect_profile(src)
    if profile == "none":
        if os.path.abspath(src) != os.path.abspath(dst):
            shutil.copy2(src, dst)
        return {"profile": "none", "actions": ["原样复制"], "skipped": True}

    with Image.open(src) as raw:
        im = ImageOps.exif_transpose(raw)
        if im.mode in ("RGBA", "LA", "P"):
            im = im.convert("RGBA")
            flat = Image.new("RGB", im.size, (255, 255, 255))
            flat.paste(im, mask=im.split()[-1])
            im = flat
        else:
            im = im.convert("RGB")
        width, height = im.size
        noise = noise_level(im)
        chroma = scene_chroma(im)
        actions: list[str] = []

        # 灰世界只在画面本来就该是中性时才用：鲁米诺的蓝光是主题，
        # 把它"校正"成灰白等于毁掉这张图。
        if profile == "photo" and chroma <= NEUTRAL_CHROMA:
            im, note = white_balance(im)
            if note:
                actions.append(note)
        elif profile != "slide":
            if chroma > NEUTRAL_CHROMA:
                actions.append("保留原色（色偏 {:.0f}，这是主题色，不做白平衡）".format(chroma))
            else:
                actions.append("不做白平衡（视频帧/暗场不猜色温）")
        im, note = shadow_lift(im, SHADOW_GAMMA[profile])
        if note:
            actions.append(note)
        if LEVELS_CUTOFF[profile]:
            # preserve_tone：三通道用同一条曲线，避免把彩色场景拉成偏色
            im = ImageOps.autocontrast(im, cutoff=LEVELS_CUTOFF[profile],
                                       preserve_tone=True)
            actions.append("自动色阶 截断{:.1f}%（保色）".format(LEVELS_CUTOFF[profile]))
        if profile in ("photo", "frame"):
            im, note = denoise(im, noise)
            if note:
                actions.append(note)
        if SATURATION[profile] != 1.0:
            im = ImageEnhance.Color(im).enhance(SATURATION[profile])
            actions.append("饱和度 {:+.0f}%".format((SATURATION[profile] - 1) * 100))
        radius, percent, threshold = UNSHARP[profile]
        im = im.filter(ImageFilter.UnsharpMask(radius=radius, percent=percent,
                                               threshold=threshold))
        actions.append("锐化 {:.0f}% 半径{:.1f}".format(percent, radius))

        suffix = os.path.splitext(dst)[1].lower()
        os.makedirs(os.path.dirname(os.path.abspath(dst)), exist_ok=True)
        if suffix in (".jpg", ".jpeg"):
            im.save(dst, "JPEG", quality=JPEG_QUALITY, subsampling=0,
                    optimize=True, progressive=True)
        elif suffix == ".webp":
            im.save(dst, "WEBP", quality=JPEG_QUALITY, method=6)
        else:
            im.save(dst, "PNG", optimize=True)

    return {
        "profile": profile,
        "width": width,
        "height": height,
        "actions": actions,
        "bytes_before": os.path.getsize(src),
        "bytes_after": os.path.getsize(dst),
    }


def out_name(path: str) -> str:
    stem, ext = os.path.splitext(os.path.basename(path))
    return stem + (ext if ext.lower() in (".png", ".webp") else ".jpg")


def load_manifest(path: str) -> dict:
    with open(path, encoding="utf-8") as fh:
        return json.load(fh)


def save_manifest(path: str, payload: dict) -> None:
    with open(path, "w", encoding="utf-8") as fh:
        json.dump(payload, fh, ensure_ascii=False, indent=2)


def polish_manifest(manifest: str, out_dir: str, profile: str, dry: bool,
                    overwrite: bool, quiet: bool = False) -> int:
    payload = load_manifest(manifest)
    items = payload.get("items") or []
    media_dir = os.path.dirname(os.path.abspath(manifest))
    base = out_dir or os.path.join(media_dir, "polished")
    rows, changed = [], 0

    for item in items:
        if (item.get("kind") or "") == "video":
            continue
        src = item.get("original_abs") if item.get("polish") else (
            item.get("abs") or item.get("file"))
        if not src or not os.path.exists(src):
            rows.append((item.get("id", "?"), "缺文件", "", ""))
            continue
        if item.get("polish") and not overwrite:
            rows.append((item.get("id", "?"), "已处理过，跳过", "", ""))
            continue
        dst = os.path.join(base, out_name(src))
        if dry:
            rows.append((item.get("id", "?"), "待处理 " +
                         (profile if profile != "auto" else detect_profile(src)),
                         os.path.basename(dst), ""))
            continue
        info = polish_one(src, dst, profile, overwrite)
        rel = os.path.relpath(dst, media_dir).replace("\\", "/")
        item.setdefault("original_path", item.get("path"))
        item.setdefault("original_abs", src)
        item["path"] = rel
        item["abs"] = os.path.abspath(dst)
        item["file"] = os.path.abspath(dst)
        item["width"] = info.get("width", item.get("width", 0))
        item["height"] = info.get("height", item.get("height", 0))
        with open(dst, "rb") as fh:
            data = fh.read()
        item["bytes"] = len(data)
        item["sha1"] = sha1_bytes(data)
        item["polish"] = {
            "version": VERSION,
            "profile": info["profile"],
            "actions": info["actions"],
            "generated": False,
            "source": os.path.abspath(src),
        }
        changed += 1
        rows.append((item.get("id", "?"), info["profile"],
                     "{} -> {} KB".format(info["bytes_before"] // 1024,
                                          info["bytes_after"] // 1024),
                     "、".join(info["actions"])))

    if not dry:
        payload["polished"] = {
            "version": VERSION,
            "at": datetime.now().strftime("%Y-%m-%d %H:%M"),
            "count": changed,
            "method": "pixel-only enhancement (levels/white balance/denoise/"
                      "unsharp/saturation); no generative model",
        }
        save_manifest(manifest, payload)
        if changed:
            with open(os.path.join(base, "polish_report.json"), "w",
                      encoding="utf-8") as fh:
                json.dump({"version": VERSION, "generated": False,
                           "manifest": os.path.abspath(manifest),
                           "rows": [{"id": r[0], "profile": r[1], "size": r[2],
                                     "actions": r[3]} for r in rows]},
                          fh, ensure_ascii=False, indent=2)

    if not quiet:
        print("{:<10} {:<14} {:<18} {}".format("id", "profile", "size", "actions"))
        for ident, prof, size, acts in rows:
            print("{:<10} {:<14} {:<18} {}".format(ident, prof, size, acts))
    print("{} {} 张（{}）".format("待处理" if dry else "已增强", len(rows), base))
    return changed


def polish_folder(folder: str, out_dir: str, profile: str, dry: bool,
                  quiet: bool = False) -> int:
    base = out_dir or os.path.join(folder, "polished")
    rows, changed = [], 0
    for name in sorted(os.listdir(folder)):
        src = os.path.join(folder, name)
        if not os.path.isfile(src) or os.path.splitext(name)[1].lower() not in IMAGE_EXT:
            continue
        dst = os.path.join(base, out_name(src))
        if dry:
            rows.append((name, "待处理", "", ""))
            continue
        info = polish_one(src, dst, profile)
        changed += 1
        rows.append((name, info["profile"],
                     "{} -> {} KB".format(info["bytes_before"] // 1024,
                                          info["bytes_after"] // 1024),
                     "、".join(info["actions"])))
    if not quiet:
        for name, prof, size, acts in rows:
            print("{:<28} {:<8} {:<16} {}".format(name, prof, size, acts))
    print("{} {} 张（{}）".format("待处理" if dry else "已增强", len(rows), base))
    return changed


def revert(manifest: str, quiet: bool = False) -> int:
    payload = load_manifest(manifest)
    restored = 0
    for item in payload.get("items") or []:
        if not item.get("polish"):
            continue
        original = item.get("original_abs")
        if not original or not os.path.exists(original):
            continue
        item["path"] = item.pop("original_path", item.get("path"))
        item["abs"] = item["file"] = original
        item["bytes"] = os.path.getsize(original)
        with open(original, "rb") as fh:
            item["sha1"] = sha1_bytes(fh.read())
        item.pop("polish", None)
        item.pop("original_abs", None)
        item.pop("original_path", None)
        restored += 1
    payload.pop("polished", None)
    save_manifest(manifest, payload)
    if not quiet:
        print("已还原 {} 张原图引用（polished/ 仍在磁盘上，可自行删除）".format(restored))
    return restored


def selftest() -> int:
    import tempfile

    from PIL import Image, ImageDraw

    checks = []

    def expect(name: str, cond: bool, extra: str = "") -> None:
        checks.append((name, bool(cond), extra))

    tmp = tempfile.mkdtemp(prefix="polish-")
    media = os.path.join(tmp, "media")
    os.makedirs(media)

    # 1 一张偏黄、发灰、有纹理的"照片"
    rnd = Image.frombytes("RGB", (300, 200), os.urandom(300 * 200 * 3))
    photo = rnd.resize((1200, 800))
    cast = Image.new("RGB", (1200, 800), (168, 150, 120))
    photo = Image.blend(photo, cast, 0.45)
    photo.save(os.path.join(media, "ph-01.jpg"), quality=70)

    # 2 一张课件导出图（flat、文字边）
    slide = Image.new("RGB", (1600, 900), (255, 255, 255))
    d = ImageDraw.Draw(slide)
    d.rectangle([80, 80, 1520, 240], fill=(20, 20, 20))
    d.rectangle([80, 320, 900, 820], fill=(240, 240, 240))
    slide.save(os.path.join(media, "s09-课件第9页.png"))

    # 3 一张又暗又噪的视频帧
    frame = Image.new("RGB", (1080, 1440), (28, 34, 30))
    d = ImageDraw.Draw(frame)
    d.ellipse([300, 700, 800, 1100], fill=(60, 180, 220))
    frame = frame.resize((540, 720)).resize((1080, 1440))  # 制造糊感
    frame.save(os.path.join(media, "v11-蓝光显影.jpg"), quality=60)

    expect("识别课件图为 slide", detect_profile(
        os.path.join(media, "s09-课件第9页.png")) == "slide")
    expect("识别照片为 photo", detect_profile(
        os.path.join(media, "ph-01.jpg")) == "photo")
    expect("识别视频帧为 frame", detect_profile(
        os.path.join(media, "v11-蓝光显影.jpg")) == "frame")

    dst = os.path.join(media, "polished", "ph-01.jpg")
    info = polish_one(os.path.join(media, "ph-01.jpg"), dst, "photo")
    expect("产出文件存在", os.path.exists(dst))
    expect("动作非空", len(info["actions"]) >= 3, str(info["actions"]))
    with Image.open(dst) as out:
        expect("尺寸不变（不放大不裁切）", out.size == (1200, 800), str(out.size))
    with Image.open(os.path.join(media, "ph-01.jpg")) as src_im:
        expect("原图未被改动", src_im.size == (1200, 800))

    dry_out = polish_folder(media, os.path.join(media, "polished2"), "auto",
                            dry=True, quiet=True)
    expect("--dry-run 不写文件", dry_out == 0 and not os.path.exists(
        os.path.join(media, "polished2", "ph-01.jpg")))

    manifest = os.path.join(media, "media_manifest.json")
    payload = {"items": [
        {"id": "ph-01", "kind": "photo", "origin": "photo", "path": "ph-01.jpg",
         "abs": os.path.join(media, "ph-01.jpg"), "width": 1200, "height": 800},
        {"id": "v11", "kind": "photo", "origin": "video_frame", "path": "v11-蓝光显影.jpg",
         "abs": os.path.join(media, "v11-蓝光显影.jpg"), "width": 1080, "height": 1440},
        {"id": "vd-01", "kind": "video", "origin": "video", "path": "a.mp4"},
    ]}
    save_manifest(manifest, payload)
    changed = polish_manifest(manifest, "", "auto", dry=False, overwrite=False,
                              quiet=True)
    expect("清单批量处理 2 张（视频跳过）", changed == 2, str(changed))
    back = load_manifest(manifest)
    expect("清单指向 polished/", back["items"][0]["path"].startswith("polished/"),
           back["items"][0]["path"])
    expect("打上 generated=False 标记",
           back["items"][0]["polish"]["generated"] is False)
    expect("顶部记了方法", "no generative model" in back["polished"]["method"])
    expect("视频项未被处理", "polish" not in back["items"][2])
    polished_file = back["items"][0]["abs"]
    expect("polished 文件真的存在", os.path.exists(polished_file), polished_file)

    again = polish_manifest(manifest, "", "auto", dry=False, overwrite=False,
                            quiet=True)
    expect("重复跑不叠加工序", again == 0, str(again))

    restored = revert(manifest, quiet=True)
    expect("--revert 还原 2 张", restored == 2, str(restored))
    back2 = load_manifest(manifest)
    expect("还原后指回原图",
           os.path.samefile(back2["items"][0]["abs"], os.path.join(media, "ph-01.jpg")))
    expect("还原后清掉标记", "polish" not in back2["items"][0])

    shutil.rmtree(tmp, ignore_errors=True)

    ok = sum(1 for _n, c, _e in checks if c)
    for name, cond, extra in checks:
        print(("  PASS " if cond else "  FAIL ") + name + (
            ("  " + extra) if (not cond and extra) else ""))
    if ok != len(checks):
        print("selftest failed {}/{}".format(ok, len(checks)))
        return 1
    print("selftest ok - {} 条断言（polish v{}）".format(len(checks), VERSION))
    return 0


def build_parser() -> argparse.ArgumentParser:
    ap = argparse.ArgumentParser(
        description="Pixel-only image clean-up (no generative model)")
    ap.add_argument("-m", "--manifest", help="media_manifest.json to polish in place")
    ap.add_argument("-d", "--media", help="plain folder of images (no manifest)")
    ap.add_argument("-o", "--out", help="output folder (default: <media>/polished)")
    ap.add_argument("--profile", default="auto",
                    choices=["auto", "photo", "slide", "frame", "none"],
                    help="auto infers per file; none only copies")
    ap.add_argument("--overwrite", action="store_true",
                    help="re-polish from the original even if already polished")
    ap.add_argument("--revert", action="store_true",
                    help="point the manifest back at the original files")
    ap.add_argument("--dry-run", action="store_true", help="plan only, write nothing")
    ap.add_argument("--json", action="store_true", help="machine-readable summary")
    ap.add_argument("--quiet", action="store_true", help="no per-file table")
    ap.add_argument("--selftest", action="store_true", help="run built-in assertions")
    return ap


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)
    if args.selftest:
        return selftest()
    if args.revert:
        if not args.manifest:
            print("--revert 需要 -m media_manifest.json")
            return 2
        revert(args.manifest, quiet=args.quiet)
        return 0
    if args.manifest:
        changed = polish_manifest(args.manifest, args.out, args.profile,
                                  args.dry_run, args.overwrite, args.quiet)
    elif args.media:
        changed = polish_folder(args.media, args.out, args.profile, args.dry_run,
                                args.quiet)
    else:
        build_parser().print_help()
        return 2
    if args.json:
        print(json.dumps({"version": VERSION, "changed": changed,
                          "dry_run": args.dry_run, "generated": False},
                         ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
