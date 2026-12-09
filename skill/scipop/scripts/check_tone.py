#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SciPop 去 AI 味自检 / 本课程 de-AI-tone linter  v1.4
===============================================

把《SciPop》内嵌的「去 AI 味」规则做成机器可跑的版本：只查读起来像模型写的
句式与结构，不改写、不动事实。和 `check_post.py`（合规/平台指标）分工：

    check_post.py   管「能不能发」：字数、结构、声明、标签、单位、图片位
    check_tone.py   管「像不像人写的」：套话、抽象大词、假深刻、强行升华、结构过匀

设计原则
--------
1. 只查可定位的句式与剂量，不查单词：单个「首先」不是问题，成组出现才是。
2. 每条问题给稳定 code（T-001…），带原文证据与改法，可回归、可跨轮引用。
3. 保护事实：数字、单位、化学式、引用、图片位、声明块一律不当 AI 味改。
4. 退出码与 check_post.py 一致：0=通过，1=有 error（--strict 时含 warn），2=参数/IO 错误。
5. 不改写正文：本脚本只出诊断。改写由模型按 references/human-signal.md 执行。

规则总览（24 条，四档）
------------------------
  T-001  error  时代背景套话开场（随着…的发展 / 在这个…的时代 / 众所周知）
  T-002  warn   三段式连接词成组（首先…其次…最后 / 一方面…另一方面）
  T-003  warn   抽象大词堆叠（赋能/闭环/抓手/维度/底层逻辑…）
  T-004  warn   假高层概括（从本质上说 / 不仅是…更是 / 不是…而是）
  T-005  warn   无效辩证（既要…也要 / 理性看待 / 没有绝对的对错）
  T-006  warn   强行升华收尾（未来可期 / 无限可能 / 让我们…）
  T-007  warn   装饰性比喻（宛如/画卷/交织/勾勒/绽放/彰显/赋予）
  T-008  warn   空洞评价（令人惊叹 / 震撼人心 / 不得不说）
  T-009  info   程度副词堆砌（深刻地/极大地/有效地/显著地）
  T-010  info   破折号过密（每千字 >3 个「——」）
  T-011  info   概念引号过多（普通词被“”包成术语，≥8 处）
  T-012  info   段落长度过匀（标准差/均值 <0.18，读起来像模板）
  T-013  warn   AI 式设问连发（300 字内 ≥3 个问号）
  T-014  warn   事实锚点不足（数字/单位/年份/专名密度过低）
  T-015  info   全篇无第一人称（没有「我/我们/咱」，缺在场感）
  T-016  warn   客服/公文腔（希望对你有帮助 / 感谢阅读 / 烦请知悉）
  T-017  warn   三连排比（更…更…更 / 是…是…是 / 让…让…让）
  T-018  info   过渡句公式化（接下来，我们将 / 下面让我们 / 首先来看）
  T-019  warn   空转判断（这件事告诉我们 / 由此可见 / 这说明了一个道理）
  T-020  info   符号堆砌（emoji 每 200 字 >3 个，或「！！」连串；单个感叹号不算）
  T-021  warn   伪诗意空镜句（就直接放在这里 / 一节课告诉你 / 故事从这里开始）
  T-022  info   小红书通篇无 emoji（≥100 字且 0 个，提示补 1–3 个语义 emoji）
  T-023  warn   指令腔（一条条过 / 给你们看 / 别自己加，像教程脚本）
  T-024  info   硬否定扎堆（每 300 字 >3 处别/不要，安全句豁免）

口径（v1.1 起）
---------------
人感分只作参考，不拦发布：拦发布的只有 error，warn 需人判。
口语化、短句、第一人称、按语义放的少量 emoji、单个感叹号、波浪线（～）、
语气词（哦/啊/啦）和颜文字都是正常写法，不算 AI 味；
真正要改的是套话、假深刻、堆砌大词，以及 v1.1 新增的伪诗意空镜句。

快速用法
--------
    python check_tone.py -p wechat -f 推文.md
    python check_tone.py -p xhs -f 笔记.md
    python check_tone.py -p xhs --dir ./小红书图文-文案
    python check_tone.py -p wechat -f 推文.md --json
    python check_tone.py -p wechat -f 推文.md --strict
    python check_tone.py --list-rules
    python check_tone.py --explain T-003
    python check_tone.py --selftest

JSON schema
-----------
  { tool, version, platform, source,
    stats:{cjk,paragraphs,sentences,avg_sentence,anchors,first_person,
           dash,questions,emoji,exclamations,human_score,ai_density},
    summary:{error,warn,info,verdict,strict,exit_code},
    issues:[{code,level,message,fix,evidence,section}] }
  --dir 模式另加 mode:"dir"、files:[…单篇对象…]。

作者：SciPop 社媒工具（社团内部文件，禁止外传）
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, List, Optional

VERSION = "1.4"
TOOL = "scipop-check-tone"

PLATFORMS = ("wechat", "xiaohongshu", "video", "bilibili")

PLATFORM_ALIASES = {
    "wechat": "wechat", "wx": "wechat", "gzh": "wechat", "mp": "wechat",
    "公众号": "wechat", "微信公众号": "wechat",
    "xiaohongshu": "xiaohongshu", "xhs": "xiaohongshu", "red": "xiaohongshu",
    "小红书": "xiaohongshu", "note": "xiaohongshu",
    "video": "video", "视频号": "video", "douyin": "video", "抖音": "video",
    "bilibili": "bilibili", "b站": "bilibili", "bili": "bilibili",
}

# 事实锚点阈值：每 100 个汉字至少几个具体事实（数字+单位/年份/拉丁专名）
ANCHOR_MIN = {"wechat": 0.9, "xiaohongshu": 0.4, "video": 0.3, "bilibili": 0.6}

