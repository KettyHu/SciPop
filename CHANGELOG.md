# Changelog

Every version ships with a release asset (`scipop-skill-v<version>.zip`). Entries are bilingual so both audiences can read the history. Bump magnitude and per-change steps are defined in `docs/versioning.md`.

## [Unreleased]

## [3.0.0] — 2026-12-31

### Removed · 移除

- **The de-AI-tone module is gone.** `references/human-signal.md` and `scripts/check_tone.py` (24 rules, `T-001`…`T-024`, and the advisory human score) are deleted, together with the `tone` verb in `cli/scipop.py`; `selftest` and `demo` no longer run it. In `SKILL.md` the 「去 AI 味」 chapter, its hard-constraint row, generation step 6 and every `check_tone.py` / `human-signal.md` reference are removed (later steps renumbered); the checklists, `content-pack.md`, `prompts.md`, `wechat.md`, `xiaohongshu.md`, `science-track.md`, `literature-track.md`, `pack-template.md`, both `agents/*.yaml` and `check_references.py` drop their tone items too. What remains are three machine gates: compliance `check_post.py` (78 rules), image provenance `check_media.py` (7 rules) and references `check_references.py`.
  **删掉「去 AI 味」整块。** 删除 `references/human-signal.md` 与 `scripts/check_tone.py`（24 条规则 `T-001`…`T-024` 与参考用的人感分），`cli/scipop.py` 去掉 `tone` 动词，`selftest` 与 `demo` 不再跑它；`SKILL.md` 移除「去 AI 味」章节、硬约束那一行、生成流程第 6 步以及所有 `check_tone.py` / `human-signal.md` 引用（后续步骤重新编号），检查表、`content-pack.md`、`prompts.md`、`wechat.md`、`xiaohongshu.md`、`science-track.md`、`literature-track.md`、`pack-template.md`、两个 `agents/*.yaml` 与 `check_references.py` 的语气条目一并删除。留下三道机器门禁：合规 `check_post.py`（78 条）、图片出处 `check_media.py`（7 条）、文献 `check_references.py`。
- **Public copy follows the gate set.** `README.md` (both languages), `site/index.html`, `site/ebc/index.html`, `site/guide/index.html`, `docs/pipeline.md`, `docs/quickstart.md`, `docs/comparison.md`, `docs/versioning.md`, `DISCLAIMER.md` and `examples/demo-lesson/` now describe three checks instead of four: the tone gate cards, steps and command examples are gone, the gate counts read 78 compliance and 7 image-provenance rules, `docs/pipeline.md` is renumbered to nine stages, and `tools/policy_check.py` / `tools/package_skill.py` no longer require the deleted files. While touching these lines, the leftover pre-2.1 wording (2–4 notes, 200–800 characters, "recommended title") was aligned to 3–5 notes and writing close to the 1,000-character ceiling, and the stale 1.4.1 version strings were corrected to 3.0.0.
  **面向读者的文案跟着门禁走。** `README.md`（中英）、`site/index.html`、`site/ebc/index.html`、`site/guide/index.html`、`docs/pipeline.md`、`docs/quickstart.md`、`docs/comparison.md`、`docs/versioning.md`、`DISCLAIMER.md` 与 `examples/demo-lesson/` 都从四类检查改为三类：语气门禁卡片、步骤与命令行示例删掉，门禁数字写为合规 78 条、图片出处 7 条，`docs/pipeline.md` 重新编号为九个阶段，`tools/policy_check.py` 与 `tools/package_skill.py` 不再要求已删文件。顺手把残留的 2.1 之前口径（2–4 条、200–800 字、「推荐标题」）统一为 3–5 条、贴近 1000 字上限，并把过期的 1.4.1 版本串改为 3.0.0。
- MAJOR-level release: a script and a rule family are removed and the CLI loses a verb; compliance stays at 78 rules and image provenance at 7. `scipop-update`'s `check_sync.py` (v1.2) drops `check_tone.py` from its linters and gate words so mirror and public audits cover the two remaining rule counts.
  MAJOR 级发布：删了一个脚本和一族规则，CLI 少了一个动词；合规仍 78 条、图片出处 7 条。`scipop-update` 的 `check_sync.py`（v1.2）从检查器清单与门禁词里去掉 `check_tone.py`，镜像与公开文案审计只看剩下的两个规则数。


## [2.1.2] — 2026-12-21

### Fixed · 修复

- **The EBC landing page quoted the retired 79-rule gate.** `site/ebc/index.html` still said "79 条合规" after rule `X-CTA-001` was retired in 2.0.0; it now reads 78, matching `check_post.py` and `site/index.html`. `check_sync.py` reports all stages clean. Docs only — no rule, script or behaviour changed.
  **EBC 落地页还在用已退役的 79 条。** 2.0.0 退役 `X-CTA-001` 后，`site/ebc/index.html` 仍写「79 条合规」，现改为 78 条，与 `check_post.py`、`site/index.html` 对齐；`check_sync.py` 全部通过。纯文档修正，规则、脚本与行为均未变。


## [2.1.1] — 2026-12-21

### Fixed · 修复

- **CI and release are green again.** The README sentence that *explains* the banned-term policy used one of the banned terms verbatim, and `tools/policy_check.py` matches plain substrings, so the `Repository policy` step failed on every push after the README rewrite — `ci` stayed red from `d6a4f89` through `bc7d3e9`, and `release` failed twice (v2.0.0, v2.1.0), which is why no release asset zip was produced by the workflow. The sentence is reworded so the rule can be stated without tripping it; the checker itself is unchanged.
  **CI 与 release 重新变绿。** README 里那句解释禁用词政策的话，自己把禁用词表里的原词写了出来，而 `tools/policy_check.py` 是纯子串匹配，于是 README 重写之后每次 push 的 `Repository policy` 步骤都失败：`ci` 从 `d6a4f89` 一路红到 `bc7d3e9`，`release` 也失败两次（v2.0.0、v2.1.0），工作流因此始终没有产出 Release 的资产 zip。本次只改措辞、不改检查器逻辑。
