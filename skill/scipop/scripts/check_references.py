#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Reference gate linter / 文献引用核对门禁  v1.0
==============================================

与 `check_post.py`（能不能发）、`check_media.py`（图有没有出处）并列，本脚本核对
社媒稿件里的引用编号与文献清单是否对得上：编号能解析、字段齐全、链接与原文
语句在位、未核对完的状态没有被带进发布稿。

本脚本只做一致性检查，不检索文献、不判断科学结论本身对错；科学主张的多轮
检测见 `references/science-track.md`。

检查项
------
  REF-001 error  正文引用了 [R#]，清单里没有对应行
  REF-002 error  清单行缺必填字段（核心：编号/社媒语句/状态；已核对行另需论文/链接/原文相符句）
  REF-003 error  ref_id 重复
  REF-004 error  存在 unverified / conflict 未处置（--allow-pending 可降级为 warn）
  REF-005 warn   清单行在正文里从未被引用
  REF-006 error  链接不是 http(s)，且无 PMID / PMCID / DOI
  REF-007 warn   partial（间接支持），确认稿中口径已降级
  REF-008 warn   引出结论的说法（研究表明 / 证明 / 数据显示…）所在句没有引用编号

用法
----
    python check_references.py -f 成稿.md -r references.json
    python check_references.py -f 成稿.md -r references.json --json --strict
    python check_references.py -f 成稿.md -r references.json --allow-pending
    python check_references.py --selftest

退出码：0=通过；1=有 error（--strict 时含 warn）；2=参数 / IO / 解析错误。
"""

from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

MARKER_RE = re.compile(r"\[R(\d+)\]")
CLAIM_PHRASE_RE = re.compile(
    r"研究表明|根据研究|文献显示|有证据|已知|证明|数据显示|报告指出|科学家发现|研究发现|据统计"
)
REQUIRED_CORE = ["ref_id", "claim", "verification_status"]
REQUIRED_RESOLVED = ["matched_paper", "source_url", "original_sentence"]
VALID_STATUS = {"verified", "partial", "unverified", "conflict"}

RULES = {
    "REF-001": ("error", "cited marker has no reference row"),
    "REF-002": ("error", "reference row misses a required field"),
    "REF-003": ("error", "duplicate ref_id"),
    "REF-004": ("error", "unverified / conflict status left unresolved"),
    "REF-005": ("warn", "reference row is never cited in the draft"),
    "REF-006": ("error", "no http(s) URL and no PMID/PMCID/DOI"),
    "REF-007": ("warn", "partial match: draft wording must stay within what the source supports"),
    "REF-008": ("warn", "claiming phrase in a sentence with no reference marker"),
}


def load_json(path: Path) -> dict:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        print(f"error: file not found: {path}", file=sys.stderr)
        sys.exit(2)
    except json.JSONDecodeError as exc:
        print(f"error: invalid JSON: {exc}", file=sys.stderr)
        sys.exit(2)
    if not isinstance(data, dict) or not isinstance(data.get("references"), list):
        print("error: manifest must be an object with a 'references' list", file=sys.stderr)
        sys.exit(2)
    return data


def check(draft: str, rows: list[dict], allow_pending: bool) -> list[dict]:
    issues: list[dict] = []
    cited = {f"R{m}" for m in MARKER_RE.findall(draft)}

    by_id: dict[str, dict] = {}
    seen: set[str] = set()
    for row in rows:
        rid = str(row.get("ref_id", "")).strip()
        if rid in seen:
            issues.append({"code": "REF-003", "level": "error",
                           "message": f"duplicate ref_id {rid}", "evidence": rid})
        seen.add(rid)
        by_id[rid] = row

    for marker in sorted(cited):
        if marker not in by_id:
            issues.append({"code": "REF-001", "level": "error",
                           "message": f"[{marker}] cited in draft but missing from reference list",
                           "evidence": marker})

    for rid, row in by_id.items():
        status = str(row.get("verification_status", "")).strip()

        for field in REQUIRED_CORE:
            if not str(row.get(field, "")).strip():
                issues.append({"code": "REF-002", "level": "error",
                               "message": f"{rid}: missing field '{field}'", "evidence": rid})

        if status in {"verified", "partial"}:
            for field in REQUIRED_RESOLVED:
                if not str(row.get(field, "")).strip():
                    issues.append({"code": "REF-002", "level": "error",
                                   "message": f"{rid}: resolved row misses field '{field}'", "evidence": rid})

        if status and status not in VALID_STATUS:
            issues.append({"code": "REF-002", "level": "error",
                           "message": f"{rid}: invalid status '{status}'", "evidence": rid})
        if status in {"unverified", "conflict"}:
            level = "warn" if allow_pending else "error"
            issues.append({"code": "REF-004", "level": level,
                           "message": f"{rid}: status '{status}' must be resolved before publishing",
                           "evidence": rid})
        if status == "partial":
            issues.append({"code": "REF-007", "level": "warn",
                           "message": f"{rid}: partial match, keep draft wording within source support",
                           "evidence": rid})

        if status in {"verified", "partial"}:
            url = str(row.get("source_url", "")).strip()
            identifiers = [str(row.get(k, "")).strip() for k in ("pmid", "pmcid", "doi")]
            if not url.lower().startswith(("http://", "https://")) and not any(identifiers):
                issues.append({"code": "REF-006", "level": "error",
                               "message": f"{rid}: neither a URL nor PMID/PMCID/DOI present",
                               "evidence": rid})

        if rid not in cited:
            issues.append({"code": "REF-005", "level": "warn",
                           "message": f"{rid}: defined but never cited in draft", "evidence": rid})

    for sentence in re.split(r"[。！？\n]+", draft):
        if CLAIM_PHRASE_RE.search(sentence) and not MARKER_RE.search(sentence):
            excerpt = sentence.strip()[:40]
            issues.append({"code": "REF-008", "level": "warn",
                           "message": f"claiming phrase without reference: {excerpt}",
                           "evidence": excerpt})

    return issues


def selftest() -> int:
    draft_ok = "机理见 [R1]，灵敏度见 [R2]。"
    rows_ok = [
        {"ref_id": "R1", "claim": "c1", "matched_paper": "p1", "source_url": "https://pubmed.ncbi.nlm.nih.gov/1/",
         "original_sentence": "s1", "verification_status": "verified"},
        {"ref_id": "R2", "claim": "c2", "matched_paper": "p2", "source_url": "https://pubmed.ncbi.nlm.nih.gov/2/",
         "original_sentence": "s2", "verification_status": "partial"},
    ]
    issues = check(draft_ok, rows_ok, allow_pending=False)
    assert not [i for i in issues if i["level"] == "error"], issues

    draft_bad = "见 [R9]。"
    rows_bad = [{"ref_id": "R1", "verification_status": "unverified"}]
    issues_bad = check(draft_bad, rows_bad, allow_pending=False)
    codes = {i["code"] for i in issues_bad}
    assert {"REF-001", "REF-004", "REF-005"} <= codes, codes
    assert "REF-006" not in codes, codes

    issues_pending = check(draft_bad, rows_bad, allow_pending=True)
    assert not [i for i in issues_pending if i["code"] == "REF-004" and i["level"] == "error"]

    rows_missing = [{"ref_id": "R3", "claim": "c", "verification_status": "verified"}]
    issues_m = check("见 [R3]。", rows_missing, allow_pending=False)
    codes_m = {i["code"] for i in issues_m}
    assert {"REF-002", "REF-006"} <= codes_m, codes_m

    issues_claim = check("研究表明该反应会放热。", [], allow_pending=True)
    assert any(i["code"] == "REF-008" for i in issues_claim), issues_claim

    print("selftest OK — check_references v1.1")
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Reference gate: check draft citations against the reference manifest")
    ap.add_argument("-f", "--draft", help="draft markdown/text file")
    ap.add_argument("-r", "--references", help="references.json manifest")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="warn counts as failure")
    ap.add_argument("--allow-pending", action="store_true", help="downgrade unresolved status to warn")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        return selftest()
    if not args.draft or not args.references:
        print("error: -f and -r are required (unless --selftest)", file=sys.stderr)
        return 2

    draft = Path(args.draft).read_text(encoding="utf-8")
    manifest = load_json(Path(args.references))
    issues = check(draft, manifest["references"], args.allow_pending)

    n_error = sum(i["level"] == "error" for i in issues)
    n_warn = sum(i["level"] == "warn" for i in issues)
    n_info = sum(i["level"] == "info" for i in issues)
    failed = n_error > 0 or (args.strict and n_warn > 0)
    verdict = "FAIL" if failed else "PASS"

    report = {
        "tool": "check_references",
        "version": "1.1",
        "source": args.draft,
        "summary": {"error": n_error, "warn": n_warn, "info": n_info,
                    "verdict": verdict, "strict": args.strict,
                    "exit_code": 1 if failed else 0},
        "issues": issues,
    }

    if args.json:
        print(json.dumps(report, ensure_ascii=False, indent=2))
    else:
        for i in issues:
            print(f"[{i['level'].upper()}] {i['code']} {i['message']}")
        print(f"\n{verdict} — error {n_error} · warn {n_warn}")
    return report["summary"]["exit_code"]


if __name__ == "__main__":
    raise SystemExit(main())