# 抽象大词：学生写实验记录不该出现的商业/社论词
ABSTRACT_WORDS = [
    "赋能", "助力", "闭环", "抓手", "生态位", "生态闭环", "范式", "护城河",
    "底层逻辑", "顶层设计", "价值链", "结构性变革", "结构性变化", "时代命题",
    "生存共同体", "情感共同体", "自我意识的觉醒", "迭代升级", "多维度",
    "全方位", "深层次", "系统性变革", "认知升级", "降维打击", "颗粒度",
]

# 中英混排的书面套话
OPENERS = [
    r"随着[^。]{0,18}(发展|进步|普及|兴起)",
    r"在(这个|当今|如今|当下)[^。]{0,12}(时代|社会|大环境)",
    r"众所周知",
    r"不可否认的是",
    r"在信息爆炸",
    r"近年来，随着",
]

TRANSITIONS = [
    "值得注意的是", "不难发现", "不难看出", "综上所述", "总而言之",
    "归根结底", "由此可见", "与此同时", "此外，", "首先，", "其次，", "最后，",
]

FAKE_DEPTH = [
    r"从本质上(说|讲|看)",
    r"这背后(反映|折射|其实)",
    r"不仅是[^。]{0,24}更是",
    r"不是[^。]{0,18}而是",
    r"这或许正是[^。]{0,20}意义(所在)?",
    r"核心就一句话",
    r"说人话就是",
    r"某种意义上",
    r"某种程度上",
]

BALANCE = [
    r"既要[^。]{0,24}也要",
    r"一方面[^。]{0,40}另一方面",
    r"不能盲目[^。]{0,12}也不必",
    r"理性(看待|对待|认识)",
    r"辩证(地|的)?(看|看待)",
    r"没有绝对的对错",
    r"各有利弊",
    r"见仁见智",
]

SUBLIME = [
    "未来可期", "无限可能", "意义非凡", "意义所在", "让我们", "愿我们",
    "走向更好", "更好的自己", "值得我们", "一起见证", "从这个意义上",
]

DECOR = [
    "宛如", "犹如", "仿佛一幅", "画卷", "交织", "勾勒", "绽放", "彰显",
    "赋予", "点亮了", "一扇窗", "播下", "火花", "注脚", "底色", "回响",
]

EMPTY_EVAL = [
    r"令人(惊叹|震撼|咋舌|深思|窒息)",
    "震撼人心", "发人深省", "意味深长", "不得不说", "堪称", "别有一番",
]

INTENSIFIER = [
    "深刻地", "极大地", "充分地", "有效地", "显著地", "全面地", "深入地",
    "高度地", "进一步提升",
]

SERVICE = [
    "希望对你有帮助", "感谢阅读", "如有疑问", "如需了解更多", "特此通知",
    "烦请知悉", "烦请", "特此说明",
]

FORMULAIC = [
    r"接下来，?(我们|让)",
    r"下面(让我们|我们|来看)",
    r"首先(来看|我们看)",
    r"让我们(一起)?(走进|看看|回顾)",
    r"话不多说",
]

EMPTY_JUDGMENT = [
    "这件事告诉我们", "这说明了一个道理", "给我们上了一课",
    "不禁让人思考", "引发我们思考",
]

# 伪诗意空镜句：看着文艺，其实没信息，是「人机感」最重的一类
# 最常见的两种： 「直接放在这里」「一节课…」
POETIC_EMPTY = [
    r"直接(放|摆|写|贴)在(这|那)里",
    r"把[^。，！？]{0,14}直接(放|摆|端|交)在",
    r"这一?节课[，,、]?\s*(就)?(告诉|带|教|讲给)你",
    r"一节课[，,、]?\s*(讲清|说清|讲透|看懂|带你)",
    r"把[^。，！？]{0,12}(交给|留给)(屏幕|你)",
    r"故事(就)?从(这|那)里(开始|讲起)",
    r"答案(就)?藏在[^。，！？]{0,10}(里|中)[。，,]?$",
]

# T-023 指令腔：指挥读者、复述步骤、替读者做决定的说法
IMPERATIVE_TONE = [
    r"一条(条|条地)(过|看|讲|说|捋|走)",
    r"逐条(过|看|讲|说|捋)",
    r"给(你|你们|大家|各位)(看|讲|说|过)一?[下遍]?",
    r"别自己(加|猜|改|编|脑补|乱)",
    r"不要自己(加|猜|改|编|脑补)",
    r"手把手(教|带)你",
    r"跟我(一起)?(过|做|走)一遍",
    r"下面(我|我们)?(一条条|逐条|挨个)",
]

# T-024 硬否定：直接命令读者；安全句豁免
NEG_HARD = re.compile(r"(千万别|千万不要|别|不要|不能|禁止|切勿)")
SAFETY_OK = re.compile(
    r"(温度|℃|度|超过|低于|高于|安全|烫|火|明火|加热|酒精|吸入|入口|口服|眼|皮肤|"
    r"刀|电|通风|手套|护目镜|蜡液|精油|剂量|浓度|稀释|易燃)"
)

# 受保护、不参与扫描的行（事实与格式不能当 AI 味改）
PROTECTED_LINE = re.compile(
    r"^(：{0,2})?(作者[:：]|原创声明|声明|（图片|（视频|图片位|标签[:：]|"
    r"图\s*\d+|参考文献|参考资料|来源[:：]|（此处留空)"
)

CJK = r"\u4e00-\u9fff"

# 成组提问的教学写法（「举证四问：…？」「三个问题：…」），不按 AI 设问算
ASK_LIST = re.compile(r"(一|二|三|四|五|六|七|八|九|十|几|\d)\s*问|提\s*问|设\s*问|问题[:：]|四问|三问")

