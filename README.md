# SciPop

### A science lesson, written down properly.
### 把一节科学课，写成值得留下的东西。

**科学类社媒创作 · 把一节课变成公众号长文、小红书笔记和短视频脚本。** From one lesson to a WeChat article, Xiaohongshu notes, image prompts and a Word pack.

A science class already contains a publishable story: a demo that worked, a titration that failed twice, a field trip with bad weather, a journal club argument. It rarely gets published, because the material is a 40-page deck, 60 phone photos and a video nobody has time to cut.

SciPop takes those files and produces a checked publishing pack: one WeChat article, two to four Xiaohongshu notes, image prompts, a schedule, a manifest of where every figure came from, and a report from three rule engines. The engines are plain Python with no dependencies, and all return exit codes, so the same draft always gets the same verdict.

一节科学课里本来就有可以写的东西：成功了的演示、失败了两次的滴定、下雨的野外考察、吵起来的文献讨论。它们很少被写出来，因为手头的材料是 40 页课件、60 张手机照片和一段没人有空剪的视频。

SciPop 用 AI 把这些文件整理成一份可核查的发布包：一篇公众号长文、二到四篇小红书笔记（含图文位与图片清单）、排期、记录每张图出处的素材清单，以及四道规则引擎给出的结论。四个引擎都是纯标准库 Python，都返回退出码，同一份稿子永远得到同一个判定。

**Site · 介绍页：** <https://kettyhu.github.io/SciPop/> — 页面上的版本号、规则条数与命令都取自仓库里的脚本。The page is a static site under `site/`, served by GitHub Pages.