- PATCH-level release: no rule count change (78), no behavioural change to any linter.
  PATCH 级发布：规则数不变（78 条），任何检查器行为未变。


## [2.1.0] — 2026-12-21

### Changed · 调整

- **Xiaohongshu length is no longer a fixed 200–800 window.** A topic splits into 3–5 posts (fewer when there is less to say, without padding out the count); before drafting, ask the author how much there is to say, then write close to the platform ceiling of 1000 characters. `X-BODY-001` drops to info with a 150-character floor, `X-BODY-002` becomes an info notice at 950 ("close to the ceiling"), and `X-BODY-003` stays an error at 1000. Rule count unchanged at 78.
  **小红书篇幅不再写死。** 一个选题拆 3–5 篇（素材少就少发，不硬凑数）；动笔前先问作者这篇能讲多少，再贴近平台 1000 字上限写。`X-BODY-001` 降为 info（下限 150 字）、`X-BODY-002` 改为 950 字的「贴近上限」提示（info），`X-BODY-003` 仍是 1000 字 error。规则总数不变，78 条。


## [2.0.0] — 2026-12-21

### Removed · 移除

- **Title "why this one" reasons and comment prompting are gone from Xiaohongshu packages.** The eight-style title table now ends the moment the eighth title lands: no 「我最推荐：…」, no three-to-four reasons (timing / suspense / scene / search term), no "safer alternative" appendage. Post bodies end on a plain sentence instead of a low-cost call to action, so nothing reads 「评论区说说」「你猜」. Rule `X-CTA-001` (「缺互动引导」) is retired — a body is no longer penalised for ending quietly — which takes the compliance gate from 79 rules to 78 (TXT 26 / W 24 / X 20 / V 4 / COL 4).
  **标题推荐理由和评论区互动提示不再出现。** 八风格标题表给完就收：不写「我最推荐：…」，不写三四条理由（时间节点／悬念／场景感／搜索词），也不加「更稳的备选」。笔记正文正常收尾，不写低成本互动，不出现「评论区说说」「你猜」。规则 `X-CTA-001`（缺互动引导）退役，合规门禁由 79 条降为 78 条（TXT 26 / W 24 / X 20 / V 4 / COL 4）。
- Removed the `推荐理由` block from `assets/pack-template.md` and the phrase from every package checklist, so the DOCX a member receives has nowhere to put it either.
  同步删掉 `assets/pack-template.md` 的「推荐理由」区块与各清单里的对应措辞，交付的 DOCX 里也没有可填的位置。


- （无） · none

## [1.5.0] — 2026-12-20

### Fixed · 修复

- **Sharp courseware pages come from the deck, not from the PDF.** When a deck ships its own fonts (`ppt/fonts/*.fntdata` — an EOT wrapper whose header is `file length − FontDataSize` bytes long), strip that header, install the payloads for the current user, and let local PowerPoint export the slides at `4000×2250`: measured against the design PNGs the mean channel difference is 1.2–1.9/255, with no white bands and no substituted typefaces. Without the fonts both routes break — the PDF export paints soft-masked white shapes as solid bars, and PowerPoint silently swaps the typeface.
  **清晰版要从课件本体导，不要从 PDF 抠。** 课件自带字体时（`ppt/fonts/*.fntdata` 是 EOT 外壳，头部长度 = 文件长 − `FontDataSize`），去掉头部装进当前用户，再用本机 PowerPoint 导 `4000×2250`：与设计稿实测平均色差 1.2–1.9/255，无白带、无换字。缺字体时两条路都会坏——PDF 导出把软遮罩白形状拍成实心白块，PowerPoint 导出悄悄换字体。
- **The pictures were soft at the source, not in Word.** A 30-page deck produced eight `1600×900` slide figures — about 80 dpi once rendered from a 1440 pt page — and Word had not compressed them at all (the bytes inside the DOCX matched `media/` to the byte). `extract_media.py` now renders whole pages at **200 dpi** (`pNNN-page.png`, `4000×2250` on a 16:9 page) whenever a page carries at least 20 characters of text or 120 vector drawings, and skips embedded rasters whose effective resolution on the page is under 150 dpi (the page render already holds them). New flags: `--pdf-pages auto|all|none`, `--pdf-dpi` (300 for print). A missing `python-pptx`, or a PPTX that fails to open, now falls back to the same-named PDF instead of producing nothing.
  **图是糊在源头，不是 Word 压的。** 一份 30 页课件抽出 8 张 `1600×900` 的页图，等于 80 dpi 渲染；DOCX 里的字节与 `media/` 完全一致，Word 一个字都没压。`extract_media.py` 现在按 **200 dpi 整页渲染**（16:9 页 `4000×2250`）：页面含 ≥20 字符文本或 ≥120 个矢量绘图就渲染整页，页内有效 dpi <150 的内嵌位图跳过（整页图里已经有）。新增 `--pdf-pages auto|all|none`、`--pdf-dpi`（印刷用 300）。缺 `python-pptx` 或 pptx 打不开时回退同目录同名 PDF，不再一张图都出不来。

### Added · 新增

- **Pixel-only image clean-up: `scripts/polish_images.py` (v1.0, 18 assertions).** EXIF rotation → grey-world white balance (capped at ±12%, only for near-neutral photo scenes) → shadow lift → auto levels with `preserve_tone=True` → median denoise only above a noise threshold → saturation +6% → one UnsharpMask pass; the `slide` profile only sharpens lightly and leaves colour alone. It keeps the pixel dimensions, writes to `media/polished/`, and records `polish{version, profile, actions[], generated:false, source}` per item plus `polished{method: "… no generative model"}` on the manifest. `--revert` restores every reference; `--dry-run` plans without writing. **No generative model, no super-resolution, no inpainting, no redraw** — the more aggressive version turned a chemiluminescence glow red by stretching each channel separately and by "correcting" a colour that was the subject.
  **像素级美化：`scripts/polish_images.py`（v1.0，18 条断言）。** EXIF 转正 → 灰世界白平衡（±12% 封顶，仅接近中性的照片）→ 暗部提亮 → `preserve_tone=True` 的自动色阶 → 噪声超阈值才中值降噪 → 饱和度 +6% → 一次 UnsharpMask；`slide` 档只轻锐化、不动颜色。尺寸不变，写进 `media/polished/`，manifest 每条记 `polish{generated:false, source}`、顶部记 `polished{method:"… no generative model"}`。`--revert` 全部还原，`--dry-run` 只出计划。**没有生成模型、没有超分、没有补细节、没有重绘**——第一版逐通道拉伸 + 强行白平衡，把化学发光的蓝光"校正"成整张偏红。

