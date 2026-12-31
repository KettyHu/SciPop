# Comparison · 同类项目对照

Written 2026-11-28 from GitHub search results and each project's own README. Star counts move. Everything here is limited to what a reader can check on those repositories.
写于 2026-11-28，依据 GitHub 搜索结果与各项目自己的 README。star 数会变。下面只写读者能在这些仓库里核到的东西。

## The three families · 三类现成做法

### 1. One-prompt generators · 一句话生成器

- `HisMax/RedInk` (≈5.7k stars, Python/Flask): one sentence in, a Xiaohongshu post with text and generated images out.
- `whotto/Video_note_generator` (≈1.8k stars, Python): a video in, a note with copy and images out.

Strong at: zero-to-one speed, visual polish, low setup. Not their job: whether the chemistry is right, whether a declaration block exists, whether the note matches the class that actually happened, and where the figures came from six months later.

擅长从 0 到 1、画面上好看、上手快。不负责的是：化学对不对、有没有声明、这篇笔记和真实那节课对不对得上、半年后那些图从哪来。

### 2. Document converters · 文档转换器

- `hugohe3/ppt-master` (≈80k stars): documents or topics into native PowerPoint, with animation and charts.

Strong at layout fidelity, native shapes, template reuse. Not their job: platform-specific copy structure, compliance, image provenance. It produces slides, not publishable copy.

擅长版式还原、原生形状、模板复用。不负责平台文案结构、合规与图片来源。它产出幻灯片，不是可直接发布的文字。

### 3. Agent-skill collections · 技能合集

- `agency-agents`, `awesome-agent-skills`, `baoyu-skills` and similar catalogs.

Strong at breadth and discovery. Not their job: owning a vertical end to end. A skill in a catalog is a starting point, not a tested pipeline with gates.

擅长广度与发现。不负责把一个垂直方向从头做到尾。合集里的技能是起点，不是带门禁、跑过测试的流水线。

## Where SciPop sits · SciPop 的位置

| Dimension · 维度 | One-prompt · 一句话生成 | Converters · 文档转换 | Catalogs · 技能合集 | SciPop |
|---|---|---|---|---|
| Unit of work · 工作单位 | a sentence or a video | a document | a request | one class: courseware, photos, notes |
| Fact control · 事实控制 | model memory | source layout | prompt-dependent | courseware-bound; gaps stay empty |
| Compliance · 合规 | none | none | prompt-dependent | 78 codes, exit codes |
| Image origin · 图片来源 | unrecorded | embedded in the file | prompt-dependent | 7 codes, manifest-checked |
| Output · 产物 | post plus images | slides | varies | multi-section DOCX plus manifest |
| Audit trail · 可追溯 | low | medium | low | manifest, stable codes, selftest |
| Distribution · 分发 | web app | CLI or app | install scripts | CLI plus versioned skill release |

## Honest limits · 短板

- SciPop does not generate images. It writes prompts and places real classroom photos. A teacher who wants illustrated posts still needs an image tool; RedInk-style projects are better at that.
- It does not publish. It prepares and checks; posting stays a human action in a human account.
- It has nothing to say about reach, by policy. Two identical posts can perform very differently, and the project refuses to pretend it knows why.
- The rule set is tuned for Chinese-language education content. Other languages go through the same structure, without the platform-specific checks.

- 它不生成图片，只写提示词、放真实照片；想要配图的老师仍然需要图像工具，这类项目更强。
- 它不发布。准备与检查归它，发布归人和人的账号。
- 它对「看到的人多少」没有任何说法，这是政策。两篇一样的稿子表现可以差很远，它不装作知道原因。
- 规则按中文教育内容调过。其他语言能走同一套结构，但不含各平台特有检查。

## What was not found elsewhere · 没在别处找到的组合

A pipeline that (a) extracts figures from courseware with traceable IDs, (b) enforces compliance, image provenance and reference consistency as three separate machine gates, (c) ships one archival DOCX, and (d) distributes the same engine as both a CLI and a versioned AI skill. Any single item exists somewhere. The four together did not, as of 2026-12-01.

从课件里抽图并带可追溯 ID、把合规、图片来源与文献一致性做成三条独立机器门禁、产出一份可归档 DOCX、同一套引擎同时以 CLI 与按版本发布的技能分发。单看每一条别处都有，四条一起没有，截至 2026-12-01。
