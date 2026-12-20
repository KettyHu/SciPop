# Pipeline · 流水线契约

What each stage promises, and how it fails. This is the contract between the scripts, the skill and any CI job.
每一阶段承诺什么、怎么失败。这是脚本、技能与 CI 之间的契约。

## Stage 1 · Extract (`extract_media.py`)

**In:** `--course` (PDF/PPTX, repeatable), `--photos` (folder), `--video` (file), `--out`.
**Out:** `media/` with page figures, corrected photos and sampled frames; `media_manifest.json` mapping id → file → source → caption hint.

Resolution rule: a page with at least 20 characters of text or 120 vector drawings is rendered whole at **200 dpi** (`pNNN-page.png`), because the embedded rasters of an exported slide are usually 600–1200 px thumbnails. Embedded rasters that land under 150 dpi on the page are skipped and noted. `--pdf-pages auto|all|none`, `--pdf-dpi 300` for print. A PPTX that cannot be opened falls back to the same-named PDF.
分辨率规则：含 ≥20 字符文本或 ≥120 个矢量绘图的页面按 **200 dpi 整页渲染**（`pNNN-page.png`），因为导出的幻灯片里内嵌位图往往只有 600–1200 px；页内有效 dpi <150 的内嵌图跳过并记 note。`--pdf-pages auto|all|none`，印刷用 `--pdf-dpi 300`；pptx 打不开时回退同目录同名 PDF。

Rules:
- IDs are stable and come from the source: `p001-1` is page 1, figure 1; `ph-03` is the third photo; `vd-01f1` is the first frame of the first clip.
- Photos get EXIF rotation applied; near-duplicates are dropped; `--min-px` filters thumbnails.
- A text-only page or a vector chart yields no figure. The draft has to say what to shoot instead.
- A missing optional dependency (`python-pptx`, `Pillow`) stops with a clear message and exit 2.

**输入**：`--course`（PDF/PPTX，可重复）、`--photos`（目录）、`--video`（文件）、`--out`。
**输出**：`media/`（页图、校正照片、抽帧）与 `media_manifest.json`（id → 文件 → 来源 → 图注提示）。

规则：ID 稳定且来自源文件（`p001-1` 第 1 页第 1 图、`ph-03` 第 3 张照片、`vd-01f1` 第 1 段视频第 1 帧）；照片按 EXIF 旋正、去近似重复、`--min-px` 过滤缩略图；纯文字页和矢量图表不产图，源稿要写「该拍什么」；缺可选依赖（`python-pptx`、`Pillow`）直接报错并以 2 退出。

## Stage 2 · Draft (agent + `assets/pack-template.md`)

**In:** extracted media, courseware text, teacher notes.
**Out:** `pack.md` with seven blocks: cover, WeChat article, Xiaohongshu notes, image prompts, schedule, gate-report placeholder, manifest appendix.

Rules:
- Theory content may be rewritten for readability, never re-derived. No new numbers, no new mechanism.
- `实验总结` stays empty with a placeholder.
- Every intended figure is `（图片：图注｜@id）`; every unshot figure is `（图片：要拍什么）`.

**输入**：抽出的素材、课件文字、教师笔记。**输出**：七个区块的 `pack.md`（封面、公众号长文、小红书笔记、图片提示词、排期、门禁报告占位、素材清单附录）。

规则：原理段可以为可读性改写，但不能重新推导，不加新数字、不加新机理；`实验总结` 留空占位；要嵌的图写 `（图片：图注｜@id）`，没拍的图写 `（图片：要拍什么）`。

## Stage 3 · Compliance gate (`check_post.py`, 79 rules)

**In:** `-p wechat|xhs|video|auto`, `-f file|-` or `--title/--body`, `--collection`, `--dir`.
**Out:** findings with stable codes; exit `0/1/2`.

- An `error` finding means the draft cannot go out as written: missing declaration, length red line crossed, no author identity, duplicate titles inside a collection.
- `--fix` touches mechanical classes only (subscripts, `mL`, Chinese punctuation, image brackets) and writes a separate file. It never edits prose.
- `--ignore CODE` requires a stated reason in the pack's gate report.

**输入**：`-p wechat|xhs|video|auto`、`-f 文件|-` 或 `--title/--body`、`--collection`、`--dir`。**输出**：带稳定 code 的结论，退出码 `0/1/2`。