# --dir 模式跳过的非正文文件（排期表、选题表、说明文档没有语感判断价值）
DIR_EXCLUDE = ("排期", "选题", "清单", "README", "说明", "模板")


# ---------------------------------------------------------------------------
# 规则注册
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    code: str
    level: str
    title: str
    detail: str
    fix: str


RULES: Dict[str, Rule] = {}


def _r(code: str, level: str, title: str, detail: str, fix: str) -> None:
    RULES[code] = Rule(code, level, title, detail, fix)


_r("T-001", "error", "时代背景套话开场",
   "以「随着…的发展」「在这个…的时代」「众所周知」起头，是最典型的模型开场",
   "换成具体的一节课、一次现象或一个问题开头")
_r("T-002", "warn", "三段式连接词成组",
   "首先/其次/最后 或 一方面/另一方面 成组出现，结构靠连接词推进",
   "删连接词，用实验步骤或事实顺序推进")
_r("T-003", "warn", "抽象大词堆叠",
   "赋能/闭环/抓手/维度/底层逻辑 这类词出现在学生实验记录里",
   "把大词换成动作、对象、结果，如「把 5 mL 药液沿壁倒入」")
_r("T-004", "warn", "假高层概括",
   "「从本质上说」「不仅是…更是」「不是…而是」把普通事实包装成洞察",
   "先写事实和机制，再决定要不要概括；一篇最多保留 1 处")
_r("T-005", "warn", "无效辩证",
   "「既要…也要」「理性看待」「没有绝对的对错」两边都不得罪，没有判断",
   "给出有边界的判断：什么情况下成立、什么情况下不成立")
_r("T-006", "warn", "强行升华收尾",
   "未来可期/无限可能/让我们… 把实验记录抬到人生感悟",
   "收在具体动作、未解决的问题或下次课要做什么")
_r("T-007", "warn", "装饰性比喻",
   "宛如/画卷/交织/勾勒/绽放 这类文学装饰，与实验记录无关",
   "改成看得见的现象：颜色、时间、位置、亮度")
_r("T-008", "warn", "空洞评价",
   "令人惊叹/震撼人心/不得不说 只有评价、没有信息",
   "删掉评价，写清哪儿让人意外（几秒、什么颜色、谁看错）")
_r("T-009", "info", "程度副词堆砌",
   "深刻地/极大地/有效地/显著地 反复修饰，稀释信息",
   "删副词，直接给幅度：「从 0 到 12 秒」")
_r("T-010", "info", "破折号过密",
   "每千字超过 3 个「——」，像在不断做名词解释",
   "只保留真正需要插入解释的一两处")
_r("T-011", "info", "概念引号过多",
   "普通词被“”包成术语，读起来像讲义",
   "普通词不加引号；概念只在首次出现时加")
_r("T-012", "info", "段落长度过匀",
   "段落长度标准差过小，每段像一个模子",
   "重要处展开、次要处一句带过，允许长短不齐")
_r("T-013", "warn", "AI 式设问连发",
   "300 字内连抛 3 个以上问号，自问自答代替论证",
   "删掉答案马上给出的设问，改成直接判断")
_r("T-014", "warn", "事实锚点不足",
   "数字、单位、年份、专名密度过低，读起来像泛泛而谈",
   "补具体量：浓度、体积、时间、点位、页码")
_r("T-015", "info", "全篇无第一人称",
   "没有「我/我们/咱」，看不到谁在场",
   "至少一处写出自己做了什么、看到什么")
_r("T-016", "warn", "客服/公文腔",
   "希望对你有帮助/感谢阅读/烦请知悉 属于客服与公文语体",
   "删掉客套，直接说事")
_r("T-017", "warn", "三连排比",
   "「更…更…更」「是…是…是」同构排比，像在做 slogan",
   "留一处最强的，其余改写成具体差别")
_r("T-018", "info", "过渡句公式化",
   "接下来，我们将/下面让我们 属于讲稿过渡，公众号里显得端着",
   "直接进入下一段内容")
_r("T-019", "warn", "空转判断",
   "这件事告诉我们/这说明了一个道理，把具体经验抽象成道理",
   "把「道理」换成这次到底改了什么操作")
_r("T-020", "info", "符号堆砌",
   "emoji 每 200 字超过 3 个，或出现「！！」「！？」这种连串。单个感叹号、波浪线、"
   "颜文字都算正常写法——这条只抓堆，不抓用",
   "删掉连串和每段都有的，单处的一个留着")
_r("T-021", "warn", "伪诗意空镜句",
   "「就直接放在这里」「一节课告诉你」这类句子看着文艺，实际没给任何信息，"
   "是最重的「人机感」来源",
   "换成具体的对象与动作：谁做了什么、看到什么、数字是多少")
_r("T-022", "info", "小红书通篇无 emoji",
   "小红书正文 100 字以上却一个 emoji 都没有，读起来偏硬、像通稿。"
   "这条只提示，不要求硬加",
   "在标题尾、分点开头或互动句补 1–3 个与语义相关的 emoji（别过量）")
_r("T-024", "info", "硬否定扎堆",
   "每 300 字超过 3 处「别 / 不要 / 不能 / 禁止」直接下命令，读起来像在训人。"
   "安全操作句不算（烫、火、加热、剂量这类要写硬）",
   "改成留余地的说法：先…会更稳、最好别…、我那次…就翻车了")
_r("T-023", "warn", "指令腔",
   "「一条条过」「给你们看」「别自己乱加」这类句子在指挥读者、复述任务步骤，"
   "像教程脚本不像人在讲自己做过的事",
   "改成第一人称叙述：我按顺序试了一遍 / 这张是当时的成品 / 我一开始想自己调")