**Two more pages · 另两页：** [EBC 生化社](https://kettyhu.github.io/SciPop/ebc/) · [ANSAPRA](https://kettyhu.github.io/ANSAPRA/). The three pages link to each other: the club publishes, SciPop runs the pipeline, ANSAPRA handles paper reading.

```
courseware ─┐
photos     ─┼─► media + manifest ─► draft ─► compliance gate ─► tone gate ─► reference gate ─► pack.docx
video      ─┘                                    79 rules         24 rules        citation check
```

**Contents · 目录**

- [Who this is for · 适用对象](#who-this-is-for--适用对象)
- [What one run gives you · 一次运行得到什么](#what-one-run-gives-you--一次运行得到什么)
- [Two ways to run it · 两种用法](#two-ways-to-run-it--两种用法)
- [The gates · 门禁](#the-gates--门禁)
- [Any science subject · 适用于所有科学学科](#any-science-subject--适用于所有科学学科)
- [How it differs · 与同类项目的差别](#how-it-differs--与同类项目的差别)
- [What it refuses to do · 它拒绝做的事](#what-it-refuses-to-do--它拒绝做的事)
- [Repository map · 仓库结构](#repository-map--仓库结构)
- [Quickstart · 快速开始](#quickstart--快速开始)
- [Releases and updates · 发布与更新](#releases-and-updates--发布与更新)
- [AI-generated, and reviewed · AI 生成与人工复核](#ai-generated-and-reviewed--ai-生成与人工复核)
- [Disclaimer · 免责声明](#disclaimer--免责声明)
- [Credit and license · 来源与授权](#credit-and-license--来源与授权)

---

## Who this is for · 适用对象

Any teacher, teaching assistant, club officer or student who has to turn a real class into something readable. The inputs are the ones people actually have:

| Input · 输入 | What it can be · 形式 | What SciPop does with it · 处理方式 |
|---|---|---|
| Courseware · 课件 | PDF or PPTX, 10 to 80 pages | pulls one figure per page, keeps the page ID, drafts the theory section from the deck |
| Photos · 照片 | phone photos, mixed orientation | fixes EXIF rotation, drops near-duplicates, sorts into theory / procedure / result / candid |
| Video · 录像 | a lab clip or a classroom recording | samples frames as stills, references the video by filename, never embeds it |
| Written records · 文字记录 | meeting notes, teaching-research minutes, transcripts | condenses into what we did, what went wrong, what we changed |
| Older posts · 旧稿 | past articles | used as a style reference, numbers never copied without a source |

The meeting-notes row is the one people underrate. A department that meets every Thursday and keeps no minutes ends up with nothing to show at the end of term. One page of "we tried this, it failed because of that, next time we change this" is the cheapest institutional memory a science department can keep.

表格里最容易被忽略的是「文字记录」。每周四开教研会、却从不留纪要的科组，学期末拿不出任何可查的东西。一页「我们试了什么、因为什么失败、下次改什么」，是最便宜的一份科组记忆。

---

## What one run gives you · 一次运行得到什么

One Word file, not a chat log:

| # | Section · 部分 | Contents · 内容 |
|---|---|---|
| 1 | WeChat article · 公众号长文 | title options under 64 characters, abstract, five-part body with inline `（图片：…）` slots, image-slot table, author line, declaration block, publishing checklist |
| 2 | Xiaohongshu pack · 小红书笔记包 | 2–4 standalone notes: recommended title plus 8 style variants under 20 characters, body 200–800 characters, cover direction, image order, 3–6 topic tags, author and declarations |
| 3 | Image list · 图片清单 | for each cover and key figure: how to shoot it for real first, then a capture/diagram fallback; an AI prompt only as the last resort, with the model named in the caption |
| 4 | Schedule · 排期 | date, platform, piece, time, note. One piece a day, not everything on the same evening |
| 5 | Gate report · 门禁报告 | compliance, tone and image-provenance verdicts, with rule codes, evidence and suggested fixes |
| 6 | Manifest · 素材清单 | every embedded figure traced to its source ID and origin (`course` / `photo` / `video_frame` / `screenshot` / `diagram` / `ai`): `p001-1`, `ph-02`, `vd-01f1` |

The manifest is the part that matters three months later. When someone asks where a diagram came from, the answer is a page number in a deck, not a guess.

三个月后真正有用的是素材清单。有人问某张图哪来的，答案是课件第几页，而不是「大概是我拍的」。

Two smaller outputs exist for people who do not want the whole pack: `build_article_docx.py` produces a single article with embedded figures and numbered captions, and a plain Markdown draft works if you only need text.

Both builders place real files, they do not draw anything. Each `（图片：图注｜@p001-1）` becomes the actual image, centred at the column width, with a caption numbered `图 1｜…` underneath, so the Word article is ready to paste into an editor with figures already in position. A slot whose id has no file behind it is either a hard failure (`--require-media`) or a grey placeholder listed in the appendix.

两个构建器只摆真实文件，不画图。稿子里的 `（图片：图注｜@p001-1）` 会被替换成真正那张图，居中、限制在栏宽、下面自动编号 `图 1｜…`，导进编辑器就是图文排好版的样子。id 查不到文件时，要么直接失败（`--require-media`），要么留灰色占位并在附录里列出来。

---

## Two ways to run it · 两种用法

### A. As an AI skill · 作为 AI 技能

The skill ships as a release asset. Every version hands you a folder that is already the right shape.

```text
1. Open Releases and download scipop-skill-v<version>.zip
2. Unzip: one folder, scipop/, containing SKILL.md and everything it needs
3. Drop that folder into your agent's skills directory, restart the agent
```

| Runtime · 运行环境 | Folder location · 放置位置 |
|---|---|
| Doubao / 豆包 office mode | `<User Data>\.doubao\agent_mode\workspace\.user_skills\scipop` |
| Claude Code | `~/.claude/skills/scipop` |
| Any runtime that reads `SKILL.md` folders | its own `skills/` directory |

Then talk normally: 「这是这节课的课件和照片，出一份公众号＋小红书的发布包」. The skill also triggers on 教研会议记录, 出推文, 拆小红书, 过一下规范, 去 AI 味.

之后直接说人话就行：「这份教研纪要整理成记录」「这篇稿子过一下规范」「看看像不像 AI 写的」。技能由课件、课堂记录、会议纪要、「出推文」「拆小红书」这类词触发。

### B. As a command line tool · 作为命令行工具

No install, no API key, no pip. Python 3.9 or newer.

```bash
git clone https://github.com/KettyHu/SciPop.git
cd SciPop

python cli/scipop.py doctor      # is everything in place
python cli/scipop.py demo        # lint a bundled sample, no files needed
python cli/scipop.py selftest    # both linters test themselves
```

Seven steps, one entry point:

```bash
# 1. extract media from the courseware, photos and video
python cli/scipop.py media --course slides.pdf --course slides.pptx \
  --photos ./class-photos --video ./lab-clip.mp4 --out ./media

# 2. draft the pack against skill/scipop/assets/pack-template.md

# 3. compliance gate, 79 rules
python cli/scipop.py lint -p wechat -f article.md
python cli/scipop.py lint -p xhs -f notes.md --collection

# 4. tone gate, 24 rules
python cli/scipop.py tone -p wechat -f article.md
python cli/scipop.py tone -p xhs --dir ./notes

# 5. build the Word pack, refusing to skip missing figures
python cli/scipop.py pack -f pack.md -o pack-week12.docx \
  --author "李老师" --manifest media/media_manifest.json --require-media

# 6. or just one article
python cli/scipop.py article -f article.md -o article.docx

# 7. hand the pictures over at original bytes (dragging files, not copying out of Word)
python cli/scipop.py exportimg -d pack-week12.docx -o 配图-原图
```

Flags after the verb are forwarded to the underlying script, so `python cli/scipop.py lint --help` prints the linter's full contract. Exit codes are the same everywhere: `0` clean, `1` warnings, `2` errors.

子命令把剩余参数原样转给底层脚本，所以 `lint --help` 看到的就是检查器自己的参数表。退出码统一：`0` 通过、`1` 有 warn、`2` 有 error。

---

## The gates · 门禁

All three are standard library only, deterministic, and callable from CI or a shell script.

**Gate 1: compliance** (`check_post.py`, 79 rules). Groups: `TXT` 26, `W` 24, `X` 21, `V` 4, `COL` 4. It checks title and body length red lines, declaration blocks, author identity, image-slot density, chemical subscripts and unit spacing, punctuation pairing, schedule collisions, duplicate tags, and the editing limits of the target format. Since 1.3.1 the WeChat article has no abstract block, no student name may appear anywhere (the byline carries a role only), and every section heading starts with `01`/`02`/`03` with a blank line before and after it (`W-FMT-001` error, `W-FMT-002` warn). Since 1.4.0 a WeChat body below 2,000 characters (notes, declarations and tags excluded) is an error (`W-BODY-001`), each image note occupies its own line with blank lines around it (`TXT-025` error, `TXT-026` warn), and the opening of each batch has to rotate between a question, a direct question, a conclusion first, and a scene detail (`COL-004`). `--fix` repairs mechanical problems only (subscripts, `mL`, punctuation, image brackets). `--report` writes a readable file. `--ignore CODE` suppresses one rule, and the reason belongs in the pack.

**Gate 2: tone** (`check_tone.py`, 24 rules, `T-001` to `T-024`). It diagnoses and never rewrites. It flags template openers, abstract nouns standing in for content, fake depth, forced uplift, decorative metaphor, paragraphs that all have the same length, drafts with no factual anchor, and — since 1.3.2 — pseudo-poetic zero-information lines such as "just put it right here" or "one lesson tells you" (`T-021`). Since 1.3.3 it reads emoji both ways: a pile-up is a finding (`T-020`), and a Xiaohongshu body of 100+ characters with none at all gets an advisory nudge (`T-022`) — emoji are supposed to be used, not banned and not sprinkled. Since 1.3.6 a single exclamation mark, a wave dash, a particle and a kaomoji are normal writing, and hard negation aimed at the reader is softened — while safety sentences stay firm (`T-024`). Colloquial voice is written in at generation time; the finished draft is only trimmed. The 0–100 human score is advisory and no longer a release gate.

**门禁一：合规**（`check_post.py`，79 条）。分组为 `TXT` 26、`W` 24、`X` 21、`V` 4、`COL` 4，管标题与正文字数红线、声明块、作者身份、图片位密度、化学式下标与单位空格、标点配对、排期撞车、标签重复、目标格式的编辑上限。1.3.1 起公众号不再写摘要、稿件里不出现任何学生姓名（署名只留身份）、每章小标题以 `01`/`02`/`03` 开头、标题前后各空一行（`W-FMT-001` error、`W-FMT-002` warn）。1.4.0 起公众号正文不足 2000 字（不含图注、声明、标签）直接 error（`W-BODY-001`），每条图注独占一行、上下各空一行（`TXT-025` error、`TXT-026` warn），一批笔记的开场要在设问／提问／开门见山／现场细节之间轮换（`COL-004`）。`--fix` 只修机械错误，`--report` 出人读的报告，`--ignore CODE` 定点忽略一条并在报告里写理由。

**门禁二：人感**（`check_tone.py`，24 条，`T-001`…`T-024`）。只诊断，不改写。它抓模板开场、拿抽象大词充内容、假深刻、强行升华、装饰性比喻、段落长度过于均匀、通篇没有事实锚点，以及 1.3.2 新增的伪诗意空镜句（「就直接放在这里」「一节课告诉你」，`T-021`）。1.3.3 起 emoji 双向管：堆砌算问题（`T-020`），小红书正文 100 字以上一个都没有则给提示（`T-022`）——emoji 要善用，不是禁用，也不是撒满。1.3.6 起单个感叹号、波浪线、语气词、颜文字都算正常写法，冲读者连下「别／不要」则提示改柔和，安全句照旧写硬（`T-024`）。口语化在生成时就写好，成稿只做减法；人感分只作参考，不再作为发布门槛。老师真会用的设问句不算模板。

**Gate 3: references** (`check_references.py`; workbook by `build_reference_excel.py`). For drafts carrying scientific claims, it checks that every in-text `[R#]` resolves to a reference row, each row has paper, source link, original matching sentence and social-media claim, and no `unverified` / `conflict` row ships unresolved. Literature comes from a real PubMed MCP search or a first-hand courseware / textbook source; titles, links, identifiers and quotes are never fabricated. The pack ships a `reference-{topic}.xlsx`, and the author must reopen each source link and match it against the draft word by word before ticking originality.

**门禁三：文献**（`check_references.py`；对照表由 `build_reference_excel.py` 生成）。含科学主张的稿件，正文 `[R#]` 都能解析到清单行；每行有论文、原文链接、原文相符句与社媒语句；`unverified` / `conflict` 未处置不能发布。文献必须来自真实 PubMed 检索或一手课件 / 教材来源，标题、链接、标识符、引文一律不得编造。随包交 `reference-{主题}.xlsx`；发布前作者逐条点开链接，与稿件逐字核对一致，再勾原创声明。

**Gate 4: images** (`check_media.py`, 7 rules, `MED-001`…`MED-007`). Published images are real photos, courseware captures, video frames or own diagrams; an AI-generated image is an exception that must carry the model name in its caption ("AI 生成：<model>") and in the manifest's `ai_model`. `--no-ai` forbids AI images outright, `--backfill` fills `origin` on older manifests. The checker reads only the manifest, never the pixels.

**门禁四：图片**（`check_media.py`，7 条，`MED-001`…`MED-007`）。发布用图只收课堂实拍、课件/教材截图、视频帧、自绘示意；AI 生成图是例外，必须同时满足图注写「AI 生成：{模型名}」、manifest 里 `ai_model` 写同一个模型，且不拿它当封面。`--no-ai` 严格模式直接禁 AI 图，`--backfill` 给旧清单按 `kind` 补 `origin`。检查器只读清单，不碰图片本身。

**Not a gate, but the step everyone gets wrong: delivery.** A DOCX keeps the picture at its original bytes — the builder only sets the display width. Copying the picture out of Word and pasting it into an editor puts a screen-resolution bitmap on the clipboard (a 12 cm figure arrives at roughly 454 px), which is why sharp source images still look blurred after publishing. `export_docx_images.py` writes every picture back out at its original bytes, in body order, with a manifest of pixels, display width and effective DPI; `--min-dpi` (default 150) exits 2 when a picture cannot hold up at the size it is shown.

**交付这一步最容易做错**：DOCX 里存的是原图字节，构建时只改显示宽度；从 Word 复制图片粘贴出去，剪贴板给的是屏幕分辨率位图（12 cm 图约 454 px），所以源图再清，发出来也糊。`export_docx_images.py` 把成稿里的图按正文顺序原字节导出（`配图-原图/01.jpg`…）并给出像素／显示宽度／有效 dpi，`--min-dpi`（默认 150）不达标返回 2。发布时拖文件，别复制。


A run on a real draft looks like this:

```text
合规 · wechat · article.md
2297 字 / 6 段 / 图片位 9 / 声明 3 类
结论 PASS（error 0 / warn 2 / info 1）

人感 · wechat · article.md
人感分 96/100 · 模板句密度 0.4/100 字
结论 WARN（T-015 全篇无第一人称）
```

Order matters. Tone rewriting runs after compliance, because rewriting for style is exactly where declarations, author lines and image slots disappear. The linters run again on the rewritten text. The pack builder refuses to embed a figure whose ID is not in the manifest.

One thing the tone gate is not: a claim that the text was written without a model. It exists so a reader can get through the paragraph without tripping over stock phrasing, four-item lists and a closing uplift. Every draft in this repository is still AI-drafted and labelled that way further down.

顺序是有原因的。去 AI 味放在合规之后，因为「为了不像模板」而改写时，最先丢的往往是声明、作者身份和图片位。改写完再跑一遍门禁。打包时，manifest 里查不到的图直接报错，而不是留一个空位。

顺带说清一件容易被误读的事：这条门禁不是为了证明「不是 AI 写的」，它只为可读性——把套话、堆叠的破折号、每段一样长这些读着累的东西拿掉。本仓库的稿子仍然由 AI 起草，并且在下文明确标注。

---

## Any science subject · 适用于所有科学学科

The structure comes from the shape of a class, not from biology. Rules were written against courseware, photos, procedures and conclusions, so a physics error analysis and a field survey go through the same 75 checks as a titration.

| Subject · 学科 | Example input · 示例输入 | Works because · 为什么能跑 |
|---|---|---|
| Biology · 生物 | dissection photos, microscopy, genetics slides | procedure and result are separate slots, so a failed stain is still publishable |
| Chemistry · 化学 | titration curves, synthesis, safety briefing | subscript and unit rules are in the checker, not in a prompt |
| Physics · 物理 | error analysis, circuit builds, measurement labs | conclusions are allowed to be a table, not a narrative |
| Earth science · 地理 | field surveys, weather logs, rock samples | photos sorted by location instead of by step |
| Astronomy · 天文 | observation nights, long exposures | long-exposure images keep their own caption block |
| Engineering and STEM clubs · 工程与科创 | builds, prototypes, competition logs | meeting-notes block fits design reviews |

Validated across biology, chemistry, physics, earth science and STEM club material. A class with no wet lab still passes: the rules never ask for a bench, a reagent or a hypothesis.

已验证的输入包括生物、化学、物理、地理与科创社团的课程材料。没有湿实验的课同样能过：规则从不要求实验台、试剂或假设，只要求「这节课发生了什么」写得清楚。

---

## How it differs · 与同类项目的差别

Around Chinese social platforms, open-source work mostly falls into three families. Each was checked on GitHub on 2026-11-28.

| Family · 类型 | Projects · 代表项目 | Good at · 擅长 | Leaves to you · 留给你的 |
|---|---|---|---|
| One-prompt generators · 一句话生成 | `HisMax/RedInk` (≈5.7k stars), `whotto/Video_note_generator` (≈1.8k) | speed, image polish | whether the science is right, declarations, teacher voice, archives |
| Document converters · 文档转换 | `hugohe3/ppt-master` (≈80k) | layout fidelity, native shapes | it makes slides, not platform copy |
| Skill collections · 技能合集 | `agency-agents`, `awesome-agent-skills`, `baoyu-skills` | breadth | no vertical owned end to end |

SciPop sits somewhere else, and no project was found already there:

1. The unit of work is one class, with page IDs for figures and an experiment summary that stays blank until the person who ran it fills it in.
2. Compliance and tone are two separate engines with stable codes and exit codes, so a reviewer can argue with rule `W-AUTH-001` instead of arguing about taste.
3. The output is a multi-section Word file plus a provenance manifest, which a department can archive or hand to an editor.
4. The same engine ships twice: a CLI, and a versioned skill release for teachers who only talk to an agent.
5. There is no growth layer. No ranking advice, no engagement patterns, nothing about how a feed decides what to show.

SciPop 站在另一个位置：以「一节课」为单位，图片带页号，实验总结留给真正上课的人；合规与人感是两套独立引擎，各有稳定 code 与退出码，审稿时能指着 `W-AUTH-001` 讨论而不是凭感觉；产物是多章节 Word 加素材出处清单，科组可以归档、可以交给编辑；同一套引擎以 CLI 和按版本发布的技能两种形态分发；没有增长层，不写排序、不写互动套路。

Honest limits, since a comparison table usually hides them:

- SciPop does not generate images. It writes prompts and places real photos. If you want illustrated posts, RedInk-style tools are better at that. If you do make a cover somewhere else, drop the file into `media/` and give it an id; the builder embeds it like a classroom photo.
- It does not publish. Posting stays a manual action in your own account.
- It says nothing about reach, and that is a policy, not an oversight.
- The rule set is tuned for Chinese-language education content. Other languages run through the structure, without the platform-specific checks.

对照表通常会把短板藏起来，这里直接写出来：它不生成图片，只写提示词、放真实照片；它不发布，发布永远是在你自己的账号里手动完成；它对「有多少人会看到」没有任何说法，这是政策，不是疏漏；规则按中文教育内容调过，其他语言能走结构，但不含各平台特有检查。

Star counts were observed on 2026-11-28 and will drift. They describe scale, not quality.

---

## What it refuses to do · 它拒绝做的事

These are enforced in code, not listed as values:

1. Invent facts. Concentrations, temperatures, yields, success rates and quotations come from the courseware or from the teacher. A missing number is written as a gap.
2. Write the lab summary. The `实验总结` block ships empty with a placeholder. The model did not run the experiment.
3. Strip compliance furniture. Greetings, declarations, author lines, image slots, tags and schedule rows survive every rewrite pass.
4. Add distribution advice. Any wording about ranking or promotion fails `tools/policy_check.py`.
5. Degrade quietly. A missing figure, a missing manifest entry or a missing dependency stops the build with a message.

第 2 条最容易被误读成「AI 偷懒」。它不是：一段被模型编出来的实验结论，会跟着这篇稿子被存档、被引用、被下一届学生当成事实。留空是唯一诚实的做法。

---

## Repository map · 仓库结构

```text
SciPop/
├── cli/scipop.py              # one entry point for six steps
├── skill/scipop/              # the release zip is exactly this folder
│   ├── SKILL.md               # triggers, structure rules, workflow
│   ├── references/            # 10 documents: platforms, compliance, tone, media, prompts
│   ├── scripts/               # 5 scripts: 2 linters, 3 builders
│   ├── assets/pack-template.md
│   └── agents/                # agent manifests
├── docs/
│   ├── quickstart.md          # clone to first pack in ten minutes
│   ├── pipeline.md            # what each stage promises and how it fails
│   └── comparison.md          # the longer version of the table above
├── site/                      # the landing page served at kettyhu.github.io/SciPop
├── examples/demo-lesson/      # a sample article with expected verdicts
├── tools/
│   ├── package_skill.py       # builds the release zip
│   └── policy_check.py        # skill shape and wording guard
├── .github/workflows/         # ci.yml, release.yml
├── VERSION
├── CHANGELOG.md
├── DISCLAIMER.md
└── README.md
```

---

## Quickstart · 快速开始

```bash
git clone https://github.com/KettyHu/SciPop.git && cd SciPop
python cli/scipop.py doctor
python cli/scipop.py demo
```

`doctor` reports the skill folder, the seven scripts and optional imports. `demo` runs the compliance and tone gates on a bundled sample. Then `docs/quickstart.md` walks through the first full pack.

`doctor` 检查技能目录、七个脚本和可选依赖；`demo` 用内置样稿跑合规与人感两道门禁；之后按 `docs/quickstart.md` 走第一份完整发布包。

---

## Releases and updates · 发布与更新

- `VERSION` holds the only version number. `CHANGELOG.md` records every change in Chinese and English; the bump-by-magnitude rule and per-change steps live in [docs/versioning.md](docs/versioning.md).
- A `vX.Y.Z` tag triggers `release.yml`, which rebuilds `scipop-skill-vX.Y.Z.zip` from `skill/scipop/` and attaches it to the release, so a download matches the tagged source.
- Commit messages follow `type(scope): 中文摘要 / English summary`, with a body listing what changed and which files moved.
- Before tagging, the maintainer runs `selftest`, `policy_check` and `package_skill --check`.

版本号只写在 `VERSION`，双语改动记录在 `CHANGELOG.md`；按改动幅度升 MAJOR / MINOR / PATCH，规则与每次必做步骤见 [docs/versioning.md](docs/versioning.md)。打 `vX.Y.Z` 标签会触发 `release.yml` 重建 `scipop-skill-vX.Y.Z.zip` 并挂到 release，保证下载包与标签源码一致；commit 用「类型(scope): 中文 / English」，正文写清改了哪些文件；维护者打标签前先跑三套检查。

---

## AI-generated, and reviewed · AI 生成与人工复核

This README was written by an AI assistant (Doubao) from the maintainer's requirements and the repository's actual files, then read and corrected by the maintainer. The same applies to `DISCLAIMER.md`, `docs/`, `CHANGELOG.md` and the release notes, and to most of `cli/`, `tools/`, the workflows and the skill package: drafted with an AI assistant, then run, tested and fixed by hand.

Rule texts were rewritten from an internal editorial guideline that predates this repository. Claims about other projects come from their public repositories as observed on the dates above. Anything that could not be checked against the scripts or those sources was left out rather than filled in.

The tone gate deserves one sentence of its own, because it is easy to read backwards. It is there to keep the output readable, not to make it look like it was written without a model: it removes stock phrasing, stacked dashes and paragraphs that all run the same length. Every draft produced here is still AI-drafted, and this repository says so.

这份 README 由 AI 助手（豆包）依据维护者提出的需求和仓库真实文件写成，再由维护者逐段核对修改。`DISCLAIMER.md`、`docs/`、`CHANGELOG.md`、发布说明，以及 `cli/`、`tools/`、工作流和技能包的大部分内容同样如此：AI 起草，人工运行、测试、修正。规则文本改自维护者早于本仓库存在的内部编辑规范；关于其他项目的数据来自其公开仓库在上文标注日期的观测。凡是无法用脚本或来源核实的说法，一律不写。

「去 AI 味」这条门禁要单独说明一句：它只负责可读性，删的是套话、堆叠的破折号和长度一律的段落，不代表内容不是 AI 写的。这里产出的稿子仍然由 AI 起草，本仓库从头到尾都这么标注。

---

## Disclaimer · 免责声明

SciPop is independent and unofficial. It has no affiliation with, and no authorisation, sponsorship or endorsement from, Tencent or WeChat, Xiaohongshu, ByteDance or Douyin, Bilibili, Weibo, Zhihu, any school, club, competition body or standards organisation. Platform names appear only to describe what an output is for. All trademarks belong to their owners.

The project never logs in to a platform, never holds credentials, never calls a publishing API, never scrapes and never reads platform analytics. Anything published with SciPop is the user's own content, and the user is responsible for accuracy, image consent, privacy, copyright and for following the rules of whatever platform they use.

Full text: [DISCLAIMER.md](DISCLAIMER.md).

SciPop 是独立的非官方项目，与腾讯／微信公众号、小红书、字节跳动／抖音、哔哩哔哩、微博、知乎，以及任何学校、社团、竞赛组织或标准机构均无隶属、授权、赞助或背书关系；出现平台名称只为说明产物用途，商标归各自权利人。项目不登录平台、不保存凭据、不调用发布接口、不抓取页面、不读取平台数据。发布内容属于用户自己的内容，真实性、肖像同意、隐私、著作权与平台规则由发布者负责。完整声明见 [DISCLAIMER.md](DISCLAIMER.md)。

---

## Credit and license · 来源与授权

SciPop grew out of the publishing standard of a high-school biochemistry club, EBC · EcoBioChem Alliance at Guangzhou Foreign Language School AP&AL, written by KettyHu in late 2025 and used for a year of weekly posts. The public edition generalises it: no school name in the runtime, institutional strings are `{机构}` placeholders, examples cover several subjects.

Code (`cli/`, `tools/`, `skill/scipop/scripts/`, workflows) is MIT. Text and rules (`skill/scipop/references/`, `assets/`, `docs/`, prose) are CC BY 4.0 with attribution. Details in [LICENSE](LICENSE).

项目源自广州外国语学校 AP&AL 的 EBC 生化社（EcoBioChem Alliance）内部发布规范（KettyHu，2025 年末起用于每周更新一年）。公开版做了通用化：运行时不带校名，机构名用 `{机构}` 占位，示例覆盖多个学科。代码 MIT，文本与规则 CC BY 4.0，注明出处即可复用，细则见 [LICENSE](LICENSE)。
