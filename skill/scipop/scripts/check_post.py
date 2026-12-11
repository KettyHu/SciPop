#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
SciPop 社媒发布前自检 / 本课程 social-media pre-publish linter  v2.3
================================================================

《{机构}社媒运营规范》（KettyHu，2026-11-05）的机器执行版。
纯标准库实现（无第三方依赖），可被任意 LLM / Agent / CI 直接调用。

设计原则
--------
1. 只查"能数出来的东西"：字数、结构、声明、配图位、标签、违禁词、单位与格式一致性。
2. 每条问题都有稳定 code（如 W-BODY-001），跨工具、跨轮次可引用、可回归。
3. 退出码固定：0=通过，1=有 error（--strict 时含 warn），2=参数/IO 错误。
4. 人类报告与 --json（稳定 schema）双输出，其他 AI 可直接解析 issues[].code。
5. --fix 只做机械替换（改错也一定是对的），不碰语义。

规则总览（79 条，五组）
-----------------------
  TXT-001…024  通用：空稿/长段/重复句/emoji/感叹号/图片括号/单位/学名/绝对化/
               煽情/医疗功效/商业诱导/外链/声明/强结论/不文明/化学式下标/
               数字单位空格/中英标点/日期格式/图片位过简/引号配对/数据口径
  W-*          公众号：标题长度与风格、正文区间、四段结构、实验章四要素、
               总结留空、结语、配图数、作者身份（不写姓名）、发布配套、
               转载来源、章节配图、标题关键词、章节编号与空行
  X-*          小红书：标题长度与钩子、正文区间、开头钩子、标签 3–6、
               配图 ≤15、互动引导、段落、外链、封面、配图素材、排期同日、
               发布时段、作者身份、标签重复
  V-*          视频号/抖音：标题、拍摄归属声明、标签数、封面处理
  COL-001…003  多篇合集：标题重复、首行雷同、篇数

平台硬指标（来自规范原文）
--------------------------
  公众号   标题 ≤64 字；正文 ≥2000（不含图注/声明/标签），最佳 2000–2500，上限 5000
  小红书   标题 ≤20 字；正文 200–800，硬顶 1000；配图不宜 15+；每天 1 条
  视频号   标题建议 ≤15 字；注明「本课程课上拍摄」

快速用法
--------
    python check_post.py --platform wechat --file article.md
    python check_post.py --platform xiaohongshu --file note.txt
    python check_post.py --platform xiaohongshu --file notes.md --collection
    cat note.txt | python check_post.py --platform xhs --file -
    python check_post.py --platform xiaohongshu --file note.txt --json
    python check_post.py --platform wechat --file article.md --strict
    python check_post.py --platform auto --dir ./drafts
    python check_post.py --platform wechat --file article.md --suggest-footer
    python check_post.py --platform wechat --file article.md --fix --out fixed.md
    python check_post.py --platform xhs --file notes.md --collection --report report.md
    python check_post.py --platform xhs --file note.md --ignore X-COVER-002
    python check_post.py --list-rules
    python check_post.py --explain X-TITLE-001
    python check_post.py --selftest