- **`polish` command in the CLI, and images can no longer be stretched in Word.** `python cli/scipop.py polish` runs the new step. `build_article_docx.py` and `build_content_pack.py` now cap a picture's display width at its native pixels ÷ 180 dpi (floor 6 cm) and print every narrowed picture (`宽 800px -> 显示 11.3 cm`) at the end of the build, so a small figure can be narrowed but never blown up.
  **CLI 新增 `polish`；Word 里不再放大图片。** `build_article_docx.py`、`build_content_pack.py` 给显示宽度加「原生像素 ÷ 180 dpi」上限（不低于 6 cm），构建末尾逐条打印被收窄的图（`宽 800px -> 显示 11.3 cm`）——小图可以变窄，不能被撑大。

- **Docs.** The hard-constraint table gains 「图片清晰度」「图片美化」; `references/media-pipeline.md` gains 「抽图分辨率」 and 「美化边界」; `checklist.md` and `content-pack.md` follow; `docs/pipeline.md` documents the new step and its exit codes.
  **文档。** 硬约束表加「图片清晰度」「图片美化」，`media-pipeline.md` 增加「抽图分辨率」「美化边界」两节，`checklist.md`、`content-pack.md`、`docs/pipeline.md` 同步。
## [1.4.1] — 2026-12-11

### Fixed · 修复

- **The blank lines now exist in the Word file too.** The markdown rules were in place, but the three builders turned a blank line into nothing at all: an image caption was followed by 8–10 pt and the next paragraph began immediately, so the page still looked like the old tight layout. `build_content_pack.py`, `build_article_docx.py` and `build_xhs_notes.py` now put 14 pt above a picture and 18 pt below its caption, and section headings get 20/10 pt (12/10 pt for `####`) instead of 10/4 pt. Measured on a rebuilt sample: picture `before 14 pt`, caption `after 18 pt`, heading `before 12 pt / after 10 pt`.
  **空行在 Word 里也真的空出来了。** Markdown 规则到位，但三个生成器把空行丢掉了——图注后只有 8–10 pt，下一段紧接着开始，版面还是原来那种贴紧的样子。`build_content_pack.py`、`build_article_docx.py`、`build_xhs_notes.py` 改成图片前 14 pt、图注后 18 pt，章节标题 20/10 pt（`####` 12/10 pt）。重建样张实测：图前 14 pt、图注后 18 pt、标题前 12 pt 后 10 pt。

## [1.4.0] — 2026-12-11

### Added · 新增

- **Image notes and headings now carry their own line breaks, and the WeChat body has a real floor.** Four rules that used to live only in a person's head are now enforced. ① `TXT-025` (error) fires when an image note is written inside a sentence or when two notes share one line; `TXT-026` (warn) fires when a note has no blank line above or below it — every `（图片：…）` sits alone, with air on both sides. ② `W-FMT-002` is widened from "blank line before a heading" to "blank line before and after", and Xiaohongshu gets `X-FMT-001` for the same thing. ③ `W-BODY-001` turns from a warning into an error and its floor moves from 1,000 to **2,000 characters**; the count strips image notes, the declaration block and the tag list first, so a long declaration can no longer stand in for a short article. ④ `COL-004` (warn) catches a batch of notes that all open the same way, and `wechat.md` asks for one of four openings per piece — a question the reader cannot answer, a direct question, the conclusion first, or a scene detail. `check_post.py` v2.3, **79 rules** (`TXT` 26 / `W` 24 / `X` 21 / `V` 4 / `COL` 4), self-test 9 cases / 39 assertions.
  **图片说明独立成行、章节标题上下留白、字数下限提到两千、开场不许每篇一样。** 四条原先只靠人记的排版规则进了门禁：① `TXT-025`（error）抓「图注写进正文句子」和「一行塞两条图注」，`TXT-026`（warn）抓图注上下没有空行——每条 `（图片：…）` 独占一行、上下各空一行。② `W-FMT-002` 从「章节前空行」扩到「前后都空」，小红书补 `X-FMT-001`。③ `W-BODY-001` 由 warn 升 error，下限从 1000 提到 **2000 字**；统计先剔除图注、声明块与标签，长声明不再能替正文凑数。④ `COL-004`（warn）抓一批笔记开场雷同，`wechat.md` 要求每篇在四种开场里选一种：设问问读者一个问题、直接发问、开门见山给结论、从现场细节切入。`check_post.py` 升 v2.3、**79 条**（`TXT` 26 / `W` 24 / `X` 21 / `V` 4 / `COL` 4），自测 9 用例 39 断言。

### Changed · 调整

- **The pack template was the worst offender.** Its sample section had a heading with the body pressed against it and three image slots stacked with no blank lines between them, so every pack built from it reproduced the problem. `assets/pack-template.md` now demonstrates the standard instead of contradicting it, and it carries a fifth line under the greeting asking which of the four openings this piece uses. W-01's original "1,000–2,000 characters" stays untouched in `references/prompts.md` (that file is the verbatim standard); `wechat.md` overrides it and says so.
  发布包模板本身就是反面教材——标题下正文紧贴、三条图注连排——照着它生成的稿子必然继承同样的毛病。`assets/pack-template.md` 改成示范新标准，问好之后多一行「本篇用哪种开场」。W-01 原文的「1000–2000 字」在 `references/prompts.md` 里一字不动（那是原文逐字版），由 `wechat.md` 显式覆盖并注明。