# ---------------------------------------------------------------------------
# 数据结构
# ---------------------------------------------------------------------------


@dataclass
class Issue:
    code: str
    level: str
    message: str
    fix: str
    evidence: str = ""
    section: str = ""

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class Stats:
    cjk: int = 0
    paragraphs: int = 0
    sentences: int = 0
    avg_sentence: float = 0.0
    anchors: int = 0
    first_person: int = 0
    dash: int = 0
    questions: int = 0
    emoji: int = 0
    exclamations: int = 0
    human_score: int = 100
    ai_density: float = 0.0


@dataclass
class Report:
    platform: str
    source: str
    stats: Stats = field(default_factory=Stats)
    issues: List[Issue] = field(default_factory=list)

    def count(self, level: str) -> int:
        return sum(1 for i in self.issues if i.level == level)

    @property
    def verdict(self) -> str:
        if self.count("error"):
            return "FAIL"
        if self.count("warn"):
            return "WARN"
        return "PASS"

    def exit_code(self, strict: bool = False) -> int:
        if self.count("error"):
            return 1
        if strict and self.count("warn"):
            return 1
        return 0

    def to_dict(self, strict: bool = False) -> dict:
        return {
            "tool": TOOL,
            "version": VERSION,
            "platform": self.platform,
            "source": self.source,
            "stats": asdict(self.stats),
            "summary": {
                "error": self.count("error"),
                "warn": self.count("warn"),
                "info": self.count("info"),
                "verdict": self.verdict,
                "strict": strict,
                "exit_code": self.exit_code(strict),
            },
            "issues": [i.to_dict() for i in self.issues],
        }


# ---------------------------------------------------------------------------
# 文本准备
# ---------------------------------------------------------------------------


def read_text(path: str) -> str:
    if path == "-":
        return sys.stdin.read()
    with open(path, "r", encoding="utf-8", errors="replace") as f:
        return f.read()


def split_front_matter(text: str) -> str:
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            return text[end + 4:]
    return text


def clean_for_scan(text: str) -> str:
    """去掉代码块、引用块、受保护行，避免把事实与格式当 AI 味。"""
    text = split_front_matter(text)
    lines: List[str] = []
    in_code = False
    for line in text.splitlines():
        s = line.strip()
        if s.startswith("```") or s.startswith("~~~"):
            in_code = not in_code
            continue
        if in_code:
            continue
        if s.startswith(">") or s.startswith("|"):
            continue
        if PROTECTED_LINE.match(s):
            continue
        lines.append(line)
    out = "\n".join(lines)
    # 图片/视频位里的图注是拍摄说明，不参与语感判断
    out = re.sub(r"（(?:图片|视频)[^）]*）", "", out)
    out = re.sub(r"\[[^\]]*\]\([^)]*\)", "", out)
    out = re.sub(r"https?://\S+", "", out)
    return out


def cjk_len(text: str) -> int:
    return len(re.findall(f"[{CJK}]", text))


def paragraphs_of(text: str) -> List[str]:
    parts = [p.strip() for p in re.split(r"\n\s*\n|\n", text)]
    return [p for p in parts if cjk_len(p) >= 4]


def split_sentences(text: str) -> List[str]:
    chunks = re.split(r"[。！？!?；;\n]+", text)
    return [c.strip() for c in chunks if cjk_len(c) >= 2]


def sections_of(text: str) -> List[tuple]:
    """返回 [(heading, 起始偏移)]，用于定位问题所在章节。"""
    marks = []
    for m in re.finditer(r"^(#{1,6})\s*(.+)$", text, re.M):
        marks.append((m.start(), m.group(2).strip()))
    return marks


def locate_section(marks: List[tuple], pos: int) -> str:
    name = ""
    for start, title in marks:
        if start <= pos:
            name = title
        else:
            break
    return name


def snippet(text: str, start: int, end: int, pad: int = 12) -> str:
    a = max(0, start - pad)
    b = min(len(text), end + pad)
    return re.sub(r"\s+", " ", text[a:b]).strip()


# --------------------------------------------------------------------------
# 各项检查
# --------------------------------------------------------------------------


def _collect(pattern: str, text: str) -> List[re.Match]:
    return list(re.finditer(pattern, text))