--fix 会改什么（其余一律不动）
------------------------------
  半角「(图片 / (视频」→ 全角「（图片 / （视频」；图片位末尾半角右括号 → 全角
  ml/ML → mL，°C → ℃
  H2O2 → H₂O₂、CO2 → CO₂、Fe3+ → Fe³⁺、OH- → OH⁻ 等（22 组）
  数字与单位之间补半角空格：5mL → 5 mL
  中文句里的 , ; : . → ，；：。
  中文冒号后多余空格、连续 3 个以上换行 → 收掉

文本格式
--------
标题优先级：--title > 首行「# 标题」> 首行「标题：xxx」> 首行短文本；其余为正文。
--collection 模式按「## 」二级标题切分，每篇用「**标题**：xxx」取标题，
自动跳过「发布排期建议 / 封面方案 / 说明」这类非笔记章节。

JSON schema（v2.3，给其他 AI / CI 的调用契约）
--------------------------------------------
单篇：
  { tool, version, platform, source,
    stats:{title,title_len,body_len,cjk,latin_words,paragraphs,sections,
           image_slots,video_slots,emoji,exclamations,tags,links},
    summary:{error,warn,info,verdict,strict,exit_code},
    issues:[{code,level,message,fix,evidence,section}] }
合集另加 mode:"collection"、notes:[…单篇对象…]、collection_issues:[…issue…]。

退出码
------
    0  无 error（--strict 时也无 warning）
    1  存在 error（--strict 时存在 warning 同样返回 1）
    2  参数错误、文件不存在、无法解码

作者：SciPop 社媒工具（团队内部文件，禁止外传）
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
from dataclasses import dataclass, field, asdict
from typing import Dict, Iterable, List, Optional, Tuple

VERSION = "2.3"
TOOL = "scipop-check-post"

# ---------------------------------------------------------------------------
# 平台常量
# ---------------------------------------------------------------------------

PLATFORMS = ("wechat", "xiaohongshu", "video", "bilibili")

PLATFORM_ALIASES = {
    "wechat": "wechat", "wx": "wechat", "gzh": "wechat", "mp": "wechat",
    "公众号": "wechat", "微信公众号": "wechat",
    "xiaohongshu": "xiaohongshu", "xhs": "xiaohongshu", "red": "xiaohongshu",
    "小红书": "xiaohongshu", "note": "xiaohongshu",
    "video": "video", "shipinhao": "video", "视频号": "video",
    "douyin": "video", "dy": "video", "抖音": "video",
    "bilibili": "bilibili", "b站": "bilibili", "bili": "bilibili",
}

LIMITS = {
    "wechat": {
        "title_max": 64, "title_min": 6,
        "body_min": 2000, "body_best_max": 2500, "body_hard_max": 5000,
        "img_soft_max": 20, "emoji_max": 10,
    },
    "xiaohongshu": {
        "title_max": 20, "title_min": 4,
        "body_min": 200, "body_best_max": 800, "body_hard_max": 1000,
        "img_soft_max": 15, "emoji_max": 12,
    },
    "video": {
        "title_max": 15, "title_min": 3,
        "body_min": 20, "body_best_max": 300, "body_hard_max": 500,
        "img_soft_max": 1, "emoji_max": 8,
    },
    "bilibili": {
        "title_max": 80, "title_min": 6,
        "body_min": 50, "body_best_max": 2000, "body_hard_max": 5000,
        "img_soft_max": 1, "emoji_max": 10,
    },
}

# ---------------------------------------------------------------------------
# 规则注册表
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Rule:
    code: str
    scope: str
    level: str
    title: str
    detail: str
    fix: str


RULES: Dict[str, Rule] = {}


def _r(code: str, scope: str, level: str, title: str, detail: str, fix: str) -> None:
    RULES[code] = Rule(code, scope, level, title, detail, fix)


# --- 通用 -------------------------------------------------------------------

_r("TXT-001", "common", "error", "标题为空", "无法定位标题（首行需为 # 标题，或用 --title）", "首行写 # 标题，或用 --title 传入")
_r("TXT-002", "common", "error", "正文为空", "除标题外没有正文", "补正文，或用 --body 传入")
_r("TXT-003", "common", "warn", "段落过长", "单段超过 350 字，手机端阅读吃力", "按语义拆成 2–4 段，一段一个意思")
_r("TXT-004", "common", "warn", "重复句", "同一句（≥12 字）出现两次以上", "删重复句，或改成递进表达")
_r("TXT-005", "common", "warn", "emoji 过量", "emoji 数量超过平台建议上限", "保留与语义相关的 3–8 个")
_r("TXT-006", "common", "warn", "感叹号过量", "感叹号超过 10 个，读起来像喊话", "删掉大部分，用陈述句")
_r("TXT-007", "common", "warn", "图片标记用半角括号", "出现「(图片」，与规范的「（图片：xxx）」不一致", "统一改为全角「（图片：xxx）」")
_r("TXT-008", "common", "warn", "单位写法不一致", "同一单位混用（ml/mL、℃/°C、l/L）", "全篇统一为 mL、℃、L")
_r("TXT-009", "common", "info", "拉丁学名未斜体", "检测到常见属名+种名但未斜体", "属名种名整体斜体，subsp./var. 用正体")
_r("TXT-010", "common", "error", "绝对化用语", "出现「最强/第一/唯一/100%/绝对/顶级/史上最」等广告法风险词", "改成可核验表述，如「本次测得」「我们组」")
_r("TXT-011", "common", "warn", "煽情表达", "出现「泪目/破防/震撼/惊呆」等，违反规范「不需要煽情的句子」", "换成具体动作或结果")
_r("TXT-012", "common", "error", "医疗功效承诺", "出现「治愈/根治/包治/抗癌」等功效承诺", "改为「在体外条件下观察到」这类限定表述")
_r("TXT-013", "common", "warn", "商业诱导用语", "出现「加微信/免费领取/私信我/扫码进群」，与「不做广告」冲突", "删除；报名只写已确认的校内渠道")
_r("TXT-014", "common", "info", "含外部链接", "正文出现 http(s) 链接", "小红书尽量不放外链；公众号需确认合规")
_r("TXT-015", "common", "warn", "声明缺失", "缺原创/素材/非商业声明中的一项或多项", "用 --suggest-footer 输出声明块直接粘贴")
_r("TXT-016", "common", "info", "强结论缺出处", "出现「研究表明/实验证明」但未标出处", "补引用或改成「本次实验观察到」")

# --- 公众号 -----------------------------------------------------------------

_r("W-TITLE-001", "wechat", "error", "公众号标题超长", "规范上限 64 字", "压到 64 字内，核心名词前置")
_r("W-TITLE-002", "wechat", "warn", "公众号标题过短", "少于 6 字，信息量不足、不利搜索", "补主体与主题词")
_r("W-TITLE-003", "wechat", "warn", "公众号标题风格", "含感叹号或「震惊/必看/速转」，不符合「正经、概括」", "去情绪词，用「原理/记录/实验报告」")
_r("W-BODY-001", "wechat", "error", "公众号正文不足 2000 字", "正文（不含图注、声明、标签）低于 2000 字，撑不起五段式", "补理论章细节或实验章步骤；确有理由要短，用 --ignore W-BODY-001 写明原因")
_r("W-BODY-002", "wechat", "warn", "公众号正文偏长", "超过最佳上限 2500 字", "压背景与花絮，保留实验章")
_r("W-BODY-003", "wechat", "error", "公众号正文超平台上限", "超过 5000 字，平台拒存", "拆成上下篇")
_r("W-STRUCT-001", "wechat", "error", "缺问好", "开头 200 字内没有问好（哈喽/大家好/同学们好/老师们好）", "按规范加一句像人说话的问好")
_r("W-STRUCT-002", "wechat", "warn", "缺本期主题句", "找不到「本期主题/今天/主题是」", "第二段一句话交代主题")
_r("W-STRUCT-003", "wechat", "warn", "章节过少", "小标题少于 3 个，不符合「分章节讲解」", "按课件脉络拆 03–06 章")
_r("W-FMT-001", "wechat", "error", "章节小标题缺编号", "小标题未以 01/02/03 这类两位编号开头（问好与结语除外）", "改成「## 01 章名」，编号连续")
_r("W-FMT-002", "wechat", "warn", "章节标题前后缺空行", "小标题上一行或下一行紧贴正文，章节挤在一起", "每个小标题前后各留一个空行")
_r("W-EXP-001", "wechat", "error", "缺实验/活动章", "未找到实验或活动专章（规范要求单独成章）", "新增一章：步骤→规范→成果→总结")
_r("W-EXP-002", "wechat", "warn", "实验章缺步骤", "实验章未出现「步骤/操作/流程」", "按 试剂-浓度-温度-时间-现象 逐项列")
_r("W-EXP-003", "wechat", "warn", "实验章缺安全规范", "未出现「注意/安全/防护/废液」", "补安全与注意事项")
_r("W-EXP-004", "wechat", "warn", "实验章缺成果展示", "未出现「成果/展示/结果/现象」", "加成果段并标「（图片：xxx）」")
_r("W-SUM-001", "wechat", "warn", "缺总结留空位", "未出现「此处留空」占位", "加「（此处留空，由负责人补充）」")
_r("W-SUM-002", "wechat", "warn", "总结被代写", "「实验总结」之后出现大段正文", "只留占位，不代写分析")
_r("W-END-001", "wechat", "warn", "缺结语", "结尾没有「下次/再见/下期/期待」", "补结语 + 下期预告")
_r("W-IMG-001", "wechat", "warn", "配图位偏少", "图片位少于 4 处", "成果展示处多放图")
_r("W-AUTH-001", "wechat", "warn", "缺作者身份", "未写明作者身份（负责人/任课教师/助教/导师/成员）；按规范不写任何学生姓名", "文末加一行身份，不带姓名")

# --- 小红书 -----------------------------------------------------------------

_r("X-TITLE-001", "xiaohongshu", "error", "小红书标题超长", "规范上限 20 字", "删修饰词，保留主体+钩子")
_r("X-TITLE-002", "xiaohongshu", "warn", "小红书标题缺钩子", "没有疑问/数字/悬念/反差，点击率低", "换成好奇向或悬念向结构")
_r("X-BODY-001", "xiaohongshu", "warn", "小红书正文偏短", "少于 200 字", "补一个具体细节或场景")
_r("X-BODY-002", "xiaohongshu", "warn", "小红书正文偏长", "超过 800 字，建议拆帖", "按原理/操作/玩法拆成独立帖")
_r("X-BODY-003", "xiaohongshu", "error", "小红书正文超上限", "超过 1000 字会被截断", "必须拆帖或删减")
_r("X-HOOK-001", "xiaohongshu", "warn", "开头钩子过长", "首行超过 80 字", "首行压到 40 字内")
_r("X-HOOK-002", "xiaohongshu", "info", "开头缺钩子特征", "首行没有疑问/反差/数字/第二人称", "加一句反常识或提问")
_r("X-TAG-001", "xiaohongshu", "warn", "标签过少", "少于 3 个", "补到 3–6 个")
_r("X-TAG-002", "xiaohongshu", "warn", "标签过多", "多于 6 个，显得堆砌", "删到 6 个内")
_r("X-IMG-001", "xiaohongshu", "warn", "配图位偏多", "达到或超过 15 处（规范：不宜 15+）", "合并冗余图，保留封面+成果+过程")
_r("X-CTA-001", "xiaohongshu", "warn", "缺互动引导", "结尾 60 字内没有互动词", "加一句低成本互动")
_r("X-PARA-001", "xiaohongshu", "info", "段落过少", "段落少于 3 段，缺乏呼吸感", "一句一行，拆成 4–8 段")
_r("X-FMT-001", "xiaohongshu", "warn", "小标题前后缺空行", "笔记里的小标题上下紧贴正文，读起来糊成一片", "每个小标题前后各留一个空行")
_r("X-LINK-001", "xiaohongshu", "warn", "小红书含外链", "正文外链不符合平台发布规范", "链接移到主页或评论区")

# --- 视频 -------------------------------------------------------------------

_r("V-TITLE-001", "video", "warn", "视频标题偏长", "建议 15 字内", "压到 15 字，保留一个梗或结果")
_r("V-DECL-001", "video", "warn", "缺拍摄归属声明", "未出现「课上拍摄/本课程」", "加「{机构}课上拍摄」")
_r("V-TAG-001", "video", "warn", "视频标签数量", "建议正好 5 个", "补足或删到 5 个")

# --- 多篇合集 ---------------------------------------------------------------

_r("COL-001", "collection", "error", "标题重复", "同一批笔记标题重复，读者难以区分", "每篇换不同风格标题")
_r("COL-002", "collection", "warn", "首行雷同", "多篇开头句式相同", "换钩子类型：数据、反常识、提问、结果前置")
_r("COL-003", "collection", "info", "篇数建议", "小红书一批建议 2–4 篇", "按内容点拆分")
_r("COL-004", "collection", "warn", "开场方式雷同", "同一批笔记用了同一种开场，读者刷到第二条就知道后面怎么写", "轮换开场：设问 / 提问 / 开门见山给结论 / 现场细节，同一批别重复")

# --- 规范细则补齐（v2.1，逐条对应《规范》原文） -----------------------------

_r("TXT-017", "common", "error", "不文明/攻击性语言", "出现辱骂、贬损、歧视性表达，违反规范「禁止水军、骂战、不文明语言」", "删除；需要表达不满时改成中性事实描述")
_r("TXT-018", "common", "warn", "化学式未写下标", "出现 H2O2 / CO2 / Fe3+ / OH- 等纯 ASCII 写法，专业度受损", "改成 H₂O₂ / CO₂ / Fe³⁺ / OH⁻，可加 --fix 自动替换")
_r("TXT-019", "common", "warn", "数字与单位粘连", "「5mL」「10g」缺空格，排版不规范", "写成「5 mL」「10 g」，可加 --fix")
_r("TXT-020", "common", "warn", "中文句里用英文标点", "中文语境出现半角 , . : ;", "改成全角 ，。：；，可加 --fix")
_r("TXT-021", "common", "info", "日期格式不统一", "同时出现 2026-11-05 / 2026.11.05 / 2026年11月5日 多种写法", "全篇统一为 YYYY-MM-DD")
_r("TXT-022", "common", "warn", "图片位描述过简", "「（图片：xx）」少于 6 字，拍摄者不知道拍什么", "写清主体+动作+机位，如「（图片：A 液沿壁倒入的侧面特写）」")
_r("TXT-023", "common", "warn", "引号/书名号不配对", "中文引号或书名号数量为奇数，有开无合", "补齐另一半；成对使用「」或“”")
_r("TXT-024", "common", "info", "未提数据来源渠道", "有数据结论但没写「公众号后台/小红书创作中心」等口径", "数据复盘类内容注明统计口径与时间窗")

_r("TXT-025", "common", "error", "图片说明与正文挤在同一行", "「（图片：…）」写进了正文句子，或一行塞了多条图注，Word 里贴不到正确位置", "一条图注独占一行，上下各空一行")
_r("TXT-026", "common", "warn", "图片说明前后缺空行", "图注自占一行，但上一行或下一行紧贴正文", "图注前后各留一个空行")

_r("W-PUB-001", "wechat", "info", "缺发布动作提示", "未出现「群发/发布配套/原创声明」等发布提醒", "文末补发布配套：群发通知、勾原创、建议时段")
_r("W-REPOST-001", "wechat", "warn", "转载未标来源", "出现「转载/分享」但没有「来源/出处/原文」", "如实标注来源公众号与原文链接")
_r("W-IMG-002", "wechat", "warn", "有章节没有配图", "存在整章 0 个图片位", "每章至少 1 张：PPT 截图或实拍")
_r("W-TITLE-004", "wechat", "info", "标题核心词未进正文", "标题里的关键词在正文没出现，搜索匹配差", "首段自然复述一次标题核心词")

_r("X-COVER-001", "xiaohongshu", "warn", "封面建议是纯文字海报", "规范要求减少文字类/纯文字封面", "换成艺术图、滤镜图或成果实拍")
_r("X-COVER-002", "xiaohongshu", "info", "缺封面建议", "没有写明用哪张图做封面", "指定一张最抓眼的成果图或课堂实拍")
_r("X-IMG-002", "xiaohongshu", "warn", "配图建议含文字型素材", "配图里出现「文字/海报/截图含字」类描述", "优先用不带文字的实拍或素材图")
_r("X-SCHED-001", "xiaohongshu", "error", "排期同日多条", "排期表里同一天安排了两条以上（规范：每天 1 条、一天不超过 2 条）", "拆到不同日期，间隔均匀")
_r("X-SCHED-002", "xiaohongshu", "warn", "发布时段不在黄金窗口", "时间不在 19:00–23:00 或 8:00–9:30", "改到黄金时段，或用定时发布")
_r("X-DECL-001", "xiaohongshu", "warn", "缺作者身份行", "没有「任课教师/助教/学生作者/负责人」这类身份行（不写姓名）", "正文末尾加一行作者身份，不带姓名")
_r("X-TAG-003", "xiaohongshu", "info", "标签重复", "同一个标签出现两次以上", "去重，保留最相关的 3–6 个")
_r("V-COVER-001", "video", "info", "缺封面处理说明", "没有写封面用哪一帧/是否截帧", "封面用清晰第一帧，模糊则截取清晰帧")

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
    title: str = ""
    title_len: int = 0
    body_len: int = 0
    cjk: int = 0
    latin_words: int = 0
    paragraphs: int = 0
    sections: int = 0
    image_slots: int = 0
    video_slots: int = 0
    emoji: int = 0
    exclamations: int = 0
    tags: int = 0
    links: int = 0


@dataclass
class Report:
    platform: str
    source: str
    stats: Stats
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
# 文本工具
# ---------------------------------------------------------------------------

CJK_RE = re.compile(r"[\u4e00-\u9fff]")
LATIN_WORD_RE = re.compile(r"[A-Za-z]+(?:['-][A-Za-z]+)?")
EMOJI_RE = re.compile(
    "[" "\U0001F300-\U0001FAFF" "\U0001F000-\U0001F2FF"
    "\u2600-\u27BF" "\u2B00-\u2BFF" "\uFE0F\u200D" "]+"
)
TAG_RE = re.compile(r"#([^#\s]{1,30})")
LINK_RE = re.compile(r"https?://[^\s)）>\"']+")
MD_HEADING_RE = re.compile(r"^\s{0,3}(#{1,6})\s*(.+?)\s*#*\s*$")
MD_INLINE_RE = re.compile(r"(\*\*|\*|__|_|`|~~)")

IMAGE_BRACKET_FULL = re.compile(r"（\s*图\s*片")
IMAGE_BRACKET_HALF = re.compile(r"\(\s*图\s*片")
VIDEO_BRACKET = re.compile(r"（\s*视\s*频")

# 「第一」需排除序号用法：第一步、第一次、第一章、第一组……
ABSOLUTE_PATTERNS = [
    (r"最强", "最强"),
    (r"最佳", "最佳"),
    (r"最好", "最好"),
    (r"第一(?![步次章节部分组张天条个阶段轮遍句页名])", "第一"),
    (r"唯一", "唯一"),
    (r"100\s*%", "100%"),
    (r"百分百", "百分百"),
    (r"绝对", "绝对"),
    (r"顶级", "顶级"),
    (r"史上最", "史上最"),
    (r"全网最", "全网最"),
]
SENTIMENT_WORDS = ["泪目", "破防", "泪流满面", "感动到哭", "震撼", "惊呆", "太治愈", "天花板"]
MEDICAL_WORDS = ["治愈", "根治", "药到病除", "包治", "抗癌", "降血糖", "减肥特效"]
ADS_WORDS = ["加微信", "免费领取", "私信我", "扫码进群", "点击领取", "限时抢", "带货"]
TITLE_HOOK_WORDS = ["｜", "？", "?", "！", "!", "…", "竟然", "居然", "为什么", "怎么", "谁",
                    "多少", "别", "不要", "真相", "翻车", "失败", "傻了", "没想到", "体验"]
CTA_WORDS = ["评论", "收藏", "点赞", "说说", "猜", "交作业", "留言", "投票", "关注", "转发"]
GENUS_WHITELIST = [
    "Escherichia", "Bacillus", "Staphylococcus", "Streptococcus", "Saccharomyces",
    "Arabidopsis", "Drosophila", "Homo", "Vibrio", "Pseudomonas", "Lactobacillus",
    "Aspergillus", "Penicillium", "Candida", "Salmonella", "Clostridium",
]
ONLINE_DECL = ["原创", "作者"]
IP_DECL = ["素材来源于网络", "侵权必删", "课件", "禁止外传", "AI生成", "AI 生成"]
NONCOMMERCIAL_DECL = ["不做广告", "无任何商业", "教育交流", "旨在促进"]

# 规范「禁止水军、骂战、不文明语言」——命中即 error
UNCIVIL_WORDS = ["傻逼", "智障", "脑残", "废物", "垃圾人", "去死", "滚蛋", "白痴", "贱", "恶心死了"]

# 化学式 ASCII → 下标/上标（--fix 与 TXT-018 共用同一张表）
CHEM_FIX = [
    ("H2O2", "H₂O₂"), ("H2O", "H₂O"), ("CO2", "CO₂"), ("O2", "O₂"), ("N2", "N₂"),
    ("NH4+", "NH₄⁺"), ("Fe3+", "Fe³⁺"), ("Fe2+", "Fe²⁺"), ("Cu2+", "Cu²⁺"),
    ("Ca2+", "Ca²⁺"), ("Mg2+", "Mg²⁺"), ("Na+", "Na⁺"), ("K+", "K⁺"),
    ("OH-", "OH⁻"), ("Cl-", "Cl⁻"), ("NO3-", "NO₃⁻"), ("SO42-", "SO₄²⁻"),
    ("H+", "H⁺"), ("CO32-", "CO₃²⁻"), ("HCO3-", "HCO₃⁻"),
]
CHEM_ASCII = [a for a, _ in CHEM_FIX]

# 数字与单位之间应有半角空格
UNIT_TIGHT_RE = re.compile(r"\d(?:mL|mg|kg|mol|mmol|μm|nm|℃|°C|min|sec|h|L|g|M)(?![A-Za-z])")

# 中文语境里的英文标点
CJK_HALF_PUNCT_RE = re.compile(r"[\u4e00-\u9fff][,;:]|[,;:][\u4e00-\u9fff]")

DATE_PATTERNS = [
    r"\d{4}-\d{1,2}-\d{1,2}",
    r"\d{4}\.\d{1,2}\.\d{1,2}",
    r"\d{4}\s*年\s*\d{1,2}\s*月\s*\d{1,2}\s*日",
]

META_LINE_RE = re.compile(r"^(?:\*\*)?(?:建议发布|发布建议|发布时段|发布时间|发布配套|发布排期|排期建议|排期|封面建议|配图建议|标签|摘要)")


def normalize_platform(raw: str) -> Optional[str]:
    if not raw:
        return None
    key = raw.strip().lower()
    if key in PLATFORM_ALIASES:
        return PLATFORM_ALIASES[key]
    return key if key in PLATFORMS else None


def strip_markdown(text: str) -> str:
    """去掉 Markdown 标记，保留可读文本用于字数与内容检查。"""
    out: List[str] = []
    in_code = False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            in_code = not in_code
            continue
        if in_code:
            continue
        m = MD_HEADING_RE.match(line)
        if m:
            line = m.group(2)
        line = re.sub(r"!\[[^\]]*\]\([^)]*\)", "", line)
        line = re.sub(r"\[([^\]]*)\]\([^)]*\)", r"\1", line)
        line = MD_INLINE_RE.sub("", line)
        out.append(line.replace("\u3000", " ").strip())
    return "\n".join(out)


def count_len(text: str) -> int:
    return len(re.sub(r"\s", "", text))


def count_emoji(text: str) -> int:
    n = 0
    for m in EMOJI_RE.finditer(text):
        n += len([c for c in m.group(0) if c not in ("\uFE0F", "\u200D")])
    return n


def paragraphs_of(text: str) -> List[str]:
    paras, buf = [], []
    for line in text.split("\n"):
        if line.strip():
            buf.append(line.strip())
        elif buf:
            paras.append(" ".join(buf))
            buf = []
    if buf:
        paras.append(" ".join(buf))
    return paras


def sections_of(text: str) -> List[str]:
    found = []
    for line in text.split("\n"):
        s = line.strip()
        m = MD_HEADING_RE.match(s)
        if m and len(m.group(1)) >= 2:
            found.append(m.group(2))
            continue
        if re.match(r"^(0\d|1\d|2\d)\s*[、.．]?\s*[^\d]", s) and count_len(s) <= 30:
            found.append(s)
            continue
        if re.match(r"^(第[一二三四五六七八九十]+|[一二三四五六七八九十]+、)", s) and count_len(s) <= 30:
            found.append(s)
    return found


def heading_format_issues(text: str) -> List[tuple]:
    """公众号章节排版：小标题必须带 01/02 这类两位编号，且每章前留一个空行。

    问好、结语属于固定段落，不要求编号；返回 [(kind, 标题)] 供报错使用。
    """
    issues = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        s = line.strip()
        m = MD_HEADING_RE.match(s)
        if not m or len(m.group(1)) < 2:
            continue
        name = m.group(2).strip()
        if re.match(r"^(问好|结语|尾声|写在最后)", name):
            continue
        if not re.match(r"^0\d", name):
            issues.append(("no_number", name))
        if i > 0 and lines[i - 1].strip():
            issues.append(("no_blank", name))
        if i + 1 < len(lines) and lines[i + 1].strip():
            issues.append(("no_blank_after", name))
    return issues


def heading_spacing_issues(text: str) -> List[tuple]:
    """小标题前后各留一个空行；小红书与公众号同一标准。"""
    issues = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        m = MD_HEADING_RE.match(line.strip())
        if not m:
            continue
        name = m.group(2).strip()
        if i > 0 and lines[i - 1].strip():
            issues.append(("no_blank_before", name))
        if i + 1 < len(lines) and lines[i + 1].strip():
            issues.append(("no_blank_after", name))
    return issues


def layout_issues_media(text: str) -> List[tuple]:
    """图片位排版：一条图注独占一行，且前后各一个空行。

    返回 [(kind, 行内容)]：
    inline = 图注和正文挤在同一行，或一行塞了多条图注
    tight  = 图注自占一行，但上下紧贴正文
    """
    issues = []
    lines = text.split("\n")
    for i, line in enumerate(lines):
        s = line.strip()
        if not s:
            continue
        slots = MEDIA_NOTE_RE.findall(s)
        if not slots:
            continue
        rest = MEDIA_NOTE_RE.sub("", s)
        rest = re.sub(r"[\s，。、；：！？,.;:!?（）()「」“”\-—…·]", "", rest)
        if rest or len(slots) > 1:
            issues.append(("inline", s[:40]))
            continue
        if (i > 0 and lines[i - 1].strip()) or (i + 1 < len(lines) and lines[i + 1].strip()):
            issues.append(("tight", s[:40]))
    return issues


OPENING_SCENE_WORDS = ["今天", "上次", "那天", "课上", "实验室", "教室", "上周", "昨天", "第一次", "讲台"]


def opening_style(text: str) -> str:
    """粗分开场方式，用来判断一批笔记是否雷同：提问 / 数字 / 反差 / 现场 / 陈述。"""
    first = next((l.strip() for l in strip_markdown(text).split("\n") if l.strip()), "")
    head = first[:60]
    if re.search(r"[？?]", head):
        return "提问"
    if re.search(r"\d", head):
        return "数字"
    if find_any(head, ["不是", "别", "其实", "没想到", "居然", "反而", "并不"]):
        return "反差"
    if find_any(head, OPENING_SCENE_WORDS):
        return "现场"
    return "陈述"


def find_any(text: str, words: Iterable[str]) -> bool:
    return any(w in text for w in words)


def slice_by_keyword(text: str, keyword: str, span: int = 800) -> str:
    idx = text.find(keyword)
    return text[idx: idx + span] if idx >= 0 else ""


DECL_LINE_RE = re.compile(
    r"^\s*(?:作者声明|作者|原创声明|素材说明|活动说明|声明|免责声明|转载|版权|标签|话题|封面建议|配图建议|发布建议|建议发布|（?\s*(?:排版|封面|配图|发布)建议)\s*[：:）]"
)


def strip_declarations(plain: str) -> str:
    """去掉文末声明块与纯标签行，用于判断正文真正的结尾（互动引导是否在正文里）。"""
    keep = []
    for line in plain.split("\n"):
        s = line.strip()
        if not s:
            continue
        if DECL_LINE_RE.match(s):
            continue
        if re.fullmatch(r"(#[^#\s]{1,30}\s*)+", s):
            continue
        if re.fullmatch(r"[-—]{3,}", s):
            continue
        if s.startswith("（") and any(k in s for k in ("声明", "排版", "配图", "封面", "建议", "说明")):
            continue
        keep.append(s)
    return "\n".join(keep)


MEDIA_NOTE_RE = re.compile(r"（\s*(?:图片|视频|图|视频截图)[^）]{0,120}）")


def strip_media_notes(plain: str) -> str:
    """「（图片：xxx）」是排版提示，不进正文字数；发布时会被真实图片替换。"""
    return re.sub(r"\s", "", MEDIA_NOTE_RE.sub("", plain))


def content_tail(plain: str, n: int) -> str:
    """正文真正的结尾（去掉声明块与标签行），用于判断互动引导与结语。"""
    return strip_declarations(plain)[-n:]


META_MARKERS = ["发布配套", "发布信息", "编注", "标题备选", "备选标题", "排版建议"]


def trim_meta(plain: str) -> str:
    """稿子里常带「标题备选／发布配套／编注」等编辑信息，检查正文时把它们截掉。"""
    cut = len(plain)
    for marker in META_MARKERS:
        idx = plain.find(marker)
        if idx > len(plain) * 0.35:
            cut = min(cut, idx)
    return plain[:cut].rstrip()


def extract_meta(plain: str) -> List[str]:
    """把「建议发布 / 封面建议 / 标签 / 摘要 / 排期」这类编辑信息行抽出来，
    供排期、时段、封面规则单独判断（正文检查会把它截掉）。"""
    out = []
    for line in plain.split("\n"):
        s = line.strip().lstrip("-").strip()
        if META_LINE_RE.match(s):
            out.append(s)
    return out


def schedule_times(meta: List[str]) -> List[Tuple[int, int]]:
    times = []
    for line in meta:
        for h, m in re.findall(r"(\d{1,2})\s*[:：]\s*(\d{2})", line):
            hh, mm = int(h), int(m)
            if 0 <= hh <= 23 and 0 <= mm <= 59:
                times.append((hh, mm))
    return times


def same_day_collision(meta: List[str]) -> str:
    """排期表里同一天出现两条以上 -> 返回该日期标记。"""
    tokens = []
    for line in meta:
        for tok in re.findall(r"(当天|次日|第二天|当日|第三日|第三晚|第\d天)", line):
            tokens.append(tok)
    for tok in set(tokens):
        if tokens.count(tok) >= 2:
            return tok
    # 表格里同一天可能写成「10-01」这类日期，也做一次统计
    dates = []
    for line in meta:
        dates += re.findall(r"\d{1,2}[-/.]\d{1,2}", line)
    for d in set(dates):
        if dates.count(d) >= 2:
            return d
    return ""


def split_title_body(raw: str, cli_title: Optional[str] = None,
                     cli_body: Optional[str] = None) -> Tuple[str, str]:
    text = raw.replace("\r\n", "\n").replace("\r", "\n").strip()
    if cli_title and cli_body:
        return cli_title.strip(), cli_body.strip()

    lines = text.split("\n")
    title = (cli_title or "").strip()
    body_start = 0

    if not title:
        for idx, line in enumerate(lines[:6]):
            m = MD_HEADING_RE.match(line)
            if m and len(m.group(1)) == 1:
                title = m.group(2)
                body_start = idx + 1
                break
        if not title:
            for idx, line in enumerate(lines[:6]):
                m = re.match(r"(?:标题|题目|Title)\s*[：:]\s*(.+)", line.strip(), re.I)
                if m:
                    title = m.group(1).strip()
                    body_start = idx + 1
                    break
        if not title and lines:
            first = lines[0].strip()
            if 0 < count_len(first) <= 64 and not first.endswith(("。", "！", "?", "？")):
                title = first
                body_start = 1

    body = cli_body.strip() if cli_body else "\n".join(lines[body_start:]).strip()
    return title, body

# ---------------------------------------------------------------------------
# 检查实现
# ---------------------------------------------------------------------------


def add(report: Report, code: str, evidence: str = "", section: str = "") -> None:
    """按注册表追加问题；同 code 只记一次。"""
    if any(i.code == code for i in report.issues):
        return
    rule = RULES[code]
    report.issues.append(Issue(rule.code, rule.level, rule.title, rule.fix, evidence, section))


def check_common(report: Report, title: str, body: str, plain: str, platform: str) -> None:
    lim = LIMITS[platform]

    if not title:
        add(report, "TXT-001")
    if not body:
        add(report, "TXT-002")
        return

    paras = paragraphs_of(body)
    if paras:
        longest = max(paras, key=count_len)
        if count_len(longest) > 350:
            add(report, "TXT-003", longest[:60] + "…")

    sentences = [s for s in re.split(r"[。！？!?\n]", plain) if count_len(s) >= 12]
    seen, dup = set(), ""
    for s in sentences:
        norm = re.sub(r"\s", "", s)
        if norm in seen:
            dup = s
            break
        seen.add(norm)
    if dup:
        add(report, "TXT-004", dup[:50])

    emo = count_emoji(body)
    if emo > lim["emoji_max"]:
        add(report, "TXT-005", f"emoji≈{emo}，上限建议 {lim['emoji_max']}")

    excl = body.count("！") + body.count("!")
    if excl > 10:
        add(report, "TXT-006", f"感叹号 {excl} 个")

    if IMAGE_BRACKET_HALF.search(body):
        add(report, "TXT-007", "出现半角 (图片")

    for wrong, right in (("ml", "mL"), ("ML", "mL"), ("°C", "℃")):
        if wrong in body and right in body:
            add(report, "TXT-008", f"{wrong} 与 {right} 混用")

    for genus in GENUS_WHITELIST:
        m = re.search(rf"\b{genus}\s+[a-z]{{3,}}\b", body)
        if m:
            ctx = body[max(0, m.start() - 1): m.end() + 1]
            if "*" not in ctx and "_" not in ctx:
                add(report, "TXT-009", m.group(0))
            break

    joined = title + "\n" + body
    for pattern, label in ABSOLUTE_PATTERNS:
        if re.search(pattern, joined):
            add(report, "TXT-010", label)
            break
    for w in SENTIMENT_WORDS:
        if w in joined:
            add(report, "TXT-011", w)
            break
    for w in MEDICAL_WORDS:
        if w in joined:
            add(report, "TXT-012", w)
            break
    for w in ADS_WORDS:
        if w in joined:
            add(report, "TXT-013", w)
            break

    links = LINK_RE.findall(body)
    if links:
        add(report, "TXT-014", links[0])

    missing = []
    if not find_any(body, ONLINE_DECL):
        missing.append("原创/作者")
    if platform == "wechat":
        if not find_any(body, IP_DECL):
            missing.append("素材与课件")
        if not find_any(body, NONCOMMERCIAL_DECL):
            missing.append("非商业/教育")
    if missing:
        add(report, "TXT-015", "缺：" + "、".join(missing))

    if re.search(r"(研究表明|实验证明|数据显示|据研究)", body) and not re.search(
            r"（[A-Za-z\u4e00-\u9fff]+[，,]?\s*\d{4}|参考文献|\[[0-9]+\])", body):
        add(report, "TXT-016", "强结论无出处")

    # --- v2.1 通用补充 ---
    for w in UNCIVIL_WORDS:
        if w in joined:
            add(report, "TXT-017", w)
            break

    bad_chem = []
    for a in CHEM_ASCII:
        if re.search(rf"(?<![A-Za-z]){re.escape(a)}(?![0-9A-Za-z])", joined):
            bad_chem.append(a)
    if bad_chem:
        add(report, "TXT-018", "、".join(bad_chem[:4]))

    m = UNIT_TIGHT_RE.search(body)
    if m and not re.search(r"\d\s+(?:mL|mg|kg|mol|mmol|min|sec|L|g|nm|℃|h)(?![A-Za-z])", body):
        add(report, "TXT-019", m.group(0))

    m = CJK_HALF_PUNCT_RE.search(body)
    if m:
        add(report, "TXT-020", m.group(0))

    kinds = [k for k, pat in zip(("YYYY-MM-DD", "YYYY.MM.DD", "YYYY年M月D日"),
                                 DATE_PATTERNS) if re.search(pat, body)]
    if len(kinds) > 1:
        add(report, "TXT-021", " / ".join(kinds))

    for note in re.findall(r"（\s*图\s*片\s*[：:]?\s*([^）]*)）", body):
        if count_len(note) < 6:
            add(report, "TXT-022", f"「{note[:12]}」{count_len(note)} 字")
            break

    pairs = [("“", "”"), ("「", "」"), ("《", "》")]
    for left, right in pairs:
        if body.count(left) != body.count(right):
            add(report, "TXT-023", f"{left}{body.count(left)} / {right}{body.count(right)}")
            break

    if re.search(r"(阅读量|点赞|收藏|完播|转化)", body) and not find_any(
            body, ["后台", "创作中心", "统计口径", "数据来源", "截至"]):
        add(report, "TXT-024")


def check_wechat(report: Report, title: str, body: str, plain: str,
                 fmt_issues: Iterable[tuple] = ()) -> None:
    lim = LIMITS["wechat"]
    tl = count_len(title)

    if tl > lim["title_max"]:
        add(report, "W-TITLE-001", f"{tl} 字 / 上限 {lim['title_max']}")
    elif tl < lim["title_min"]:
        add(report, "W-TITLE-002", f"{tl} 字")
    if any(w in title for w in ["震惊", "必看", "速转"]) or title.count("！") > 1:
        add(report, "W-TITLE-003", title[:30])

    bl = count_len(strip_declarations(plain))
    if bl > lim["body_hard_max"]:
        add(report, "W-BODY-003", f"{bl} 字 / 上限 {lim['body_hard_max']}")
    elif bl > lim["body_best_max"]:
        add(report, "W-BODY-002", f"{bl} 字")
    elif bl < lim["body_min"]:
        add(report, "W-BODY-001", f"{bl} 字")

    head = plain[:200]
    if not find_any(head, ["哈喽", "hello", "Hello", "HELLO", "大家好", "hi", "Hi", "你好", "同学们好", "老师们好", "各位同学"]):
        add(report, "W-STRUCT-001", head[:40])

    if not find_any(plain[:600], ["本期主题", "今天的主题", "这期", "主题是", "今天咱们", "今天这篇", "本期"]):
        add(report, "W-STRUCT-002")

    secs = sections_of(body)
    if len(secs) < 3:
        add(report, "W-STRUCT-003", f"识别到 {len(secs)} 个")

    for kind, name in fmt_issues:
        add(report, "W-FMT-001" if kind == "no_number" else "W-FMT-002", name[:30])

    if not find_any(plain, ["实验", "活动", "实操", "动手"]):
        add(report, "W-EXP-001")
    else:
        anchor = ""
        for k in ["实验实操", "实验部分", "动手", "实验", "活动"]:
            seg = slice_by_keyword(plain, k, 1500)
            if seg:
                anchor = seg
                break
        if not find_any(anchor, ["步骤", "操作", "流程"]):
            add(report, "W-EXP-002")
        if not find_any(anchor, ["注意", "安全", "规范", "防护", "废液", "手套", "护目镜"]):
            add(report, "W-EXP-003")
        if not find_any(anchor, ["成果", "展示", "结果", "现象"]):
            add(report, "W-EXP-004")

    if "留空" not in plain:
        add(report, "W-SUM-001")
    else:
        for k in ["实验总结", "课堂总结"]:
            seg = slice_by_keyword(plain, k, 200)
            if seg and "留空" not in seg and count_len(seg) > 120:
                add(report, "W-SUM-002", seg[:40])
                break

    tail = plain[-300:]
    if not find_any(tail, ["下次", "再见", "下期", "期待", "bye", "Bye"]):
        add(report, "W-END-001", tail[-40:])

    imgs = len(IMAGE_BRACKET_FULL.findall(body))
    if imgs < 4:
        add(report, "W-IMG-001", f"{imgs} 处")

    if not re.search(r"(负责人|导师|成员|任课教师|教师|讲师|助教|作者)", plain):
        add(report, "W-AUTH-001")

    # --- v2.1 公众号补充 ---
    if not find_any(plain, ["群发", "发布配套", "建议发布", "原创声明", "勾原创"]):
        add(report, "W-PUB-001")

    if "转载" in plain and not find_any(plain, ["来源", "出处", "原文", "转载自"]):
        add(report, "W-REPOST-001", "提到转载但无来源")

    blocks = re.split(r"\n(?=(?:##\s|0\d\s|第[一二三四五六七八九十]+章))", body)
    empty_secs = [b.strip().split("\n")[0][:24] for b in blocks
                  if len(b.strip()) > 80 and not IMAGE_BRACKET_FULL.search(b) and not IMAGE_BRACKET_HALF.search(b)
                  and "留空" not in b and "总结" not in b.strip().split("\n")[0]]
    if empty_secs and len(blocks) >= 3:
        add(report, "W-IMG-002", empty_secs[0])

    core = [w for w in re.split(r"[｜|：:，,？?！!、\s]", title) if count_len(w) >= 2]
    if core and not any(w in plain for w in core):
        add(report, "W-TITLE-004", core[0])


def check_xhs(report: Report, title: str, body: str, plain: str,
              meta: Optional[List[str]] = None) -> None:
    meta = meta or []
    lim = LIMITS["xiaohongshu"]
    tl = count_len(title)

    if tl > lim["title_max"]:
        add(report, "X-TITLE-001", f"{tl} 字 / 上限 {lim['title_max']}")
    if not find_any(title, TITLE_HOOK_WORDS) and not re.search(r"[0-9一二三四五六七八九十]+\s*[步秒分天个组次条]", title) and not re.search(r"\d", title):
        add(report, "X-TITLE-002", title[:30])

    bl = count_len(plain)
    if bl > lim["body_hard_max"]:
        add(report, "X-BODY-003", f"{bl} 字 / 上限 {lim['body_hard_max']}")
    elif bl > lim["body_best_max"]:
        add(report, "X-BODY-002", f"{bl} 字")
    elif bl < lim["body_min"]:
        add(report, "X-BODY-001", f"{bl} 字")

    first = next((l for l in body.split("\n") if l.strip()), "")
    if count_len(first) > 80:
        add(report, "X-HOOK-001", first[:50])
    elif not find_any(first, TITLE_HOOK_WORDS + ["你", "我"]):
        add(report, "X-HOOK-002", first[:40])

    tags = TAG_RE.findall(body)
    if len(tags) < 3:
        add(report, "X-TAG-001", f"{len(tags)} 个")
    elif len(tags) > 6:
        add(report, "X-TAG-002", f"{len(tags)} 个")

    imgs = len(IMAGE_BRACKET_FULL.findall(body)) + len(IMAGE_BRACKET_HALF.findall(body))
    if imgs >= lim["img_soft_max"]:
        add(report, "X-IMG-001", f"{imgs} 处")

    tail = content_tail(body, 60)
    if not find_any(tail, CTA_WORDS):
        add(report, "X-CTA-001", tail[-30:])

    if len(paragraphs_of(body)) < 3:
        add(report, "X-PARA-001")

    if LINK_RE.search(body):
        add(report, "X-LINK-001")

    # --- v2.1 小红书补充（规范「封面 / 发布 / 声明 / 标签」原文）---
    cover = [l for l in meta if "封面" in l]
    if not cover:
        add(report, "X-COVER-002")
    elif any(k in cover[0] for k in ["纯文字", "文字海报", "文字类海报", "大字报"]) and not any(
            n in cover[0] for n in ["不要", "避免", "少用", "别用", "不宜"]):
        add(report, "X-COVER-001", cover[0][:40])

    pic_notes = [l for l in meta if "配图" in l]
    for l in pic_notes:
        if any(k in l for k in ["文字", "海报", "含字"]):
            add(report, "X-IMG-002", l[:40])
            break

    tok = same_day_collision(meta)
    if tok:
        add(report, "X-SCHED-001", f"同一天：{tok}")

    times = schedule_times(meta)
    if times:
        bad = [f"{h:02d}:{m:02d}" for h, m in times
               if not ((19 <= h <= 23) or (h == 8 and m <= 30) or (h == 9 and m <= 30))]
        if bad:
            add(report, "X-SCHED-002", "、".join(bad[:3]))

    if not re.search(r"(任课教师|教师|讲师|助教|学生作者|作者|负责人|导师|成员)", plain):
        add(report, "X-DECL-001")

    tags = TAG_RE.findall(body)
    dup_tags = [t for t in set(tags) if tags.count(t) > 1]
    if dup_tags:
        add(report, "X-TAG-003", "、".join(dup_tags[:3]))


def check_video(report: Report, title: str, body: str, plain: str) -> None:
    if count_len(title) > LIMITS["video"]["title_max"]:
        add(report, "V-TITLE-001", f"{count_len(title)} 字")
    if not find_any(plain, ["课上拍摄", "本课程", "课程名称"]):
        add(report, "V-DECL-001")
    tags = TAG_RE.findall(body)
    if len(tags) != 5:
        add(report, "V-TAG-001", f"{len(tags)} 个")

    if not find_any(body + title, ["封面", "第一帧", "截帧"]):
        add(report, "V-COVER-001")


def build_stats(title: str, body: str, plain: str) -> Stats:
    return Stats(
        title=title,
        title_len=count_len(title),
        body_len=count_len(strip_declarations(plain)),
        cjk=len(CJK_RE.findall(plain)),
        latin_words=len(LATIN_WORD_RE.findall(plain)),
        paragraphs=len(paragraphs_of(body)),
        sections=len(sections_of(body)),
        image_slots=len(IMAGE_BRACKET_FULL.findall(body)) + len(IMAGE_BRACKET_HALF.findall(body)),
        video_slots=len(VIDEO_BRACKET.findall(body)),
        emoji=count_emoji(body),
        exclamations=body.count("！") + body.count("!"),
        tags=len(TAG_RE.findall(body)),
        links=len(LINK_RE.findall(body)),
    )


def check_text(raw: str, platform: str, source: str = "<stdin>",
               title: Optional[str] = None, body: Optional[str] = None) -> Report:
    t, b = split_title_body(raw, title, body)
    plain = trim_meta(strip_markdown(b))
    counted = strip_media_notes(plain)
    report = Report(platform=platform, source=source, stats=build_stats(t, plain, counted))
    for kind, snippet in layout_issues_media(b):
        add(report, "TXT-025" if kind == "inline" else "TXT-026", snippet)

    meta = extract_meta(plain)
    check_common(report, t, plain, counted, platform)
    if platform == "wechat":
        check_wechat(report, t, plain, counted, heading_format_issues(b))
    elif platform == "xiaohongshu":
        for _kind, name in heading_spacing_issues(b):
            add(report, "X-FMT-001", name[:30])
        check_xhs(report, t, plain, counted, meta)
    elif platform == "video":
        check_video(report, t, plain, counted)

    order = {"error": 0, "warn": 1, "info": 2}
    report.issues.sort(key=lambda i: (order[i.level], i.code))
    return report


def split_collection(raw: str) -> List[Tuple[str, str]]:
    """按 '## ' 切分合集，只保留真正的笔记段（含「标题」或「正文」标记），
    跳过「发布排期建议」「封面方案」「说明」这类非笔记章节。"""
    text = raw.replace("\r\n", "\n")
    chunks = re.split(r"^\s*##\s+", text, flags=re.M)
    if len(chunks) <= 1:
        return [("", text)]

    out: List[Tuple[str, str]] = []
    for c in chunks[1:]:
        lines = c.split("\n")
        heading = lines[0].strip()
        body = "\n".join(lines[1:])
        body = re.sub(r"^\*\*正文[（(].*?[)）]\*\*\s*\n?", "", body, flags=re.M)

        looks_note = ("**标题**" in body) or ("正文" in body) or ("标题：" in body)
        if not looks_note and re.match(r"^(发布|排期|建议|说明|封面|标签|注意|附)", heading):
            continue

        m = re.search(r"\*\*标题\*\*\s*[：:]\s*(.+)", body)
        if m:
            out.append((m.group(1).strip(), body.replace(m.group(0), "", 1)))
        else:
            out.append((heading, body))
    return out if out else [("", text)]


def check_collection(raw: str, platform: str, source: str) -> Tuple[List[Report], List[Issue]]:
    parts = split_collection(raw)
    reports: List[Report] = []
    extra: List[Issue] = []

    titles, firsts = [], []
    for idx, (t, b) in enumerate(parts, 1):
        reports.append(check_text(b, platform, f"{source}#{idx}", title=t))
        titles.append(t)
        first = next((l for l in strip_markdown(b).split("\n") if l.strip()), "")
        firsts.append(first[:20])

    dup = [t for t in titles if t and titles.count(t) > 1]
    if dup:
        extra.append(Issue("COL-001", "error", RULES["COL-001"].title, RULES["COL-001"].fix, dup[0]))
    dup_first = [f for f in firsts if f and firsts.count(f) > 1]
    if dup_first:
        extra.append(Issue("COL-002", "warn", RULES["COL-002"].title, RULES["COL-002"].fix, dup_first[0]))
    if not 2 <= len(parts) <= 4:
        extra.append(Issue("COL-003", "info", RULES["COL-003"].title, RULES["COL-003"].fix, f"{len(parts)} 篇"))
    styles = [opening_style(b) for _, b in parts]
    if len(parts) >= 2 and len(set(styles)) == 1:
        extra.append(Issue("COL-004", "warn", RULES["COL-004"].title, RULES["COL-004"].fix,
                           f"{len(parts)} 篇都是{styles[0]}开场"))
    return reports, extra

# ---------------------------------------------------------------------------
# 输出
# ---------------------------------------------------------------------------


def fmt_report(rep: Report, strict: bool = False) -> str:
    s, lim = rep.stats, LIMITS[rep.platform]
    lines = [f"{TOOL} v{VERSION} · {rep.platform} · {rep.source}", "─" * 60]
    mark = "✓" if s.title_len <= lim["title_max"] else f"✗ 上限 {lim['title_max']}"
    title_part = f"   「{s.title[:40]}」" if s.title else ""
    lines.append(f"标题  {s.title_len:>4} 字   {mark}{title_part}")
    lines.append(f"正文  {s.body_len:>4} 字   建议 {lim['body_min']}–{lim['body_best_max']}，上限 {lim['body_hard_max']}")
    if rep.platform == "wechat":
        lines.append(f"结构  章节 {s.sections} · 图片位 {s.image_slots} · 视频位 {s.video_slots} · 段落 {s.paragraphs}")
    if rep.platform == "xiaohongshu":
        lines.append(f"要素  段落 {s.paragraphs} · 标签 {s.tags} · 图片位 {s.image_slots} · emoji {s.emoji}")
    lines.append(f"结论  {rep.verdict}（error {rep.count('error')} / warn {rep.count('warn')} / info {rep.count('info')}）")
    lines.append("─" * 60)

    tags = {"error": "[ERROR]", "warn": "[WARN ]", "info": "[INFO ]"}
    for level in ("error", "warn", "info"):
        for i in rep.issues:
            if i.level != level:
                continue
            lines.append(f"{tags[level]} {i.code}  {i.message}")
            if i.evidence:
                lines.append(f"        证据：{i.evidence}")
            lines.append(f"        修法：{i.fix}")
    if not rep.issues:
        lines.append("没有发现问题。原创声明与发布时段仍需人工确认。")
    if strict and rep.count("warn"):
        lines.append("")
        lines.append("--strict 已开启：warning 视为不通过。")
    return "\n".join(lines)


def fmt_multi(reports: List[Report], extra: List[Issue], strict: bool) -> str:
    lines = [f"{TOOL} v{VERSION} · 多篇检查 · {len(reports)} 篇", "─" * 60]
    total_e = total_w = 0
    for rep in reports:
        total_e += rep.count("error")
        total_w += rep.count("warn")
        lines.append(f"[{rep.verdict}] {rep.source}  标题 {rep.stats.title_len} 字 / 正文 {rep.stats.body_len} 字")
        for i in rep.issues:
            if i.level in ("error", "warn"):
                lines.append(f"        {i.code} {i.message} → {i.fix}")
    for i in extra:
        lines.append(f"[{i.level.upper()[:5]}] {i.code} {i.message}（{i.evidence}）→ {i.fix}")
    lines.append("─" * 60)
    lines.append(f"合计 error {total_e} / warn {total_w}")
    return "\n".join(lines)


def footer_block() -> str:
    return (
        "作者：{机构}负责人（不写姓名）\n"
        "原创声明：本文为 {机构}原创内容，转载请注明出处。\n"
        "素材说明：部分素材来源于网络，侵权必删；课程课件为团队内部资料，禁止外传、禁止盗用；部分素材/文字由 AI 生成。\n"
        "活动说明：本分享旨在促进同学们对〔主题〕的了解，旨在教育交流；本团队无任何商业联系与商业来往。\n"
        "（小红书可只保留：作者 + 原创声明 + 素材说明，2–3 行）"
    )


def rules_table() -> str:
    lines = ["| code | 平台 | 级别 | 规则 | 修法 |", "|---|---|---|---|---|"]
    for code, rule in sorted(RULES.items()):
        lines.append(f"| `{code}` | {rule.scope} | {rule.level} | {rule.title} | {rule.fix} |")
    return "\n".join(lines)

# ---------------------------------------------------------------------------
# 输入输出与 CLI
# ---------------------------------------------------------------------------


FIX_ORDER = ["TXT-007", "TXT-008", "TXT-018", "TXT-019", "TXT-020"]


def apply_fixes(text: str) -> Tuple[str, List[Tuple[str, int]]]:
    """只做「机械可判定、改错也是对的」替换，不碰语义。
    返回 (修复后文本, [(code, 次数), ...])。"""
    fixed: List[Tuple[str, int]] = []
    body = text.replace("\r\n", "\n")

    n = len(re.findall(r"\(\s*图\s*片", body)) + len(re.findall(r"\(\s*视\s*频", body))
    if n:
        body = re.sub(r"\(\s*图\s*片", "（图片", body)
        body = re.sub(r"\(\s*视\s*频", "（视频", body)
        fixed.append(("TXT-007", n))

    n = 0
    for wrong, right in (("ml", "mL"), ("ML", "mL"), ("°C", "℃"), ("°c", "℃")):
        c = body.count(wrong)
        if c:
            body = body.replace(wrong, right)
            n += c
    if n:
        fixed.append(("TXT-008", n))

    n = 0
    for asc, uni in CHEM_FIX:
        pat = re.compile(rf"(?<![A-Za-z]){re.escape(asc)}(?!\d)")
        c = len(pat.findall(body))
        if c:
            body = pat.sub(uni, body)
            n += c
    if n:
        fixed.append(("TXT-018", n))

    def _space(m: re.Match) -> str:
        return f"{m.group(1)} {m.group(2)}"

    body, n1 = re.subn(r"(\d)(mL|mg|kg|mmol|mol|nm|min|sec|℃|L|g|h)(?![A-Za-z])", _space, body)
    if n1:
        fixed.append(("TXT-019", n1))

    n = 0
    for half, full in ((",", "，"), (";", "；"), (":", "：")):
        pat = re.compile(rf"([\u4e00-\u9fff]){half}")
        body, c = pat.subn(rf"\1{full}", body)
        n += c
    body, c = re.subn(r"([\u4e00-\u9fff])\.(?![0-9A-Za-z])", r"\1。", body)
    n += c
    if n:
        fixed.append(("TXT-020", n))

    body = re.sub(r"([\u4e00-\u9fff])[：:]\s+", r"\1：", body)
    body = re.sub(r"（图片[^）\n]{0,80}\)", lambda m: m.group(0)[:-1] + "）", body)
    body = re.sub(r"（\s*图片\s*[：:]\s+", "（图片：", body)
    body = re.sub(r"\n{3,}", "\n\n", body)

    return body, fixed


def read_text(path: str) -> str:
    data = sys.stdin.buffer.read() if path == "-" else open(path, "rb").read()
    for enc in ("utf-8", "utf-8-sig", "gb18030", "latin-1"):
        try:
            return data.decode(enc)
        except UnicodeDecodeError:
            continue
    raise IOError("无法解码文件，请转为 UTF-8")


def infer_platform(path: str, text: str) -> str:
    name = os.path.basename(path).lower()
    if "小红书" in name or "xhs" in name:
        return "xiaohongshu"
    if "公众号" in name or "wechat" in name:
        return "wechat"
    if "视频" in name or "video" in name:
        return "video"
    hits = {
        "xiaohongshu": sum(text.count(k) for k in ["#科普", "标签", "小红书"]),
        "wechat": sum(text.count(k) for k in ["公众号", "（图片", "阅读"]),
        "video": sum(text.count(k) for k in ["BGM", "视频号", "抖音"]),
    }
    best = max(hits, key=hits.get)
    return best if hits[best] > 0 else "wechat"


def cmd_selftest() -> int:
    ok_wechat = """# 鲁米诺反应：让被擦掉的血迹重新发光

哈喽大家好，欢迎来到 本课程的最新一期推文。

本期主题：鲁米诺反应。

### 01 发光溯源

真正发光的是激发态产物，波长 425 nm。

（图片：机理示意图）

### 02 实验实操

步骤：A 液避光静置，B 液沿壁倒入。

注意：戴护目镜与手套，废液单独收集。

成果展示：各组发光对比。

（图片：成果图）

（图片：操作图）

（图片：配液图）

### 03 实验总结

（此处留空，由负责人补充）

好啦，就到这里，期待下次课堂。下次见！

作者：任课教师
原创声明：本文为 {机构}原创内容。
素材说明：部分素材来源于网络，侵权必删；课程课件为团队内部资料，禁止外传、禁止盗用；部分素材/文字由 AI 生成。
活动说明：本分享旨在促进同学们对鲁米诺反应的了解，旨在教育交流；本团队无任何商业联系与商业来往。
"""

    bad_wechat = "# " + "这是一个非常长的标题用来测试字数上限" * 4 + "\n\n" + "最强实验，泪目了！" * 200

    ok_xhs = """# 关灯后，地板为什么亮起蓝光

擦了三遍的地板，为什么关了灯还会亮？那是鲁米诺反应。

第一步碱化去质子，第二步氧化成重氮醌，第三步生成环状过氧化物，第四步脱氮放出激发态，425 nm 蓝光。

你猜它能不能检出被洗过的血迹？评论区说说你的判断～

#科普 #化学 #鲁米诺 #冷知识

作者：任课教师
原创声明：本文为 {机构}原创内容。
素材说明：部分素材来源于网络，侵权必删；课程课件为团队内部资料，禁止外传。
活动说明：旨在教育交流，本团队无任何商业联系与商业来往。
"""

    fmt_bad = """# 测试章节格式

哈喽大家好，本期主题：章节格式。

## 发光溯源
正文一段。
## 02 实验实操
步骤：略。
"""

    bad_xhs = "# 这是一个超过二十个字的小红书标题用来测试长度限制是否生效\n\n" + "正文内容很长。" * 300

    fix_demo = """# 鲁米诺实验H2O2演示
关灯后地板亮了,很震撼。
(图片：实验)
"""
    sched_bad = ok_xhs + """
封面建议：用纯文字海报做封面。
发布排期：当天 20:00 一条，当天 21:00 一条，12:00 一条。
"""
    sched_ok = ok_xhs + """
封面建议：用全黑的教室加一片蓝光斑做封面，不要纯文字海报。
建议发布：19:30
"""

    layout_bad = """# 排版测试

哈喽大家好，本期主题：排版与空行。
## 01 原理
光沿直线传播（图片：光路实拍）。
（图片：装置全景）
正文紧跟。
"""

    cases = [
        ("fix_demo", "wechat", fix_demo, "FAIL", {"TXT-018": True, "TXT-007": True, "TXT-020": True}),
        ("sched_bad", "xiaohongshu", sched_bad, "FAIL",
         {"X-SCHED-001": True, "X-SCHED-002": True, "X-COVER-001": True}),
        ("sched_ok", "xiaohongshu", sched_ok, "PASS",
         {"X-SCHED-001": False, "X-SCHED-002": False, "X-COVER-001": False}),
        ("short_wechat", "wechat", ok_wechat, "FAIL",
         {"W-TITLE-001": False, "W-EXP-001": False, "W-STRUCT-001": False, "W-BODY-001": True,
          "W-FMT-001": False, "W-FMT-002": False, "TXT-025": False, "TXT-026": False}),
        ("layout_bad", "wechat", layout_bad, "FAIL",
         {"TXT-025": True, "TXT-026": True, "W-FMT-002": True}),
        ("fmt_bad", "wechat", fmt_bad, "FAIL",
         {"W-FMT-001": True, "W-FMT-002": True}),
        ("bad_wechat", "wechat", bad_wechat, "FAIL",
         {"W-TITLE-001": True, "W-STRUCT-001": True, "TXT-011": True}),
        ("ok_xhs", "xiaohongshu", ok_xhs, "PASS",
         {"X-TITLE-001": False, "X-TAG-001": False}),
        ("bad_xhs", "xiaohongshu", bad_xhs, "FAIL",
         {"X-TITLE-001": True, "X-BODY-003": True, "X-TAG-001": True}),
    ]

    failures = 0
    for name, platform, text, want_verdict, expect in cases:
        rep = check_text(text, platform, name)
        codes = {i.code for i in rep.issues}
        if rep.verdict != want_verdict:
            failures += 1
            print(f"FAIL  {name}: 期望结论 {want_verdict}，实际 {rep.verdict}")
        for code, should in expect.items():
            if (code in codes) != should:
                failures += 1
                print(f"FAIL  {name}: {code} 期望存在={should}，实际={code in codes}")
        print(f"  {name}: {rep.verdict}  error={rep.count('error')} warn={rep.count('warn')}")

    # --fix 行为断言
    fixed_text, fixed_list = apply_fixes(fix_demo)
    checks = [
        ("H₂O₂", "H₂O₂" in fixed_text),
        ("（图片：", "（图片：实验）" in fixed_text),
        ("5 mL 或 全角逗号", "，" in fixed_text),
        ("无 ASCII H2O2", "H2O2" not in fixed_text),
    ]
    for label, ok in checks:
        if not ok:
            failures += 1
            print(f"FAIL  fix: {label}")
    print(f"  fix: {len(fixed_list)} 类替换 {fixed_list}")

    if failures:
        print(f"\n自测未通过：{failures} 项断言失败")
        return 1
    print(f"\n自测通过：{len(cases)} 个用例，{sum(len(c[4]) + 1 for c in cases)} 条断言")
    return 0


def main(argv: Optional[List[str]] = None) -> int:
    parser = argparse.ArgumentParser(
        prog="check_post.py",
        description="SciPop 社媒发布前自检（公众号 / 小红书 / 视频号 / B站）",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="示例：\n"
               "  python check_post.py --platform wechat --file article.md\n"
               "  python check_post.py --platform xiaohongshu --file notes.md --collection\n"
               "  cat note.txt | python check_post.py --platform xhs --file -\n"
               "  python check_post.py --platform auto --dir ./drafts --json\n",
    )
    parser.add_argument("--platform", "-p", default="wechat",
                        help="wechat / xiaohongshu / video / bilibili / auto（默认 wechat）")
    parser.add_argument("--file", "-f", help="待检查文件；'-' 表示 stdin")
    parser.add_argument("--title", help="直接指定标题（优先于文件内容）")
    parser.add_argument("--body", help="直接指定正文")
    parser.add_argument("--collection", action="store_true",
                        help="按 '## ' 二级标题切成多篇逐篇检查（小红书拆帖场景）")
    parser.add_argument("--dir", help="批量检查目录内所有 .md/.txt")
    parser.add_argument("--json", action="store_true", help="输出机器可读 JSON")
    parser.add_argument("--strict", action="store_true", help="warning 也视为不通过")
    parser.add_argument("--quiet", "-q", action="store_true", help="只输出一行结论")
    parser.add_argument("--suggest-footer", action="store_true", help="额外输出可粘贴的声明块")
    parser.add_argument("--fix", action="store_true",
                        help="输出自动修复版（半角图片括号、mL/℃、化学式下标、中英标点、单位空格）")
    parser.add_argument("--out", metavar="PATH", help="把 --fix 的结果写到指定文件（默认打印到 stdout）")
    parser.add_argument("--report", metavar="PATH", help="把人类可读报告另存为 .md")
    parser.add_argument("--ignore", metavar="CODES",
                        help="忽略指定规则代码，逗号分隔，如 --ignore TXT-024,X-COVER-002")
    parser.add_argument("--list-rules", action="store_true", help="打印全部规则")
    parser.add_argument("--explain", metavar="CODE", help="查看单条规则详情")
    parser.add_argument("--selftest", action="store_true", help="运行内置自测")
    parser.add_argument("--version", action="version", version=f"{TOOL} {VERSION}")

    args = parser.parse_args(argv)

    if args.list_rules:
        print(rules_table())
        return 0

    if args.explain:
        rule = RULES.get(args.explain.upper())
        if not rule:
            print(f"未找到规则 {args.explain}；用 --list-rules 查看全部。", file=sys.stderr)
            return 2
        print(f"{rule.code}  [{rule.scope} / {rule.level}] {rule.title}")
        print(f"说明：{rule.detail}")
        print(f"修法：{rule.fix}")
        return 0

    if args.selftest:
        return cmd_selftest()

    platform = normalize_platform(args.platform)
    if platform is None and args.platform != "auto":
        print(f"未知平台：{args.platform}；可选 {', '.join(PLATFORMS)} 或 auto。", file=sys.stderr)
        return 2

    # ---- 批量目录 ----
    if args.dir:
        if not os.path.isdir(args.dir):
            print(f"目录不存在：{args.dir}", file=sys.stderr)
            return 2
        files = sorted(
            os.path.join(args.dir, f) for f in os.listdir(args.dir)
            if f.lower().endswith((".md", ".txt")) and not f.startswith(".")
        )
        if not files:
            print(f"{args.dir} 中没有 .md/.txt 文件。", file=sys.stderr)
            return 2

        reports: List[Report] = []
        for path in files:
            text = read_text(path)
            p = platform if args.platform != "auto" and platform else infer_platform(path, text)
            reports.append(check_text(text, p, os.path.basename(path)))

        if args.json:
            print(json.dumps([r.to_dict(args.strict) for r in reports], ensure_ascii=False, indent=2))
        else:
            print(fmt_multi(reports, [], args.strict))
            if args.suggest_footer:
                print("\n" + footer_block())
        has_error = any(r.count("error") for r in reports)
        has_warn = any(r.count("warn") for r in reports)
        return 1 if (has_error or (args.strict and has_warn)) else 0

    # ---- 单文件 / stdin ----
    raw, source = "", "<inline>"
    if args.body is not None or args.title is not None:
        raw = f"{args.title or ''}\n\n{args.body or ''}"
    elif args.file:
        try:
            raw = read_text(args.file)
        except (IOError, OSError) as exc:
            print(f"读取失败：{exc}", file=sys.stderr)
            return 2
        source = "stdin" if args.file == "-" else os.path.basename(args.file)
    else:
        parser.print_help()
        return 2

    if args.platform == "auto":
        platform = infer_platform(args.file or "", raw)

    if args.collection:
        reports, extra = check_collection(raw, platform, source)
        total_e = sum(r.count("error") for r in reports) + sum(i.level == "error" for i in extra)
        total_w = sum(r.count("warn") for r in reports) + sum(i.level == "warn" for i in extra)
        if args.json:
            print(json.dumps({
                "tool": TOOL, "version": VERSION, "platform": platform,
                "source": source, "mode": "collection",
                "notes": [r.to_dict(args.strict) for r in reports],
                "collection_issues": [i.to_dict() for i in extra],
                "summary": {"error": total_e, "warn": total_w,
                            "exit_code": 1 if (total_e or (args.strict and total_w)) else 0},
            }, ensure_ascii=False, indent=2))
        else:
            print(fmt_multi(reports, extra, args.strict))
        return 1 if (total_e or (args.strict and total_w)) else 0

    if args.fix:
        fixed_text, fixed_list = apply_fixes(raw)
        if args.out:
            with open(args.out, "w", encoding="utf-8") as fh:
                fh.write(fixed_text)
            print(f"已写入修复稿：{args.out}（{sum(c for _, c in fixed_list)} 处）")
        else:
            sys.stdout.write(fixed_text if fixed_text.endswith("\n") else fixed_text + "\n")
            if fixed_list and not args.quiet:
                detail = "、".join(f"{code}×{c}" for code, c in fixed_list)
                print(f"\n[fix] {detail}", file=sys.stderr)
        return 0

    report = check_text(raw, platform, source, args.title, args.body)

    if args.ignore:
        drop = {c.strip().upper() for c in args.ignore.split(",") if c.strip()}
        report.issues = [i for i in report.issues if i.code not in drop]

    if args.json:
        print(json.dumps(report.to_dict(args.strict), ensure_ascii=False, indent=2))
    elif args.quiet:
        print(f"{report.verdict} {report.count('error')}e/{report.count('warn')}w {source}")
    else:
        text_report = fmt_report(report, args.strict)
        print(text_report)
        if args.report:
            with open(args.report, "w", encoding="utf-8") as fh:
                fh.write(f"```\n{text_report}\n```\n")
            print(f"报告已保存：{args.report}")
        if args.suggest_footer:
            print("\n可直接粘贴的声明块：\n" + footer_block())

    return report.exit_code(args.strict)


if __name__ == "__main__":
    sys.exit(main())