- Rule counts across `SKILL.md`, `check-post-api.md`, `science-track.md`, `content-pack.md`, `checklist.md`, `platform-specs.md`, README and the site move to 79; the mirror also corrects two numbers that had been stale for a while (tone rules 21 → 24, `T-001…T-024`).
  各处规则计数统一到 79；镜像顺手校正两个长期过期的数字（人感 21 → 24、`T-001…T-024`）。

## [1.3.9] — 2026-12-11

### Changed · 调整

- **The public copy is audited, not remembered.** README, the project page and the Release body were kept in step by hand, so they drifted: the install line on `site/index.html` still offered `scipop-skill-v1.3.7.zip` while `VERSION` said 1.3.8, and every release body was the same single sentence. New `tools/release_notes.py` writes the body from that version's CHANGELOG section (`--selftest`, 5 assertions), and `release.yml` publishes it with `--notes-file`, re-editing an existing release when a tag is pushed again. The companion `scipop-update` skill grows a fourth stage, `check_sync.py --stage public`: the site's `softwareVersion`, every `scipop-skill-v*.zip` link in the copy, the rule counts quoted next to 合规 / 语气 / 图片, every `scipop.py <verb>` the copy mentions, the README step count, and the live Release (tag, asset name and byte size, body) are compared against `VERSION` and the linters. Site copy moved to 1.3.9 and the README's "six steps" now matches its seven-step list.
  对外文案开始受门禁管。项目页安装行还停在 `v1.3.7`、发版说明永远一句通用话——这类靠人记的同步现在交给脚本：新增 `tools/release_notes.py`，从 CHANGELOG 抽出该版本条目写进 Release body（`--selftest` 5 条断言），`release.yml` 用 `--notes-file` 发布，重推 tag 时会改写已有 release。`scipop-update` 技能新增 `check_sync.py --stage public`：站点的 `softwareVersion`、文案里每个 zip 链接、写在「合规／语气／图片」旁的规则条数、出现的每个 `scipop.py` 动词、README 步骤数，以及线上 Release 的 tag／资产名与字节数／正文，都拿去和 `VERSION`、linter 对。站点升到 1.3.9，README 的「六步」改为与七步列表一致。

## [1.3.8] — 2026-12-09

- **Never copy pictures out of Word.** A DOCX stores the original bytes — `add_picture(path, width=Cm(...))` only sets the display width — yet copying a picture from Word and pasting it into a WeChat or Xiaohongshu editor yields a screen-resolution bitmap (a 12 cm picture becomes roughly 454 px), which looks blurred no matter how sharp the source was. New `scripts/export_docx_images.py` walks the finished DOCX in body order and exports every picture at its original bytes into `配图-原图/` (`01.jpg`, `02.png`, …) with a `配图清单.md` listing pixels, display width and effective DPI. `--min-dpi` (default 150) returns exit code 2 when a picture cannot hold up at the size it is shown; `--json` and `--selftest` (9 assertions) included. The rule is now in the hard-constraint table, `media-pipeline.md` ("把图原样交出去") and `checklist.md`.
  图片一律按原字节交付：新增 `export_docx_images.py`，从成稿 docx 按正文顺序导出原图，并给出像素／显示宽度／有效 dpi；粘贴式取图会掉到屏幕分辨率，所以交付走文件，不走剪贴板。

## [1.3.7] — 2026-12-09

### Added · 新增

- **Images keep their own pixels.** A ~45 MB deck exported to PDF comes out at ~2.5 MB, and every picture inside is re-encoded at a fraction of its real width; extracting from that PDF is why full-width images looked soft. `extract_media.py` now prefers a same-name `.pptx` over the PDF and says so, copies photos byte for byte instead of re-saving them as JPEG, and pulls video frames at native resolution. New `scripts/upgrade_media.py` repairs a manifest that was built from a compressed PDF: it pairs each `pNNN-k` with the non-template picture on slide N by aspect ratio, replaces the file behind the same id, and reports `--dry-run` first. `check_media.py` v1.1 adds `MED-007` — short side under 720 px or width under 1000 px gets a warning, because that will not survive being shown at 12 cm. `build_xhs_notes.py` clears a note's `配图/` folder before copying, so a rebuild never leaves an old and a new copy of the same picture side by side. 7 media rules, 14 assertions.
  **图片按原像素交付**：45 MB 的 pptx 导成 PDF 只剩 2.5 MB，里面每张图都被重编码到真实宽度的几分之一，从这种 PDF 抽图，图铺满版面就是糊的。`extract_media.py` 现在同目录有同名 `.pptx` 就优先用它并给出提示，照片按原始字节复制（不再重存 JPEG），视频帧按原生分辨率抽。新增 `upgrade_media.py`：按页/片号把旧清单对回原始 pptx，id 不变、只换文件，`--dry-run` 先看会换哪几张。`check_media.py` v1.1 新增 `MED-007`——短边 <720 或宽 <1000 提示会糊。`build_xhs_notes.py` 重建前清空该篇 `配图/`，不再留下新旧两份图。图片规则 7 条、自测 14 条断言。

## [1.3.6] — 2026-12-09

### Changed · 调整

- **Exclamation marks are allowed; pile-ups are not.** `T-020` used to count emoji and exclamation marks together, so one "!" at the end of a warm sentence could tip a short note into a finding. The two are now separate: the rule only fires on emoji density (more than three per 200 characters) or a run like `！！` / `！？`. A single exclamation mark, a wave dash (～), a particle (哦 / 啊 / 啦) and a kaomoji all count as normal writing. `check_tone.py` v1.4, 24 rules, 26 self-test assertions.
- **Hard negation is softened (`T-024`, info).** More than three 别／不要／不能／禁止 aimed at the reader per 300 characters reads like scolding, so the linter nudges toward hedged wording ("safer if you…", "the first time I…"). Safety and lab-discipline sentences are exempt and stay firm — a warning about hot wax is supposed to sound like a warning.
  `T-020` 原来把 emoji 和感叹号合计，一句收尾的「！」就可能让短稿触线；现在拆开——只抓 emoji 密度（每 200 字超过 3 个）与「！！」「！？」连串。单个感叹号、波浪线（～）、语气词（哦/啊/啦）、颜文字都算正常写法。`check_tone.py` 升 v1.4，**24 条**、26 条断言。