def check(text: str, platform: str) -> Report:
    scan = clean_for_scan(text)
    rep = Report(platform=platform, source="")
    marks = sections_of(scan)
    cjk = cjk_len(scan) or 1
    paras = paragraphs_of(scan)
    sents = split_sentences(scan)

    def add(code: str, evidence: str = "", pos: int = 0, message: Optional[str] = None):
        rule = RULES[code]
        rep.issues.append(
            Issue(
                code=code,
                level=rule.level,
                message=message or rule.title,
                fix=rule.fix,
                evidence=evidence,
                section=locate_section(marks, pos),
            )
        )

    # ---- T-001 套话开场：只看开头 200 字
    head = scan[:220]
    for pat in OPENERS:
        m = re.search(pat, head)
        if m:
            add("T-001", snippet(head, m.start(), m.end()), m.start())
            break

    # ---- T-002 三段式连接词成组
    trio = [w for w in ("首先", "其次", "最后") if re.search(w, scan)]
    pair = bool(re.search(r"一方面[^。]{0,40}另一方面", scan))
    if len(trio) >= 2 or pair:
        pos = min((scan.find(w) for w in trio if w in scan), default=0)
        add("T-002", " / ".join(trio) if trio else "一方面…另一方面", max(pos, 0))

    # ---- T-003 抽象大词
    hits = [(w, scan.find(w)) for w in ABSTRACT_WORDS if w in scan]
    if len(hits) >= 3:
        add("T-003", "、".join(h[0] for h in hits[:6]), hits[0][1],
            f"出现 {len(hits)} 个抽象大词：" + "、".join(h[0] for h in hits[:6]))

    # ---- T-004 假高层概括
    fd = []
    for pat in FAKE_DEPTH:
        fd += _collect(pat, scan)
    if len(fd) >= 2:
        add("T-004", snippet(scan, fd[0].start(), fd[0].end()), fd[0].start(),
            f"「假深刻」结构出现 {len(fd)} 次")

    # ---- T-005 无效辩证
    bal = []
    for pat in BALANCE:
        bal += _collect(pat, scan)
    if len(bal) >= 2:
        add("T-005", snippet(scan, bal[0].start(), bal[0].end()), bal[0].start(),
            f"「两边都说」句式出现 {len(bal)} 次")

    # ---- T-006 升华收尾
    sub = [w for w in SUBLIME if w in scan]
    if sub:
        add("T-006", "、".join(sub[:4]), scan.find(sub[0]))

    # ---- T-007 装饰比喻
    dec = [(w, scan.find(w)) for w in DECOR if w in scan]
    if len(dec) >= 3:
        add("T-007", "、".join(d[0] for d in dec[:5]), dec[0][1],
            f"装饰性词 {len(dec)} 个：" + "、".join(d[0] for d in dec[:5]))

    # ---- T-008 空洞评价
    ev = []
    for pat in EMPTY_EVAL:
        ev += _collect(pat, scan)
    if len(ev) >= 2:
        add("T-008", snippet(scan, ev[0].start(), ev[0].end()), ev[0].start(),
            f"空评价出现 {len(ev)} 次")

    # ---- T-009 程度副词
    inten = [(w, scan.find(w)) for w in INTENSIFIER if w in scan]
    if len(inten) >= 3:
        add("T-009", "、".join(i[0] for i in inten[:5]), inten[0][1])

    # ---- T-010 破折号密度
    dash = len(re.findall("——|—", scan))
    if dash and dash / (cjk / 1000.0) > 3:
        add("T-010", f"{dash} 个破折号 / {cjk} 字", 0)

    # ---- T-011 概念引号
    quotes = len(re.findall("“[^”]{1,12}”", scan))
    if cjk >= 600 and quotes >= 8:
        add("T-011", f"{quotes} 处“…”", 0)

    # ---- T-012 段落过匀
    lens = [cjk_len(p) for p in paras if cjk_len(p) >= 30]
    if len(lens) >= 5:
        mean = sum(lens) / len(lens)
        var = sum((x - mean) ** 2 for x in lens) / len(lens)
        if mean > 0 and (var ** 0.5) / mean < 0.18:
            add("T-012", f"{len(lens)} 段，均值 {mean:.0f} 字，波动 {var ** 0.5:.0f}", 0,
                f"段落长度太齐（{len(lens)} 段均值 {mean:.0f} 字）")

    # ---- T-013 设问连发（互动帖允许少量提问，阈值放到 4 个/300 字）
    # 「举证四问：…？」这类成组提问是教学内容，不是 AI 腔，见 ASK_LIST
    qpos = [m.start() for m in re.finditer("？", scan)]
    if len(qpos) >= 4:
        for i in range(len(qpos) - 3):
            if qpos[i + 3] - qpos[i] <= 300:
                head = scan[max(0, qpos[i] - 40):qpos[i] + 1]
                if ASK_LIST.search(head):
                    continue
                add("T-013", f"300 字内 {4} 个问号", qpos[i])
                break

    # ---- T-014 事实锚点
    anchors = len(re.findall(
        r"\d+(?:\.\d+)?\s*(?:mL|ml|L|g|mg|μg|℃|°C|min|s|秒|分钟|小时|nm|%|mol|"
        r"年|月|日|次|倍|处|张|个|步|轮|层|页)", scan))
    anchors += len(re.findall(r"(?:19|20)\d{2}\s*年", scan))
    anchors += len(re.findall(r"[A-Z][a-z]{2,}", scan))  # 拉丁学名/试剂名/人名
    density = anchors / (cjk / 100.0)
    if cjk >= 250 and density < ANCHOR_MIN.get(platform, 0.6):
        add("T-014", f"{anchors} 个具体锚点 / {cjk} 字（{density:.2f}/100 字）", 0,
            f"具体事实偏少：{anchors} 个锚点 / {cjk} 字")

    # ---- T-015 第一人称
    first = len(re.findall(r"我|我们|咱", scan))
    if cjk >= 300 and first == 0:
        add("T-015", "全篇无「我/我们/咱」", 0)

    # ---- T-016 客服/公文腔
    svc = [w for w in SERVICE if w in scan]
    if svc:
        add("T-016", "、".join(svc[:3]), scan.find(svc[0]))

    # ---- T-017 三连排比（排除「是不是/是否」这类正常判断句）
    m3 = re.search(r"(更[^。，！？]{1,8}更[^。，！？]{1,8}更)|"
                   r"((?<!不)是[^。，！？]{1,8}(?<!不)是[^。，！？]{1,8}(?<!不)是)|"
                   r"(让[^。，！？]{1,8}让[^。，！？]{1,8}让)", scan)
    if m3:
        add("T-017", snippet(scan, m3.start(), m3.end()), m3.start())

    # ---- T-018 公式化过渡
    for pat in FORMULAIC:
        m = re.search(pat, scan)
        if m:
            add("T-018", snippet(scan, m.start(), m.end()), m.start())
            break

    # ---- T-019 空转判断
    ej = [w for w in EMPTY_JUDGMENT if w in scan]
    if ej:
        add("T-019", "、".join(ej[:2]), scan.find(ej[0]))

    # ---- T-020 符号堆砌：只算 emoji 密度与连串感叹号
    emoji = len(re.findall(
        "[\U0001F300-\U0001FAFF\u2600-\u27BF]", scan))
    exclam = scan.count("！") + scan.count("!")
    if cjk >= 200 and emoji / (cjk / 200.0) > 3:
        add("T-020", f"emoji {emoji} / {cjk} 字", 0,
            f"emoji 密度偏高：{emoji} 个 / {cjk} 字")
    else:
        m_ex = re.search(r"[！!]{2,}|！\?|！？", scan)
        if m_ex:
            add("T-020", snippet(scan, m_ex.start(), m_ex.end()), m_ex.start(),
                "连串感叹号：留一个就够")

    # ---- T-021 伪诗意空镜句
    for pat in POETIC_EMPTY:
        m = re.search(pat, scan, re.M)
        if m:
            add("T-021", snippet(scan, m.start(), m.end()), m.start())
            break

    # ---- T-024 硬否定扎堆（安全句不算）
    sents = [x for x in re.split(r"[。！？!?\n]", scan) if x.strip()]
    hard = [x for x in sents if NEG_HARD.search(x) and not SAFETY_OK.search(x)]
    if cjk >= 120 and len(hard) / (cjk / 300.0) > 3:
        add("T-024", f"{len(hard)} 处硬否定 / {cjk} 字", 0,
            "否定句偏硬：优先写成「先…会更稳」「我那次就翻车了」，安全操作照旧写硬")

    # ---- T-023 指令腔
    for pat in IMPERATIVE_TONE:
        m = re.search(pat, scan)
        if m:
            add("T-023", snippet(scan, m.start(), m.end()), m.start())
            break

    # ---- T-022 小红书通篇无 emoji（反向提示：不是禁用，是别一个都不放）
    if normalize_platform(platform) == "xiaohongshu" and cjk >= 100 and emoji == 0:
        add("T-022", f"{cjk} 字、emoji 0 个", 0,
            "读感偏硬：可在标题尾、分点开头或互动句补 1–3 个语义相关的 emoji")

    # ---- 统计与打分
    rep.stats = Stats(
        cjk=cjk,
        paragraphs=len(paras),
        sentences=len(sents),
        avg_sentence=round(cjk / len(sents), 1) if sents else 0.0,
        anchors=anchors,
        first_person=first,
        dash=dash,
        questions=len(qpos),
        emoji=emoji,
        exclamations=exclam,
    )
    score = 100 - 20 * rep.count("error") - 6 * rep.count("warn") - 2 * rep.count("info")
    rep.stats.human_score = max(0, min(100, score))
    rep.stats.ai_density = round(
        (rep.count("error") + rep.count("warn")) / (cjk / 100.0), 2)
    return rep


