#!/usr/bin/env python3
"""素材来源自检 / media provenance linter  v1.1

发布用图默认只用真实素材：课堂实拍、课件/教材截图、视频帧、自己画的示意图。
AI 生成图原则上不放；确实需要（例如根本拍不到的概念示意）时，必须在 manifest
里写清模型，并在图注里标「AI 生成：<模型>」。

用法：
  python scripts/check_media.py -m media/media_manifest.json
  python scripts/check_media.py -m media/media_manifest.json --no-ai
  python scripts/check_media.py --selftest

manifest 每条素材可选字段（新清单由 extract_media.py 写入，旧清单可手工补）：
  origin      course | photo | video_frame | screenshot | diagram | ai
  ai_model    origin=ai 时必填，写模型名与版本，如 "Seedream 4.5"
  caption     图注原文；origin=ai 时必须含「AI 生成」
  used_as     cover | inline（cover 的 AI 图同样必须标注）

规则总览（7 条，三档）
  MED-001  error  AI 图未写模型（ai_model 空）
  MED-002  error  AI 图图注里没有「AI 生成」字样
  MED-003  error  origin 不在允许值里（写错等于没写）
  MED-004  warn   整份清单一条 origin 都没有，来源无法核对
  MED-005  error  --no-ai 模式下出现任何 AI 图
  MED-006  info   全部素材均为真实来源，可以按原样发布
  MED-007  warn   图片像素偏小（短边 <720 或宽 <1000），放大会糊

退出码：0 通过（可含 warn/info）、1 有 error、2 用法错误。
只读 manifest，不碰图片本身，不动稿子。

作者：SciPop 社媒工具（社团内部文件，禁止外传）
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Dict, List, Optional

VERSION = "1.1"
TOOL = "scipop-check-media"

ORIGINS = {"course", "photo", "video_frame", "screenshot", "diagram", "ai"}
REAL = ORIGINS - {"ai"}

RULES = [
    ("MED-001", "error", "AI 图未写模型", "ai_model 为空", "写模型名与版本，如 Seedream 4.5"),
    ("MED-002", "error", "AI 图图注未标注", "图注里没有「AI 生成」", "图注改成「AI 生成：<模型>｜说明…」"),
    ("MED-003", "error", "origin 取值非法", "不在 course/photo/video_frame/screenshot/diagram/ai 里", "改成允许值，写错等于没写"),
    ("MED-004", "warn", "整份清单没有来源字段", "旧清单缺 origin，无法核对是否 AI 图", "补 origin 后再发布"),
    ("MED-005", "error", "禁 AI 模式下出现 AI 图", "--no-ai 仍然含 origin=ai", "换真实素材，或去掉 --no-ai 并标注"),
    ("MED-006", "info", "全部为真实素材", "无 AI 生成图", "按原样发布即可"),
    ("MED-007", "warn", "图片像素偏小", "短边不足 720 或宽不足 1000，铺满版面会糊",
     "换原图；课件图从 .pptx 重抽，别用压缩导出的 PDF"),
]


class Finding:
    def __init__(self, code: str, level: str, title: str, where: str, detail: str, fix: str):
        self.code, self.level, self.title = code, level, title
        self.where, self.detail, self.fix = where, detail, fix

    def __str__(self) -> str:
        loc = f"[{self.where}] " if self.where else ""
        return f"{self.code} {self.level:5s} {loc}{self.title}：{self.detail} → {self.fix}"


class Report:
    def __init__(self) -> None:
        self.findings: List[Finding] = []

    def add(self, code: str, where: str, detail: str) -> None:
        for c, level, title, _d, fix in RULES:
            if c == code:
                self.findings.append(Finding(c, level, title, where, detail, fix))
                return
        raise KeyError(code)

    @property
    def errors(self) -> int:
        return sum(1 for f in self.findings if f.level == "error")

    @property
    def warns(self) -> int:
        return sum(1 for f in self.findings if f.level == "warn")

    def exit_code(self) -> int:
        return 1 if self.errors else 0

    def render(self) -> str:
        if not self.findings:
            return "素材来源 PASS（无 AI 图，也无来源缺失）"
        body = "\n".join(str(f) for f in self.findings)
        verdict = "FAIL" if self.errors else "PASS"
        return f"{body}\n\n{verdict} · error {self.errors} · warn {self.warns}"


def load_items(payload: object) -> List[Dict]:
    if isinstance(payload, dict):
        items = payload.get("items")
        if items is None:
            items = [v for v in payload.values() if isinstance(v, dict)]
        if not isinstance(items, list):
            raise ValueError("manifest 里找不到 items 数组")
        return [i for i in items if isinstance(i, dict)]
    if isinstance(payload, list):
        return [i for i in payload if isinstance(i, dict)]
    raise ValueError("manifest 结构不认识：应为 {\"items\": [...]} 或数组")


def check(items: List[Dict], no_ai: bool = False) -> Report:
    rep = Report()
    if not items:
        return rep

    tagged = [i for i in items if i.get("origin")]
    if not tagged:
        rep.add("MED-004", "", f"{len(items)} 条素材全部没有 origin 字段")
        return rep

    for it in items:
        ident = str(it.get("id") or it.get("path") or "?")
        origin = (it.get("origin") or "").strip()
        if not origin:
            rep.add("MED-004", ident, "这条缺 origin，来源不明")
            continue
        if origin not in ORIGINS:
            rep.add("MED-003", ident, f"origin=\"{origin}\"")
            continue
        if origin != "ai":
            continue
        model = (it.get("ai_model") or "").strip()
        if not model:
            rep.add("MED-001", ident, "origin=ai 但 ai_model 为空")
        caption = (it.get("caption") or "").strip()
        if "AI 生成" not in caption:
            rep.add("MED-002", ident, f"图注「{caption[:24] or '（空）'}」未标明 AI 生成")
        if no_ai:
            rep.add("MED-005", ident, f"AI 图（{model or '未写模型'}）出现在发布清单里")

    for it in items:
        if (it.get("origin") or "") == "ai":
            continue
        w = int(it.get("width") or 0)
        h = int(it.get("height") or 0)
        if not w or not h:
            continue
        if it.get("low_res") or min(w, h) < 720 or w < 1000:
            rep.add("MED-007", str(it.get("id") or "?"),
                    f"{w}×{h}，铺满 12cm 宽时约 {w / 12 * 2.54:.0f} dpi")

    if not any(f.level in ("error", "warn") for f in rep.findings):
        rep.add("MED-006", f"{len(items)} 条素材", "来源全部为真实拍摄/课件/截图/自绘")
    return rep


def selftest() -> int:
    ok = 0
    bad = 0

    def expect(name: str, cond: bool, extra: str = "") -> None:
        nonlocal ok, bad
        if cond:
            ok += 1
            print(f"  ok   {name}")
        else:
            bad += 1
            print(f"  FAIL {name} {extra}")

    # 1 全是真实素材 → 通过并给 info
    real = [
        {"id": "ph-01", "origin": "photo", "caption": "各组成品平铺"},
        {"id": "p005-1", "origin": "course", "caption": "PPT 第 5 页扎染过程图"},
    ]
    r = check(real)
    expect("真实素材 PASS", r.exit_code() == 0 and any(f.code == "MED-006" for f in r.findings), r.render())

    # 2 旧清单没有 origin → warn
    old = [{"id": "p001-1", "kind": "course"}]
    r = check(old)
    expect("缺 origin 给 warn", any(f.code == "MED-004" for f in r.findings), r.render())
    expect("缺 origin 不拦发布", r.exit_code() == 0, r.render())

    # 3 AI 图写了模型和图注 → 通过
    labeled = [{"id": "ai-01", "origin": "ai", "ai_model": "Seedream 4.5",
                "caption": "AI 生成：Seedream 4.5｜精油分子示意", "used_as": "inline"}]
    r = check(labeled)
    expect("AI 图已标注 PASS", r.exit_code() == 0, r.render())

    # 4 AI 图没模型 → error
    r = check([{"id": "ai-02", "origin": "ai", "caption": "AI 生成：某模型｜示意"}])
    expect("AI 图缺模型 error", any(f.code == "MED-001" and f.level == "error" for f in r.findings), r.render())
    expect("AI 图缺模型拦发布", r.exit_code() == 1, r.render())

    # 5 AI 图图注没写 AI 生成 → error
    r = check([{"id": "ai-03", "origin": "ai", "ai_model": "Seedream 4.5", "caption": "精油分子示意"}])
    expect("AI 图图注缺标注 error", any(f.code == "MED-002" for f in r.findings), r.render())

    # 6 origin 写错 → error
    r = check([{"id": "x", "origin": "网图", "caption": "网络图"}])
    expect("origin 非法 error", any(f.code == "MED-003" for f in r.findings), r.render())

    # 7 --no-ai 禁掉 AI 图
    r = check(labeled, no_ai=True)
    expect("--no-ai 拦 AI 图", any(f.code == "MED-005" for f in r.findings) and r.exit_code() == 1, r.render())

    # 8 真实清单跑 --no-ai 仍通过
    r = check(real, no_ai=True)
    expect("--no-ai 不影响真实素材", r.exit_code() == 0, r.render())

    # 9 低分辨率图 → warn，不拦发布
    small = [{"id": "p008-1", "origin": "course", "width": 435, "height": 629}]
    r = check(small)
    expect("低分辨率给 MED-007", any(f.code == "MED-007" for f in r.findings), r.render())
    expect("低分辨率不拦发布", r.exit_code() == 0, r.render())
    big = [{"id": "ph-01", "origin": "photo", "width": 3072, "height": 4096}]
    r = check(big)
    expect("高清图不触发 MED-007", not any(f.code == "MED-007" for f in r.findings), r.render())

    # 10 空清单不崩
    r = check([])
    expect("空清单不崩", r.exit_code() == 0, r.render())

    print()
    if bad:
        print(f"FAIL · {bad} 处失败")
        return 1
    print(f"PASS · {ok} 条断言")
    return 0


def backfill(path: Path) -> int:
    """把旧清单补齐 origin：只按 kind（抽图来源）推导，不猜图片内容。"""
    payload = json.loads(path.read_text(encoding="utf-8"))
    items = load_items(payload)
    mapping = {"course": "course", "photo": "photo", "frame": "video_frame",
               "screenshot": "screenshot", "diagram": "diagram"}
    filled = 0
    for it in items:
        if it.get("origin"):
            continue
        origin = mapping.get((it.get("kind") or "").strip())
        if origin:
            it["origin"] = origin
            filled += 1
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已补 origin {filled} 条（按 kind 推导，未改其它字段）")
    return 0


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(prog=TOOL, description="素材来源自检：AI 图必须标注，默认不放 AI 图")
    p.add_argument("-m", "--manifest", help="media_manifest.json 路径")
    p.add_argument("--no-ai", action="store_true", help="禁 AI：清单里出现任何 origin=ai 即失败")
    p.add_argument("--backfill", action="store_true", help="按 kind 给旧清单补 origin 字段")
    p.add_argument("--json", action="store_true", help="输出 JSON")
    p.add_argument("--list-rules", action="store_true", help="列出规则")
    p.add_argument("--selftest", action="store_true", help="自测")
    p.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")
    return p


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if args.selftest:
        print(f"{TOOL} selftest  v{VERSION}")
        return selftest()

    if args.list_rules:
        print(f"素材来源规则（{len(RULES)} 条）\n")
        for code, level, title, desc, fix in RULES:
            print(f"  {code}  [{level:5s}] {title} —— {desc}；处置：{fix}")
        return 0

    if not args.manifest:
        print("需要 -m media_manifest.json（或用 --selftest）", file=sys.stderr)
        return 2

    path = Path(args.manifest)
    if not path.exists():
        print(f"找不到 {path}", file=sys.stderr)
        return 2
    try:
        payload = json.loads(path.read_text(encoding="utf-8"))
        items = load_items(payload)
    except (json.JSONDecodeError, ValueError) as exc:
        print(f"manifest 读不了：{exc}", file=sys.stderr)
        return 2

    if args.backfill:
        return backfill(path)

    rep = check(items, no_ai=args.no_ai)
    if args.json:
        print(json.dumps({
            "tool": TOOL, "version": VERSION, "items": len(items), "no_ai": args.no_ai,
            "verdict": "FAIL" if rep.errors else "PASS",
            "findings": [f.__dict__ for f in rep.findings],
        }, ensure_ascii=False, indent=2))
    else:
        print(rep.render())
    return rep.exit_code()


if __name__ == "__main__":
    sys.exit(main())