- **新规则 `T-024`「硬否定扎堆」（info）**：每 300 字里对读者连下三次以上「别／不要／不能／禁止」，读起来像在训人，提示改成留余地的说法（先…会更稳、我第一次就翻车了）。安全操作与实验纪律的句子不算，烫蜡、明火、剂量该硬就硬。
- **Softer commands.** The generation prompt grows from 10 pre-rules to 11: the eleventh says a warm closing beat is fine and that 别 / 不要 / 必须 only stay where safety is at stake. Elsewhere they become a suggestion or a first-person account — "don't add too much yourself" turns into "I added two extra drops my first time and the wax came out a shade darker". The platform notes, `SKILL.md` hard-limit table (emoji row now reads "emoji 与语气") and the checklist carry the same wording, and the English overview summary is updated.
  命令句软化：生成前置由 10 条扩到 11 条，第 11 条允许一句暖收尾，并规定「别 / 不要 / 必须」只留在安全提示，其余改成建议或第一人称做法。平台口径、`SKILL.md` 硬约束表（emoji 行改为「emoji 与语气」）与清单同步，英文摘要一并更新。

## [1.3.5] — 2026-12-09

### Added · 新增

- **Instruction-voice rule `T-023`.** Narrating the task back to the reader ("going through them one by one", "here, have a look", "don't add anything yourself") reads like a tutorial script, not like someone recalling their own afternoon. The linter now flags it as a warning; the fix is a first-person account of what was actually done. `check_tone.py` v1.3, 23 rules, 20 self-test assertions.
  新增 `T-023`「指令腔」：把任务复述给读者（一条条过、给你们看、别自己乱加）读起来像教程脚本，不像人在讲自己做过的事。改法是回到第一人称、写当时真做了什么。linter v1.3，23 条，自测 20 条断言。

### Changed · 调整

- Generation prompt grows to 10 pre-rules (no instruction voice), the high-risk table gains a `T-023` row, and the pre-publish checklist gets the matching item.
  生成前置扩到 10 条（不写指令腔），高危清单与发布前清单各补一项。

## [1.3.4] — 2026-12-09

### Added · 新增

- **Image provenance gate.** New `scripts/check_media.py` (6 rules, `MED-001`…`MED-006`): an AI-generated image fails unless the manifest carries `ai_model` and the caption contains "AI 生成"; `origin` must be one of `course` / `photo` / `video_frame` / `screenshot` / `diagram` / `ai`; older manifests without `origin` get a warning and `--backfill` fills it from `kind`; `--no-ai` makes any AI image an error. 11 self-test assertions. `extract_media.py` now writes `origin`, so new manifests are checkable from the start.
  新增素材来源门禁 `check_media.py`（6 条 `MED` 规则）：AI 图必须同时有 `ai_model` 与图注「AI 生成」，`origin` 只认六种取值，旧清单缺字段给 warn 并用 `--backfill` 按 `kind` 补齐，`--no-ai` 下一律拦；自测 11 条断言。`extract_media.py` 起写入 `origin`，新清单天生可查。

### Changed · 调整

- **Default is no AI imagery.** Photos, courseware captures and own diagrams are the norm; a generated image is an exception that a reader must be able to spot in the caption and that never stands in as a cover. The pack template's blanket "some material is AI-generated" line is replaced by an explicit "no AI images used; any exception is labelled". `media-pipeline.md` gains a provenance section, and the checklist, Xiaohongshu cover/body steps, `content-pack.md` delivery checks and `SKILL.md` hard-limit table carry the same rule.
  默认不用 AI 图：实拍、课件截图、自绘三种为主；生成图是例外，读者必须能在图注一眼看到，且不能当封面。模板里原来那句「部分素材由 AI 生成」改成「未使用 AI 生成图片，如有例外已标注」；`media-pipeline.md` 新增来源口径，清单、小红书封面与配图步、交付自检、`SKILL.md` 硬约束表同步。

## [1.3.3] — 2026-12-09

### Changed · 调整

- **Emoji get used, not banned.** The tone linter now reads emoji both ways. `T-020` was renamed "符号堆砌" and keeps its single job — flag a pile-up of more than three emoji or exclamation marks per 200 characters. A new advisory `T-022` (info, Xiaohongshu only) nudges when a body of 100+ characters contains no emoji at all, because a note with none reads like a press release with the tone taken out; it never blocks delivery. Self-test grows to 18 assertions and the rule count to 22 (linter v1.2).
  emoji 从「尽量避免」改成「善用但不乱用」：`T-020` 改名「符号堆砌」，只抓每 200 字超过 3 个的堆砌；新增 `T-022`（info，仅小红书）——正文 100 字以上一个 emoji 都没有时提示补 1–3 个语义相关的，不拦发布。自测 18 条断言，规则总数 22 条（linter v1.2）。
- **Where the numbers live.** Xiaohongshu body 2–5 emoji, title at most 1; WeChat body 0–2, title none. One emoji per spot, placed at a bullet head, a caution, or the closing question; no runs like 🌿✨💫 and no decorative symbols that carry no meaning. The generation prompt grew from 8 front-loading rules to 9, the "never add emoji" ban became "never sprinkle emoji", and the platform notes, `SKILL.md` hard-limit table, workflow steps and pre-publish checklist all carry the same wording.
  口径落到文档：小红书正文 2–5 个、标题最多 1 个，公众号正文 0–2 个、标题不用；一处最多一个，放在分点开头、注意项或互动句，禁止连串与无关装饰符号。生成前置由 8 条扩到 9 条，「禁止加 emoji」改成「禁止撒 emoji」，`SKILL.md`、平台口径、流程与发布前清单同步。

## [1.3.2] — 2026-12-09

### Added · 新增