# --------------------------------------------------------------------------
# 输出
# --------------------------------------------------------------------------


def human_report(rep: Report, strict: bool = False) -> str:
    s = rep.stats
    lines = [
        f"去 AI 味自检 · {rep.platform} · {rep.source}",
        f"{s.cjk} 字 / {s.paragraphs} 段 / 平均句长 {s.avg_sentence} 字 · "
        f"事实锚点 {s.anchors} · 人称 {s.first_person} · 破折号 {s.dash} · "
        f"问号 {s.questions} · emoji+！ {s.emoji + s.exclamations}",
        f"人感分 {s.human_score}/100 · 模板句密度 {s.ai_density}/100 字",
        "",
        f"结论：{rep.verdict}（error {rep.count('error')} / warn {rep.count('warn')} / "
        f"info {rep.count('info')}）",
    ]
    if rep.issues:
        lines.append("")
        for i in rep.issues:
            head = f"[{i.level.upper():5}] {i.code} {i.message}"
            if i.section:
                head += f"（{i.section}）"
            lines.append(head)
            if i.evidence:
                lines.append(f"        证据：{i.evidence}")
            lines.append(f"        改法：{i.fix}")
    else:
        lines.append("")
        lines.append("没有命中任何模板句规则。")
    if rep.count("error") == 0 and rep.count("warn"):
        lines.append("")
        lines.append("warn 不拦发布，但要逐条判断：命中的是真模板句就改，是引用或必要表达就保留。")
    if strict and rep.count("warn"):
        lines.append("--strict：warn 也计为不通过。")
    return "\n".join(lines)


def list_rules() -> str:
    out = [f"SciPop 去 AI 味规则（{len(RULES)} 条）", ""]
    for code in sorted(RULES):
        r = RULES[code]
        out.append(f"{code}  [{r.level:5}] {r.title} —— {r.detail}")
    return "\n".join(out)


# --------------------------------------------------------------------------
# 自测
# --------------------------------------------------------------------------

AI_SAMPLE = """
# 在这个信息爆炸的时代，我们如何理解鲁米诺

随着科学技术的不断发展，鲁米诺反应逐渐走进了我们的视野。众所周知，鲁米诺是一种能够发出蓝光的试剂。

从本质上说，这不仅是一次实验，更是一次对科学精神的探索。首先，我们了解了原理；其次，我们完成了操作；最后，我们收获了成长。

值得注意的是，实验过程中存在一定的风险。我们既要看到实验的趣味性，也要理性看待其中的安全问题。

那一刻，蓝光宛如一幅画卷在烧杯里绽放，勾勒出化学之美，彰显了科学的力量，赋予我们无限可能。

让我们共同努力，走向更好的自己。未来可期。
"""

