# 社媒发布包（Word 交付）规格

**In English.** Specification of the Word delivery pack: folder layout, the seven required blocks, how to write an image prompt (subject, framing, light, palette, ratio, no text), the length and structure red lines kept in step with the linter, the build and check commands, and the Markdown constraints that `build_content_pack.py` parses. Since v1.3.2 the Xiaohongshu side ships one folder per note — a .docx plus every image that note uses — and no Markdown is delivered.

用户说「社媒创作」「做一期内容」「课件给你，出推文和笔记」时，**默认交付 Word 交付物，不是聊天里丢几段文字、也不交 Markdown**。公众号出总包 docx；小红书按「每条笔记一个文件夹」出，文件夹内含该篇 docx 与该篇全部配图。图片提示词、排期、自检结论一起给。

## 一、文件与目录

| 产物 | 作用 | 交付 |
|---|---|---|
| `pack.md` | 发布包源稿，按 `assets/pack-template.md` 结构写；图片位可带 `@素材id` | 工作文件，只留本地 |
| `media/` + `media_manifest.json` | 课件抽图、照片、视频帧与索引 | 工作文件 |
| `wechat.md` | 公众号正文单独一份，供 linter 检查 | 工作文件 |
| `xhs_notes.md` | 小红书笔记包源稿，每条以 `## 笔记 N｜xxx` 开头，供 `--collection` 与分篇构建 | 工作文件 |
| `发布包-{主题}.docx` | 公众号总包（已嵌图） | **必须** |
| `小红书-{主题}/01 篇名/01 篇名.docx` + `配图/` | 每条笔记一份 Word + 该篇全部配图 | **必须** |
| `reference-{主题}.xlsx` | 文献对照清单（含科学主张时必交）：论文、链接、原文相符句、社媒语句、候选参考方向、核对状态 | 科学内容**必须** |
| `references.json` | reference Excel 的结构化源清单 | 工作文件 |
| `lint.txt` | linter 原始输出，追加为 Word 附录 | 可选 |

**交付目录里不出现 .md**：源稿留在工作目录；交付只给 .docx、xlsx 与图片文件夹。

临时稿放工作目录，最终 docx 放主项目目录，文件名用「本课程发布包-{主题}」/「小红书-{主题}」或 `content-pack-{slug}.docx`。

## 二、Word 包必须有七块

1. **封面**：标题（本期主题）＋副标题「社媒发布包 · 公众号 + 小红书」＋主题/素材/生成日期/平台/自检结论＋团队与「内部文件，禁止外传」。
2. **目录**：五个部分。
3. **一、公众号发布包**：标题备选 2–3 条（≤64 字）、正文（五段式；图片位用「（图片：…）」且独占一行、上下空行；章节小标题以 `01/02/03` 编号且标题前后空行；开场方式注明四选一）、图片位清单表、作者与声明块（只写身份）、发布配套（群发通知、勾原创、时段、改动上限）；**不写摘要**。
4. **二、小红书笔记包**：3–5 条，每条含「推荐标题＋8 风格标题表（≤20 字）＋正文（篇幅按内容定，贴近 1000 字上限）＋封面＋配图顺序＋标签 3–6＋作者与声明＋建议发布」；总包内按条列出，**另按每条笔记一份 docx + 一个配图文件夹交付**（见 `references/xiaohongshu.md` 第 12 步）。
5. **三、图片清单**：每条笔记封面 / 公众号重点配图，先写「实拍怎么拍」（机位、主体、动作、光线）；拍不到才写截图/自绘做法，AI 生成只作最后备选且必须注明模型。
6. **四、发布排期**：表格，含日期/平台/内容/时间/备注；小红书每天 1 条、间隔均匀、黄金时段。
7. **五、合规、人感与素材自检结论**：`check_post.py`（能不能发）、`check_tone.py`（像不像人写的）、`check_media.py`（有没有 AI 图 / 来源是否写清）三条命令与结果、未解决项、人工确认项、warn 保留理由。
8. **六、文献对照清单**（含科学主张时必交）：`reference-{主题}.xlsx` 清单表——编号、对应平台 / 标题、社媒语句、匹配论文、原文链接、原文相符句、支持方式、候选参考方向、核对状态；正文 `[R#]` 与清单一一对应；附「发布前逐条核对原文」提醒。

## 三、图片清单怎么写

- **实拍**：主体 + 动作 + 机位 + 光线，例如「俯拍整张实验台，A 液沿壁倒入的侧面特写」。linter 的 TXT-022 会拦「（图片：xx）」少于 6 字的敷衍写法。
- **AI 生成提示词**：一段话写清「比例 + 画面主体 + 构图 + 光线 + 色调 + 质感 + 禁止项（无文字、无人脸）」。封面比例：小红书 3:4 或 4:5，公众号 16:9。
- 规范要求配图尽量不带文字、封面少用纯文字海报 → 提示词里明确「画面无文字」。
- 需要真实记录的内容（成果、学生、课堂）只能写实拍位，不拿 AI 图冒充；AI 只用于封面装饰图、示意图、氛围图。

**已有素材就直接嵌，不用写提示词**：从课件/照片/视频帧里选中的图，位子写成

```markdown
（图片：图注｜@p005-1）        ← 课件第 5 页第 1 张
（图片：图注｜@ph-02）          ← 第 2 张课堂照片
（图片：图注｜@vd-01f2）        ← 第 1 段视频的第 2 帧
```