- **One folder per Xiaohongshu note.** New `scripts/build_xhs_notes.py` splits a note bundle on `## ` and writes `小红书-主题/01 篇名/01 篇名.docx` plus `01 篇名/配图/` holding every image that note uses, numbered in appearance order. `--require-media` fails on any missing asset, so a folder can be handed out on its own. Verified on a real pack: 3 notes, 15 images, 0 missing.
  小红书每条笔记一个文件夹：新增 `build_xhs_notes.py`，合集按「## 」切分，每条产出该篇 docx + `配图/`（该篇全部配图，按出现顺序编号），`--require-media` 缺图即失败；实跑 3 篇 15 图 0 缺。
- **Note-level Word delivery.** Each note gets its own .docx (title, body, figures with captions, tags, publish slot, byline + declaration) instead of one bundle document.
  每条笔记独立 Word：标题、正文、配图与图注、标签、建议发布、作者与声明各成一份，不再合并成一份合集。

### Changed · 变更

- **No Markdown in deliverables.** All user-facing output is .docx / .xlsx / image folders; `.md` stays a local build source and never enters the delivery folder. CLI gains a `notes` verb.
  交付不再给 Markdown：对外只给 .docx / .xlsx 与图片文件夹，md 只作本地构建源；命令行新增 `notes` 动词。
- **De-AI-tone rerouted.** `human-signal.md` becomes v2: colloquial voice is written into the generation prompt (8 front-loading rules), the finished draft is only trimmed — delete filler openers, delete pseudo-poetic lines, delete paragraphs with no new fact. Rewriting sentences, adding metaphor or aphorism, touching numbers is explicitly forbidden; science wording follows the courseware character by character.
  去 AI 味换路线：`human-signal.md` 改 v2，口语化前置到生成指令（前置 8 条），成稿只做三种删除；明令禁止重写句子、加比喻、加金句、动数字；科学表述逐字对齐课件。
- **Tone gate 20 → 21 rules.** New `T-021` flags pseudo-poetic zero-information lines (「就直接放在这里」「一节课告诉你」「故事从这里开始」「答案藏在…里」). The 0–100 human score is now advisory and no longer a release gate; `check_tone.py` reports v1.1 with 15 self-test assertions.
  人感门禁 20 → 21 条：新增 `T-021` 伪诗意空镜句；人感分改为参考值、退出准出门槛；`check_tone.py` 报 v1.1，自测 15 条断言。

## [1.3.1] — 2026-12-09

### Changed · 变更

- **No more abstract block.** WeChat articles drop the standalone abstract; the share-card text is whatever the platform takes from the opening paragraph. Template, content-pack spec, article flow and checklist no longer ask for one.
  取消摘要：公众号不再单独写摘要，分享卡片文案由平台截取正文首段；模板、发布包规格、公众号流程与检查表同步删除摘要要求。
- **No student names anywhere in a draft.** Byline keeps the role only (`作者：任课教师`); body refers to a student as a role or 「一位同学」. `--author` defaults in both builders drop the placeholder name; `W-AUTH-001` and `X-DECL-001` now match a role keyword instead of role-plus-name.
  稿件不出现任何学生姓名：署名只留身份，正文用身份或「一位同学」指代；两个构建脚本 `--author` 默认值去掉示例姓名，`W-AUTH-001` 与 `X-DECL-001` 改为只认身份关键词。
- **Numbered section headings.** Every section heading starts with a two-digit number (`01`, `02`, `03`…), sections are separated by a blank line, and greeting/closing stay unnumbered. New rules `W-FMT-001` (missing number, error) and `W-FMT-002` (no blank line before a heading, warn).
  章节小标题编号：每章以 `01/02/03` 两位编号开头、章与章之间空一行，问好与结语不强制；新增 `W-FMT-001`（缺编号，error）与 `W-FMT-002`（章节前缺空行，warn）。
- **Gate count 73 → 75.** Compliance groups become `TXT` 24 / `W` 24 / `X` 20 / `V` 4 / `COL` 3; `check_post.py` reports v2.2 and its self-test grows to 8 cases / 33 assertions.
  门禁条数 73 → 75：合规分组为 `TXT` 24 / `W` 24 / `X` 20 / `V` 4 / `COL` 3，`check_post.py` 报 v2.2，自测扩到 8 用例 33 断言。

## [1.3.0] — 2026-12-01

### Added · 新增

- **Author-confirmation division rule.** The skill-side checker only locates, grades, flags and suggests candidate directions / conservative wording; the factual layer is never rewritten automatically. Doubtful items go to an author pending-confirmation sheet (location, sentence, issue type, open question, suggested direction, candidate reference) and are resolved by the author, not by the skill.
  核查分工硬规则：技能侧只定位、分级、标记、给候选方向与保守口径建议，事实层不自动改写；存疑项全部进「作者待确认清单」，由作者核实处置，技能不替作者拍板。
- **PubMed interaction gate.** The scaffold (claim extraction, missing-reference flags, candidate directions) is prepared first, then the author is asked whether to enable a real PubMed search; a decline or a missing connector takes the manual path with rows left `unverified` for pre-publish self-check.
  PubMed 交互闸门：先完成主张抽取、缺参考标记与候选方向脚手架，再询问作者是否开启真实检索；拒绝或连接器不可用走手动自查，条目留 `unverified`。
- **Concept and analogy review.** New reference `concept-analogy-map.md`: analogy-trigger location, four-question protocol (mapping / real features / boundary and counter-examples / accurate fallback), concept ↔ common misconception ↔ scientific correction mapping, and analogy usage rules.
  概念与类比复核：新参考文件 `concept-analogy-map.md`，含类比触发定位、追问式核查四问、高频概念 ↔ 常见误解 ↔ 科学修正对照表与类比使用规则。