CLEAN_SAMPLE = """
# 鲁米诺：关灯之后，血迹为什么会自己亮起来

哈喽大家好，欢迎来到 本课程的最新一期。

上课第一分钟，教室的灯灭了。滤纸上提前用溶液写好了字，喷上氧化液之后，几秒钟，一行蓝光慢慢浮出来。全班安静了大概三秒。

鲁米诺在碱性条件下被氧化，生成激发态的 3-氨基邻苯二甲酸，回到基态时放出 425 nm 的光。量子产率大约 1%，所以房间越暗，越看得清。

我们组配的是 0.1 g 鲁米诺 + 10 mL 氢氧化钠溶液。第一次喷完只亮了 4 秒，第二次把过氧化氢浓度加到 3%，亮了 12 秒。
"""


def selftest() -> int:
    fails = 0

    def expect(name: str, cond: bool, detail: str = ""):
        nonlocal fails
        if cond:
            print(f"  ok   {name}")
        else:
            fails += 1
            print(f"  FAIL {name} {detail}")

    print("check_tone.py selftest")
    rep = check(AI_SAMPLE, "wechat")
    codes = {i.code for i in rep.issues}
    expect("AI 样稿判 FAIL", rep.verdict == "FAIL", rep.verdict)
    expect("命中套话开场 T-001", "T-001" in codes, str(sorted(codes)))
    expect("命中三段式 T-002", "T-002" in codes)
    expect("命中假深刻 T-004", "T-004" in codes)
    expect("命中升华 T-006", "T-006" in codes)
    expect("命中装饰比喻 T-007", "T-007" in codes)
    expect("人感分 <= 60", rep.stats.human_score <= 60, str(rep.stats.human_score))

    # 教学成组提问不应被当成 AI 设问
    ask = check("举证四问：发光处就是人血吗？属于谁？一张蓝光照片能定罪吗？下一步补哪三项？", "wechat")
    expect("成组提问不触发 T-013", "T-013" not in {i.code for i in ask.issues},
           str([i.code for i in ask.issues]))

    # 抽象大词成组应触发 T-003
    buzz = check("我们要形成闭环，找到抓手，从多个维度赋能团队生态。", "wechat")
    expect("抽象大词触发 T-003", "T-003" in {i.code for i in buzz.issues})

    # 伪诗意空镜句：要点名的那两类必须命中
    poetic = check("把结论直接放在这里。一节课告诉你怎么做香薰蜡烛。", "xhs")
    expect("伪诗意空镜触发 T-021", "T-021" in {i.code for i in poetic.issues},
           str([i.code for i in poetic.issues]))

    # 正常口语、正常课堂叙述不能被当成空镜句
    plain = check("这节课我们把大豆蜡和白蜂蜡按 8:2 称好，隔水加热到没有颗粒。", "xhs")
    expect("正常口语句不触发 T-021", "T-021" not in {i.code for i in plain.issues},
           str([i.code for i in plain.issues]))

    # 小红书一个 emoji 都没有：提示补，但不拦发布
    bare = check("这周社课做扩香石，大豆蜡和白蜂蜡按 8:2 称好，隔水加热到没有颗粒，"
                 "降温到六十度左右再滴精油，色素一滴就够，搅匀倒模，等十五分钟脱模。"
                 "脱模别硬抠，边缘没凝固就会缺角；倒模时手别贴模具边，蜡液温度不低。"
                 "成品摆出来颜色挺好看，湖蓝、薄荷绿、淡粉各做了一块。你们组用的什么模具？", "xhs")
    expect("无 emoji 触发 T-022", "T-022" in {i.code for i in bare.issues},
           str([i.code for i in bare.issues]))
    expect("T-022 是 info 不拦发布", bare.exit_code() == 0, bare.verdict)

    # 放了语义 emoji 不应再被提示
    with_emoji = check("这周社课做扩香石 🌿 大豆蜡和白蜂蜡按 8:2 称好，隔水加热到没有颗粒，"
                       "降温到六十度左右再滴精油，搅匀倒模，等十五分钟脱模。"
                       "脱模别硬抠，边缘没凝固就会缺角。你们组用的什么模具？", "xhs")
    expect("有 emoji 不触发 T-022", "T-022" not in {i.code for i in with_emoji.issues},
           str([i.code for i in with_emoji.issues]))

    # 指令腔：像教程脚本的句子要抓
    bossy = check("下面我把步骤一条条过一遍，给你们看成品，别自己乱加精油。", "wechat")
    expect("指令腔触发 T-023", "T-023" in {i.code for i in bossy.issues},
           str([i.code for i in bossy.issues]))
    normal = check("我按顺序试了一遍，先把蜡化开再滴精油，中间还洒了一点。", "wechat")
    expect("正常叙述不触发 T-023", "T-023" not in {i.code for i in normal.issues},
           str([i.code for i in normal.issues]))

    # 硬否定扎堆：非安全句连下命令要提示
    harsh = check("别急着倒蜡。不要一次加太多。别用金属勺。不能省这一步。别自己乱改配比。"
                  "色彩不要太杂。别把好看的图全堆上去。不要照抄别人的文案。"
                  "我上周第一次做扩香石，急着脱模，边缘缺了一块；后来多等了十分钟才完整。"
                  "模具里的气泡我拿牙签挑了两遍，还是有小的。这次做完颜色比上次均匀。"
                  "配文我想写自己踩过的坑，不想写成说明书。", "xhs")
    expect("硬否定扎堆触发 T-024", "T-024" in {i.code for i in harsh.issues},
           str([i.code for i in harsh.issues]))
    safety = check("蜡液温度不要超过八十度，明火不能直接加热，精油不要沾到眼睛。", "xhs")
    expect("安全句不触发 T-024", "T-024" not in {i.code for i in safety.issues},
           str([i.code for i in safety.issues]))
    gentle = check("我先把蜡化开再滴精油，慢慢来会更稳，这次总算没起泡～", "xhs")
    expect("柔和语气不触发 T-024", "T-024" not in {i.code for i in gentle.issues},
           str([i.code for i in gentle.issues]))

    # 语气：单个感叹号、波浪线、颜文字、语气词都该放行
    warm = check("这次脱模特别顺～边缘一点没缺，开心！你们做的什么颜色呀？", "xhs")
    expect("单个感叹号+波浪线不触发 T-020", "T-020" not in {i.code for i in warm.issues},
           str([i.code for i in warm.issues]))
    kaomoji = check("成品摆出来颜色好好看（｡•̀ᴗ-）✧ 下次想试试淡紫。", "xhs")
    expect("颜文字不触发 T-020", "T-020" not in {i.code for i in kaomoji.issues},
           str([i.code for i in kaomoji.issues]))

    # 连串感叹号要抓
    shout = check("太好看了吧！！！！我也想做！！！", "wechat")
    expect("连串感叹号触发 T-020", "T-020" in {i.code for i in shout.issues},
           str([i.code for i in shout.issues]))

    rep2 = check(CLEAN_SAMPLE, "wechat")
    expect("人写样稿无 error", rep2.count("error") == 0, rep2.verdict)
    expect("人写样稿 PASS/WARN", rep2.verdict in ("PASS", "WARN"), rep2.verdict)
    expect("第一人称有计数", rep2.stats.first_person > 0)

    empty = check("# 测试\n", "wechat")
    expect("空稿不崩", empty.stats.cjk >= 0)

    print(f"\n{'PASS' if not fails else 'FAIL'} · {fails} 处失败")
    return 0 if not fails else 1