有 `error` 就不能按原样发：缺声明、越字数红线、没有作者身份、成组笔记标题重复。`--fix` 只修机械类（下标、`mL`、中文标点、图片括号），写新文件，不改散文；`--ignore CODE` 必须在门禁报告里写明理由。

## Stage 4a · Deliver the pictures themselves (`export_docx_images.py`)

A DOCX keeps the original image bytes; what destroys quality is copying a picture out of Word, because the clipboard carries a screen-resolution bitmap. `export_docx_images.py -d deck.docx -o 配图-原图` writes every picture back out at its original bytes, in body order, with a `配图清单.md` (pixels, display width, effective DPI). Publish by dragging those files; never paste from the document.

## Stage 4 · Tone gate (`check_tone.py`, 24 rules)

**In:** the same targeting flags, plus `--dir`, `--json`, `--strict`.
**Out:** `human_score` (advisory), `ai_density`, findings `T-001`…`T-022`; exit `0/1/2`.

- Colloquial voice belongs to generation, not to post-editing: the eight front-loading rules in `human-signal.md` go into the writing prompt, and the finished draft is only trimmed.
- Allowed operations are three deletions: filler openers, pseudo-poetic zero-information lines (`T-021`), paragraphs with no new fact. Rewriting sentences, adding metaphor or touching numbers is forbidden.
- Protected content survives every pass: greetings, declarations, author line, image slots, the empty summary, tags, schedule.

**输入**：与第三阶段相同的定位参数，另有 `--dir`、`--json`、`--strict`。**输出**：`human_score`（仅参考）、`ai_density`、`T-001`…`T-022` 结论，退出码 `0/1/2`。

按设计只诊断：检查器不会改写。口语化在生成时写进去（`human-signal.md` 的生成前置 9 条），成稿只做三种删除——套话、伪诗意空镜句（`T-021`）、没有新信息的整段；不重写句子、不加比喻、不动数字。受保护内容（问好、声明、作者行、图片位、留空的总结、标签、排期）一律保留。

## Stage 5 · Reference gate (`check_references.py`, `build_reference_excel.py`)

**In:** draft markdown, `references.json` manifest (rows per `science-track.md` §5.1).
**Out:** consistency verdict; `reference-{topic}.xlsx` (CSV fallback without openpyxl).

- Every in-text `[R#]` resolves to a row; each row has paper, link, original sentence, social-media claim and status.
- `unverified` / `conflict` unresolved → error; `partial` warns to keep the draft wording within what the source supports.
- Literature comes from a real PubMed MCP search or a first-hand courseware / textbook source; no fabricated titles, links, identifiers or quotes.
- Pre-publish reminder: the author opens each source URL and compares the original sentence against the draft claim word by word before ticking originality.
- Scaffold first, then ask the author whether to enable a real PubMed search; a decline or missing connector leaves rows `unverified` for manual self-check. Doubtful facts go to an author pending-confirmation sheet; the checker never rewrites the factual layer.
- Analogy / concept sentences pass the four-question protocol (`concept-analogy-map.md`); figures follow the figure-accuracy checklist in `science-track.md` §9.

**输入**：成稿 markdown、`references.json` 清单；**输出**：一致性结论与 `reference-{主题}.xlsx`（无 openpyxl 降级 CSV）。
正文 `[R#]` 都能解析到行；每行有论文、链接、原文相符句、社媒语句、状态；`unverified` / `conflict` 未处置报 error，`partial` 提示口径不得超出文献支持；文献必须来自真实 PubMed 检索或一手课件 / 教材来源，禁止编造标题、链接、标识符或引文；发布前作者逐条点开链接逐字核对，再勾原创声明。
先备脚手架再询问作者是否开启 PubMed 检索；拒绝或连接器不可用留 `unverified` 走手动自查。存疑事实进作者待确认清单；检查器不改写事实层。类比 / 概念讲解句过四问（`concept-analogy-map.md`）；配图按 `science-track.md` §9 图片准确性清单核对。

## Stage 5a · Pixel-only polish (`polish_images.py`)

**In:** `media/media_manifest.json` (or `-d <folder>`).
**Out:** `media/polished/` plus a manifest whose items point at the polished files and carry `polish{version, profile, actions[], generated:false, source}`.