- **Figure accuracy checklist and common biology-research pitfalls.** The science track adds a figure-by-figure check list (labels, structure, colour, scale, before-after, source, caption, portrait) and a pitfall list (correlation-as-causation, in-vitro extrapolation, sensitivity/specificity mixing, dose wording, pathway direction, single-case extrapolation, safety extrapolation).
  图片准确性核查与常见误区：科学轨新增逐图核查清单（标注、结构、颜色、尺度、前后对照、来源、图注、肖像）与高频误区排查清单（相关当因果、体外外推、灵敏度特异性混用、剂量口径、通路方向、个案外推、安全结论外推）。

### Changed · 变更

- **Checklist extended.** The pre-publish checklist adds the analogy four-question review, figure list, pending-confirmation sheet, search gate and pitfall checks.
  检查表扩充：补类比四问、图片清单、待确认清单、检索闸门与误区排查项。
- **Gate counts unchanged.** The 73-rule compliance gate and 20-rule tone gate keep their existing scope and counts.
  门禁条数未改：合规 73 条、人感 20 条口径不变。

## [1.2.0] — 2026-12-01

### Added · 新增

- **Missing-reference detection.** The reference gate flags sentences that introduce a conclusion ("研究表明 / 证明 / 数据显示"…) without an in-text citation (REF-008 warn); the pack self-check marks the spot `[缺参考]`, and a manifest row records the query and candidate direction.
  缺参考检测：门禁对「研究表明 / 证明 / 数据显示」等引出结论却无引用的句子报 REF-008 warn；自检块标 `[缺参考]`，清单行记录检索式与候选方向。
- **Candidate reference field.** The reference workbook and manifest add `suggested_reference` for a candidate reference direction; candidates must come from a real search, no fabricated record.
  候选参考列：对照表与清单新增 `suggested_reference` 候选参考方向；候选须来自真实检索，不得编造题录。
- **Literature add-sentence guidance.** The literature track maps where a sentence can be added: location + what is missing + the kind of sentence to add; the author decides whether to add it.
  文学补句建议：文学轨标出可补句的位置——位置 + 缺什么 + 可加哪类句子；加不加由作者决定。

### Changed · 变更

- **Coverage and review boundary stated.** The science track passes every factual sentence in the draft, not only obvious claims; a skill-side check never substitutes the author's own pre-publish verification, and unresolved drafts must not tick originality.
  覆盖与复核边界：科学轨逐句过全稿；技能侧检查不代替作者发布前复核，未处置完的稿件不能勾原创声明。

## [1.1.2] — 2026-12-01

### Changed · 变更

- **Skill change log synced.** `skill/scipop/SKILL.md` records the 1.1.1 versioning-policy entry alongside the earlier dual-track and reference-gate history.
  技能变更记录补齐：`skill/scipop/SKILL.md` 记入 1.1.1 版本制度条目，与双轨分流、文献门禁历史并列。

## [1.1.1] — 2026-12-01

### Changed · 变更

- **Versioning policy documented.** `docs/versioning.md` defines the MAJOR / MINOR / PATCH bump magnitude, the required steps per change, and the release-tag flow; the README Releases section links to it.
  版本制度成文：`docs/versioning.md` 规定 MAJOR / MINOR / PATCH 幅度、每次改动必做步骤与打标签发布流程；README 发布段接入该文档。

### Fixed · 修复

- **CLI version single source.** `cli/scipop.py --version` now reads the `VERSION` file instead of a hardcoded string, so the CLI and the package cannot drift.
  CLI 版本串改从 `VERSION` 文件读取，不再硬编码，避免命令行与打包版本漂移。
- **Site version sync.** `site/index.html` schema version and download filename match the current `VERSION`.
  站点结构化数据版本号与下载文件名与 `VERSION` 同步。

## [1.1.0] — 2026-12-01

### Added · 新增

- **Two-track routing.** Content splits into a science track (`references/science-track.md`) and a literature track (`references/literature-track.md`). The science track runs four-round concept checks, PubMed MCP literature matching, citation placement and a pre-publish original-text verification reminder; the literature track focuses on fluency, sentence rhythm and restrained poetic imagery.
  双轨分流：科学轨做多轮概念检测、PubMed 文献匹配、引用落点与发布前原文核对提醒；文学轨专注流畅性、句长节奏与克制的诗意表达。
- **Reference gate.** `scripts/check_references.py` checks every in-text `[R#]` against the reference manifest (resolved rows, required fields, unresolved `unverified` / `conflict` statuses); `scripts/build_reference_excel.py` builds the `reference-{topic}.xlsx` workbook (CSV fallback).
  文献门禁：`check_references.py` 核对正文编号与清单一致性；`build_reference_excel.py` 生成对照 Excel（无 openpyxl 降级 CSV）。
- **Short-video pipeline.** `references/short-video-editing.md` documents the raw-footage to vertical-clip workflow: inventory, 3-second hook, beat-matched templates, licensed BGM that differs per clip in a batch, 剪映 MCP handoff and cut self-check.
  短视频流水线：素材盘点、3 秒钩子、卡点模板、授权曲库且同批每条 BGM 不同、剪映 MCP 交接与成片自检。
- **Docs and guard.** `docs/pipeline.md` adds the reference gate stage; README and the guide page carry the pre-publish reference verification reminder; `policy_check.py` lists the new scripts and track references; CLI gains a `refs` verb and runs the reference selftest.
  文档与检查：流水线新增文献门禁阶段；README 与指南页写入发布前核对提醒；政策检查补齐新文件；CLI 新增 `refs` 动词并跑文献门禁自测。

### Unchanged · 未改

- `check_post.py` stays at 73 compliance rules; `check_tone.py` stays at 20 tone rules. The reference gate is an independent third gate and does not change either linter's rule count.
  `check_post.py` 仍为 73 条合规规则，`check_tone.py` 仍为 20 条人感规则；文献门禁是独立第三道，不改动两条既有规则条数。

## [1.0.0] — 2026-11-28

### Added · 新增

- **Public project edition.** The former EBC internal skill is re-framed as a science-classroom pipeline with two deliverables: a CLI (`cli/scipop.py`) and a versioned skill release asset.  
  公开项目版：把原 EBC 内部技能重构为「科学课堂流水线」，提供两个产物——命令行入口 `cli/scipop.py`，以及按版本发布的技能 zip 附件。