构建时按 id 插入原图并生成「图 N｜图注」。只有确实没有素材的位置才保留 AI 提示词方案。
素材怎么抽、怎么配位见 `references/media-pipeline.md`。

## 四、字数与结构红线（与 linter 对齐）

| 项 | 公众号 | 小红书 |
|---|---|---|
| 标题 | ≤64 字（建议 ≤30） | ≤20 字（含 emoji 也不超） |
| 正文 | **≥2000 字**（不含图注、声明、标签），最佳 2000–2500，上限 5000 | 按内容量定，贴近 1000 字上限，超 1000 会被截断 |
| 图片位 | ≥4 处；一条图注独占一行，上下各空一行 | ≤15 处；图注同样独占一行、上下空行 |
| 章节 | ≥3 个小标题，均以 `01/02/03` 开头、标题前后各空一行 | 每帖 3 段以上，小标题前后各空一行 |
| 标签 | — | 3–6 个 |
| 其他 | 问好、实验章四要素、总结留空、结语、作者身份（不写姓名）；全文不出现任何学生姓名 | 钩子开头、互动结尾、封面建议、作者身份（不写姓名） |
| 人感 | `check_tone.py` error 0；套话开场/大词/升华不出现 | 第一人称、短句、具体踩坑；无「生活质感」式升华 |

**实验总结永远留空**（「（此处留空，由负责人补充）」），任何模型不代写。

**排版三条**：章节标题前后各空一行（`W-FMT-002` / `X-FMT-001`）；一条图注独占一行、上下各空一行（`TXT-025` / `TXT-026`）；公众号正文 ≥2000 字，统计不含图注、声明与标签（`W-BODY-001`）。

**开场不重样**：设问 / 提问 / 开门见山 / 现场细节四选一，小红书同一批由 `COL-004` 兜底查重。

## 五、构建与自检命令

```bash
# 0. 先把课件图片、课堂照片、视频帧抽出来（产出 media/ 与 media_manifest.json）
python scripts/extract_media.py --course 课件.pdf --photos ./课堂照片 --video ./课堂视频 --out ./media

# 1. 公众号与小红书分别落盘，先过 linter
python scripts/check_media.py -m media/media_manifest.json --no-ai
python scripts/check_post.py -p wechat -f wechat.md
python scripts/check_post.py -p xhs -f xhs_notes.md --collection

# 1.5 去 AI 味自检（只诊断不改写；两条报告拼成 lint.txt）
python scripts/check_tone.py -p wechat -f wechat.md
python scripts/check_tone.py -p xhs --dir ./小红书图文-文案

# 1.6 文献核对（科学内容）：正文 [R#] 与 references.json 一致性门禁
python scripts/check_references.py -f wechat.md -r references.json
python scripts/check_references.py -f xhs_notes.md -r references.json --strict
# 生成 reference 对照表（.xlsx；无 openpyxl 时加 --csv）
python scripts/build_reference_excel.py -i references.json -o reference-主题.xlsx

# 2. 机械错误自动修（化学式下标、mL、中文标点、图片括号）
python scripts/check_media.py -m media/media_manifest.json --no-ai
python scripts/check_post.py -p wechat -f wechat.md --fix --out wechat.fixed.md

# 3. 生成 Word（--lint 附检查报告；--manifest 按 @id 嵌图；--require-media 缺图即失败）
# 图先备好：extract_media.py 默认 200 dpi 整页渲染；polish_images.py -m media/media_manifest.json
# 做像素级美化（只调曝光/噪点/锐度，不生成）；构建器对显示宽度加 180 dpi 封顶。
python scripts/build_content_pack.py -f pack.md -o 发布包-主题.docx \
  --author "任课教师" --manifest media_manifest.json \
  --require-media --lint lint.txt

# 4. 小红书分篇：每条笔记一个文件夹（docx + 配图/）
python scripts/build_xhs_notes.py -f xhs_notes.md -o 小红书-主题 \
  --manifest media/media_manifest.json --author "任课教师" --require-media
```

交付前五件事：`check_post.py` 的 `error` 必须为 0；`check_media.py` 的 `error` 必须为 0（图片无 AI 生成，或已逐张标注模型）；`check_tone.py` 的 `error` 必须为 0、`T-021` 清零、其余 `warn` 逐条说明留不留；含科学主张时 `check_references.py` 无 error、reference Excel 与 `references.json` 一致，且「发布前逐条核对原文」提醒已写进自检块；打开 docx 确认封面、目录、表格、图片位都正常（构建日志应为 `images N/N · missing 0`），小红书每个文件夹里 docx 与配图张数一一对得上。

## 六、Markdown 写法约束（build_content_pack.py 的解析规则）

- `# 标题` → 封面标题；紧跟的 `- 主题：…` 若干行 → 封面信息块；`## ` → 部（自动分页、进目录）；`### ` / `#### ` → 小节。
- 表格用标准管道表，第二行必须是 `|---|` 分隔行，否则会被当普通段落。
- 「（图片：…）」「（视频：…）」整行会渲染成灰色斜体图片位。
- `**加粗**`、`` `代码` `` 支持；`>` 引用、``` 代码块``` 支持。
- 不要用一级标题当章节，一级标题只留一个。