Rules:
- Deterministic operations only: EXIF rotation, capped grey-world white balance (photo scenes that are near-neutral), shadow lift, `preserve_tone` auto levels, threshold-gated median denoise, +6% saturation, one UnsharpMask pass.
- No generative model, no upscaling, no inpainting, no redraw, no crop of content. Dimensions are unchanged.
- The originals stay in `media/`; `--revert` points the manifest back at them. `--dry-run` writes nothing. Exit 0 on success, 2 on bad arguments.
**输入**：`media/media_manifest.json`（或 `-d 目录`）。**输出**：`media/polished/` 与改指它的清单，每条带 `polish{generated:false, source}`。只做确定性操作；不生成、不放大、不补内容、不裁切，尺寸不变；原图留在 `media/`，`--revert` 还原。

## Stage 5b · Image quality and provenance gate (`check_media.py`, 7 rules)

**In:** `media/media_manifest.json`.
**Out:** verdict; `MED-*` findings, exit 0/1.

- Allowed origins: `course`, `photo`, `video_frame`, `screenshot`, `diagram`, and `ai` as a labelled exception.
- An AI image fails unless it carries `ai_model` and a caption containing "AI 生成"; `--no-ai` turns any AI image into an error.
- `--backfill` fills `origin` from `kind` on older manifests. The checker never looks at pixels and never edits the draft — it only reads the manifest, so the claim stays auditable.

**输入**：`media/media_manifest.json`；**输出**：`MED-*` 结论，退出码 0/1。
允许的来源只有 `course`（课件）、`photo`（实拍）、`video_frame`（视频帧）、`screenshot`（截图）、`diagram`（自绘），`ai` 是必须署名的例外：没写 `ai_model`、图注没有「AI 生成」即失败，`--no-ai` 下出现任何 AI 图直接拦。旧清单用 `--backfill` 按 `kind` 补 `origin`。检查器不看像素、不改稿子，只读清单，结论可复核。

## Stage 6 · Build (`build_content_pack.py` / `build_article_docx.py`)

**In:** `pack.md` or `article.md`, plus optional `--manifest`, `--require-media`, `--lint`, `--author`.
**Out:** `.docx` with cover, contents, page breaks, captions numbered `图 N｜…`, gate-report appendix, page numbers.

- `--require-media` plus an unresolved `@id` gives exit 2 and no partial file.
- A caption without an id, or an id without a caption, produces a build warning that names the pair.
- Figures keep their aspect ratio, capped to the text column. Small frames are never upscaled. Nothing is drawn or generated: the bytes come from the file the id points at.

**输入**：`pack.md` 或 `article.md`，可选 `--manifest`、`--require-media`、`--lint`、`--author`。**输出**：带封面、目录、分页、`图 N｜…` 编号图注、门禁报告附录与页码的 `.docx`。

`--require-media` 遇到查不到的 `@id` 以 2 退出，不写半成品；有图注没 id、或有 id 没图注，构建时提示成对缺项；图片保持比例、限制在正文栏宽，小图不做放大；不画图也不生成图，画面像素全部来自 id 指向的那个文件。

## Stage 7 · Verify (`selftest`, `policy_check`, `package_skill --check`)

- `selftest`: 7 cases / 28 assertions for compliance, 13 assertions for tone. Any rule change must keep both green.
- `policy_check`: skill shape plus content policy. Adding a rule means adding a case; adding a term means updating the policy list.
- `package_skill --check`: the release zip must contain `SKILL.md`, the linters, the reference gate scripts and the full reference set.

**校验**：`selftest` 合规 7 个用例 / 28 条断言、人感 13 条断言，改规则后必须仍然全绿；`policy_check` 校验技能结构与内容政策，加规则要加用例，加词要更新清单；`package_skill --check` 确认 zip 内含 `SKILL.md`、各检查器、文献门禁脚本与全部参考文件。

## Why this order · 为什么是这个顺序

Rewriting for tone before checking compliance loses declarations. Checking tone before the facts exist produces well-written fiction. Extraction first, facts second, style third, packaging last, so each stage consumes only what the previous one proved.

先做去 AI 味再查合规，声明一定会丢；事实还没确定就查人感，只会产出「写得很顺的虚构」。先抽素材，再定事实，然后调风格，最后打包，每一段只消费上一段已经证明过的东西。