# --------------------------------------------------------------------------
# CLI
# --------------------------------------------------------------------------


def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="check_tone.py",
        description="SciPop 去 AI 味自检：查模板句、假深刻、强行升华，不改写正文。",
    )
    p.add_argument("-p", "--platform", default="wechat",
                   help="wechat / xhs / video / bilibili，也接受中文别名；默认 wechat")
    p.add_argument("-f", "--file", help="待检查的 md/txt；用 - 从 stdin 读")
    p.add_argument("--dir", help="批量检查目录下的 .md/.txt")
    p.add_argument("--title", help="覆盖标题（默认取首行 # 标题）")
    p.add_argument("--json", action="store_true", help="输出 JSON（稳定 schema）")
    p.add_argument("--strict", action="store_true", help="warn 也视为不通过")
    p.add_argument("--quiet", action="store_true", help="只输出结论行")
    p.add_argument("--list-rules", action="store_true", help="列出全部规则")
    p.add_argument("--explain", metavar="CODE", help="解释某条规则")
    p.add_argument("--selftest", action="store_true", help="跑内置自测")
    return p


def normalize_platform(raw: str) -> str:
    key = (raw or "").strip().lower()
    if key in PLATFORM_ALIASES:
        return PLATFORM_ALIASES[key]
    if raw in PLATFORM_ALIASES:
        return PLATFORM_ALIASES[raw]
    return "wechat"


def main(argv: Optional[List[str]] = None) -> int:
    args = build_parser().parse_args(argv)

    if args.selftest:
        return selftest()
    if args.list_rules:
        print(list_rules())
        return 0
    if args.explain:
        code = args.explain.strip().upper()
        r = RULES.get(code)
        if not r:
            print(f"没有这条规则：{code}（用 --list-rules 查看全部）")
            return 2
        print(f"{r.code}  [{r.level}] {r.title}\n问题：{r.detail}\n改法：{r.fix}")
        return 0

    platform = normalize_platform(args.platform)

    if args.dir:
        if not os.path.isdir(args.dir):
            print(f"目录不存在：{args.dir}")
            return 2
        files = sorted(
            os.path.join(args.dir, f) for f in os.listdir(args.dir)
            if f.lower().endswith((".md", ".txt")) and not f.startswith("_")
            and not any(k in f for k in DIR_EXCLUDE)
        )
        if not files:
            print(f"目录里没有 .md/.txt：{args.dir}")
            return 2
        reports = []
        for path in files:
            rep = check(read_text(path), platform)
            rep.source = os.path.basename(path)
            reports.append(rep)
            if args.quiet:
                print(f"{rep.source}: {rep.verdict} · error {rep.count('error')} / "
                      f"warn {rep.count('warn')} / info {rep.count('info')} · "
                      f"人感分 {rep.stats.human_score}")
            elif not args.json:
                print(human_report(rep, args.strict))
                print("-" * 60)
        if args.json:
            payload = {
                "tool": TOOL, "version": VERSION, "platform": platform,
                "mode": "dir", "dir": os.path.abspath(args.dir),
                "files": [r.to_dict(args.strict) for r in reports],
            }
            print(json.dumps(payload, ensure_ascii=False, indent=2))
        bad = [r for r in reports if r.exit_code(args.strict) == 1]
        return 1 if bad else 0

    if not args.file:
        print("缺少输入：用 -f 指定文件，或 --dir 指定目录（--selftest 可跑自测）")
        return 2

    try:
        text = read_text(args.file)
    except OSError as e:
        print(f"读不到文件：{args.file}（{e}）")
        return 2

    rep = check(text, platform)
    rep.source = "stdin" if args.file == "-" else os.path.basename(args.file)

    if args.json:
        print(json.dumps(rep.to_dict(args.strict), ensure_ascii=False, indent=2))
    elif args.quiet:
        print(f"{rep.verdict} · error {rep.count('error')} / warn {rep.count('warn')} / "
              f"info {rep.count('info')} · 人感分 {rep.stats.human_score}")
    else:
        print(human_report(rep, args.strict))

    return rep.exit_code(args.strict)


if __name__ == "__main__":
    sys.exit(main())