- **Unified CLI.** One verb set over six steps: `doctor`, `demo`, `selftest`, `lint`, `tone`, `pack`, `article`, `media`. Forwards flags to the underlying scripts and mirrors their exit codes.  
  统一命令行：`doctor / demo / selftest / lint / tone / pack / article / media` 八个动词覆盖六步流程，参数透传、退出码一致。
- **Release packaging.** `tools/package_skill.py` builds `dist/scipop-skill-v<version>.zip` containing a single top-level `scipop/` folder, ready to drop into an agent's skills directory.  
  发布打包：`tools/package_skill.py` 产出只含一个 `scipop/` 顶层目录的 zip，解压即可装进 agent 技能目录。
- **Repository policy guard.** `tools/policy_check.py` validates skill shape (required files, frontmatter) and fails the build if feed-manipulation wording enters shipped text.  
  仓库政策检查：`policy_check.py` 校验技能结构与 frontmatter，并在任何「平台分发技巧」类措辞进入产物时让构建失败。
- **CI and release workflows.** `ci.yml` runs both linter self-tests, the policy check, the packaging check and the demo on every push; `release.yml` rebuilds and attaches the zip on every `v*` tag.  
  持续集成与发布：`ci.yml` 每次推送跑两套自测、政策检查、打包检查与演示；`release.yml` 在每次打 `v*` 标签时重建并挂载 zip。
- **Docs.** `docs/quickstart.md`, `docs/pipeline.md`, `docs/comparison.md`, plus a bilingual README that states plainly that it was AI-generated and reviewed.  
  文档：快速开始、流水线契约、同类项目对照，以及一份明确标注「由 AI 生成、人工复核」的双语 README。
- **Disclaimer.** `DISCLAIMER.md` states, in Chinese and English, that the project is independent of every platform and institution, holds no account credentials, never calls a publishing interface, offers no distribution advice, and that published content and image consent remain the user's responsibility.  
  免责声明：`DISCLAIMER.md` 中英双语写明本项目与任何平台、机构无隶属关系，不持有账号凭据、不调用发布接口、不提供分发建议，发布内容与肖像授权由用户负责。
- **Bilingual reference set.** Every `skill/scipop/references/*.md` now opens with an English summary of what it covers, next to the existing Chinese rule text.  
  参考文档双语化：`references/` 下每份文件在中文规则前增加英文摘要。

### Changed · 变更

- **Name.** The project is **SciPop**: `Sci` keeps it findable in a search for science content, `Pop` keeps it short enough to say out loud. The repository was renamed twice before landing here; old links redirect.  
  更名：项目定名 **SciPop**。`Sci` 让它在「科学内容」的搜索里能被找到，`Pop` 短到可以口头说出来。此前改过两次名，旧链接自动跳转。
- **Scope of the tone gate stated.** Both READMEs now say plainly that the de-AI-tone layer exists for readability and is not a claim that the text was written without a model; the AI-drafting disclosure is repeated in the same section.  
  写明去 AI 味的作用范围：README 中英两段都明确说明该门禁只为可读性，不构成「内容非 AI 生成」的声明；同节重复了 AI 起草说明。
- **Image capability stated.** README, quickstart and the pipeline doc now separate three things that used to blur together: figures are extracted from courseware, real files are embedded into the Word article with numbered captions, and cover art is only prompted, never generated. A generated cover can be dropped into `media/` with an id and embedded like any photo.  
  写明图片能力：把三件事分开——从课件抽图、把真实文件按 id 嵌进 Word 并自动编号图注、封面只出提示词不生成；自己生成的封面放进 `media/` 带上 id 即可像照片一样嵌入。

- **Generalized for every science subject.** Club- and school-specific strings became `{机构}` placeholders; author identity accepts teacher / assistant / student-author roles; examples no longer assume biology or chemistry.  
  通用化：机构与校名改为 `{机构}` 占位；作者身份接受教师／助教／学生作者；示例不再默认生物或化学。
- **De-branded linter output.** Rule messages, sample fixtures and tool identifiers renamed (`ebc-check-post` → `scipop-check-post`); author-identity rule widened to any teaching role.  
  门禁去品牌化：规则文案、示例稿与工具标识统一改名；作者身份规则放宽到任何教学角色。
- **Wording cleaned.** Compliance keeps word-count red lines, declarations, author identity, image slots, tags and schedule rules; any hint of feed tactics was removed, and the policy check now enforces that.  
  措辞清理：合规侧保留字数红线、声明、作者身份、图片位、标签与排期规则；分发技巧类表述全部移除，并由政策检查长期约束。

### Fixed · 修复

- **`demo` exit code.** A sample that only produces warnings no longer returns `1`, so CI and first-run scripts treat "no errors" as success.  
  演示退出码：只有 warn 的样例不再返回 `1`，CI 与首次运行脚本都以「无 error」为成功。
- **Path handling in the CLI wrapper.** Fixed an argument-packing bug that crashed `demo` and `selftest` on Windows.  
  命令行路径处理：修复 Windows 下 `demo` / `selftest` 的参数打包崩溃。

## Lineage · 前身版本（EBC 内部版）

| Version | Date | What shipped |
|---|---|---|
| 3.1.0 | 2026-11-28 | de-AI-tone layer: `human-signal.md` (six-layer diagnosis, three intensities, five-dimension release rubric) + `check_tone.py` (20 rules); dual-gate workflow |
| 3.0.0 | 2026-11-28 | media pipeline: `extract_media.py` (PDF/PPTX pages, photo rotation, video frames) + inline `（图片：…｜@id）` embedding with missing-media blocking |
| 2.1.0 | 2026-11-25 | compliance linter grew to 73 rules, `--fix`, `--report`, `--ignore`, published JSON contract |
| 1.0.0 | 2026-11-25 | first delivery pack: seven-block Word output (article, notes, prompts, schedule, gate report) |

Version 1.0.0 of this public project keeps all of the above behaviour and adds distribution, packaging and policy enforcement around it.
