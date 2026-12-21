---
name: scipop
metadata:
  display_name: "SciPop 科学课堂内容引擎"
description: 把任意科学学科（生物 / 化学 / 物理 / 地理 / 天文 / 环境 / 医学 / 工程等）的课件、实验照片、课堂录像、教研会议记录，一次生成「公众号长文 + 小红书笔记包 + 图片清单 + 发布排期 + 三重自检」的 Word 发布包；并从 PDF/PPTX 逐页抽图、把照片与视频帧落到「（图片：…）」位置直接嵌进 Word。内置两道机器门禁：合规 79 条（check_post.py）＋去 AI 味 24 条（check_tone.py，含伪诗意空镜句 T-021），只删空话、不重写句子、不动科学事实。小红书每条笔记单独一份 Word，配一个放齐该篇文字与该篇全部配图的文件夹；所有交付物一律 .docx，不交 Markdown。内容按双轨分流：科学轨（生物/化学/医学方向）做多轮概念检测、PubMed 文献核对并随包交付 reference Excel，发布前强制逐条核对原文与稿件一致；文学轨专注语言流畅性与诗意表达。课堂录像可按短视频流水线粗剪成竖屏短片（模板卡点、授权曲库、每条 BGM 不同）。也用于单平台改写、只起标题、发布前双检、把一节课整理成可复用的教学记录。触发词：社媒创作、做一期内容、出推文、公众号/微信推文/群发/长文、小红书/笔记/笔记包/起个标题/拆小红书、封面/标签/图片提示词、课件抽图/配图/素材对应、课堂记录/教研记录/会议记录转内容、能不能发/过一下规范、去AI味/太像AI/太空泛/不像老师写的、文献核对/reference/引用核对、短视频/剪短片/卡点/BGM、文学/诗意/文风。规范原文提示词已内嵌，直接执行、不要求粘贴；要 Word 交付用 build_content_pack.py，单篇公众号用 build_article_docx.py，小红书分篇用 build_xhs_notes.py，命令行统一入口见仓库根目录 cli/scipop.py。
---

# SciPop 科学课堂内容引擎

把任何一节科学课的原始材料——课件、实验照片、录像、教研会议记录——变成能直接发布的公众号长文和小红书笔记包，并保证两件事：**内容合规**、**读起来像人写的**。

这个技能最早是为广州外国语学校 EBC 生化社的《社媒运营规范》做的（KettyHu，2026-11-05），流程和规则在真实课堂里跑过一整年。现在把校名、单一学科和单一社团的绑定去掉，改成任何科学课堂都能用的版本：换掉机构名、署名、课程名即可，判断逻辑、字数红线、双门禁、抽图嵌图一条都不动。唯一不改的是**理论部分必须忠于课件**——这条不是风格问题，是科学传播的底线。

## English overview

SciPop turns the raw material of one science class into a publishable pack: a WeChat long-form article, two to four Xiaohongshu notes, image prompts, a publishing schedule, and a report from three rule engines. Input can be any subject (biology, chemistry, physics, earth science, astronomy, environment, medicine, engineering) and any shape of material: courseware, lab photos, a classroom video, or a teaching-research meeting record.

Triggers: "make a post for this lesson", "turn these slides into an article", "split this into Xiaohongshu notes", "check this before publishing", "does this read like AI", "turn the meeting minutes into a record".

Fixed structure: for WeChat, greeting → topic summary → theory by chapter → experiment (procedure, cautions, results with figures, lab summary) → closing. The lab summary stays empty for the person who ran the experiment to write.

Three machine gates:
- `scripts/check_post.py`, 79 compliance rules, exit 0/1/2 (length red lines, declarations, author identity, image slots, chemistry subscripts, units, punctuation, schedule, tags).
- `scripts/check_tone.py`, 24 tone rules `T-001`…`T-024`, diagnose only; the human score is advisory, not a release gate.
- `scripts/check_references.py`, reference gate: every in-text `[R#]` resolves to a manifest row; unresolved `unverified` / `conflict` rows block delivery until handled.

Deliverables are written into `assets/pack-template.md` and built with `scripts/build_content_pack.py` (full pack), `scripts/build_article_docx.py` (single article) or `scripts/build_xhs_notes.py` (one folder per Xiaohongshu note: a .docx plus every image that note uses). No Markdown is delivered; .md files stay as build sources. The repo-level entry point is `cli/scipop.py`.

Hard limits, enforced rather than suggested: no invented concentrations, temperatures, yields or quotations; no AI-written lab summary; declarations, author lines and image slots survive every rewrite pass; no advice about how platforms rank or distribute content. This skill is independent of every platform and holds no account credentials. See `DISCLAIMER.md` in the repository.

Chinese output is the default because the target formats are Chinese-language. The rule text itself stays Chinese; this overview exists so an English-speaking maintainer can see what the skill does without reading all of it.


## 先判断三件事

1. **平台**：小红书 / 微信公众号 / 视频号·抖音 / 哔哩哔哩。用户没说就默认公众号 + 小红书双平台，并说明假设。
2. **素材**：课堂 PPT/PDF、实验照片、往期推文、口述要点。没素材时先列需要用户补的清单，不要凭空编实验数据。
3. **任务**：从零写 / 把公众号拆成小红书 / 只起标题 / 发布前合规检查。

## 双轨分流：科学轨 / 文学轨

成稿前先判内容取向，两条轨可以在同一篇里协作：

| 轨道 | 适用 | 方法文件 | 准出 |
|---|---|---|---|
| **科学轨** | 一切可被论文 / 课件 / 实验记录证实或证伪的主张：机理、数值、物质、检测、安全、案例 | `references/science-track.md` | 四轮检测完成；文献清单齐全；`unverified` / `conflict` 已处置；发布前作者逐条核对原文 |
| **文学轨** | 叙事、回忆、团队文化、审美描写、诗意标题与结语、人文选题 | `references/literature-track.md` | 朗读流畅、句长交替、意象具体；装饰比喻与升华清零；不改科学事实 |

- 碰到科学主张的抒情稿，该主张单独回科学轨过检；抒情段让步于科学事实。
- 模型选择观察（文科同学反馈切换模型后文风更通畅）记录在文学轨 §4：作为个案待验证，技能规则不依赖任何厂商模型。

## 硬约束速查

| 项目 | 小红书 | 微信公众号 |
|---|---|---|
| 标题 | ≤20 字，可悬念，emoji 最多 1 个且与图/物对应 | ≤64 字，正经、概括、易搜索，不用 emoji |
| 正文 | 篇幅按内容量定，贴近平台上限 1000 字（不设 200–800 固定区间） | **≥2000 字**（不含图注/声明/标签），最佳 2000–2500，上限 5000 字 |
| 内容形态 | 图文/视频，避免长文 | 长文章，可开群发通知 |
| 结构 | 钩子开头 + 干货分点 + 互动结尾 | 五段式（见下） |
| 配图 | 少文字素材、课堂实拍，不宜 15 张以上 | 实验成果多图，正文标「（图片）」 |
| 图片素材 | **只收课堂实拍、课件/教材/文献截图、自绘示意**；AI 生成图默认不用，确需时图注写「AI 生成：模型名」+ manifest `ai_model`，不拿它当封面 | 同左 |
| 图片清晰度 | 课件页**不截屏、不抽压缩图**：`extract_media.py` 按 **200 dpi 整页渲染**（印刷用 `--pdf-dpi 300`），照片短边 ≥1000 px；Word 显示宽度按「原生像素 ÷ 180 dpi」封顶，**只收窄、不放大** | 同左 |
| 图片美化 | 只走 `polish_images.py` 的**像素级增强**（色阶/白平衡/降噪/锐化/饱和度），算「调整」不算「生成」；**禁止超分、补细节、重绘、去人**，manifest 记 `generated:false`，原图留在旁边 | 同左 |
| emoji 与语气 | 正文 2–5 个语义 emoji；感叹号、波浪线（～）、语气词（哦/啊/啦）、颜文字各留 1–2 处；不连打「！！」、不每段都撒 | 正文 0–2 个 emoji；感叹号克制、不用颜文字、不用「～」 |
| 原创声明 | 正文只写身份（不写姓名）+ 发布时勾原创 | 发布时勾原创，首次漏勾不可补 |
| 摘要 | 不写 | **取消**：不再单独成段，分享卡片由平台截取正文首段 |
| 姓名 | 全文不出现任何学生姓名（含讲课人、组员） | 全文不出现任何学生姓名（含讲课人、组员、署名） |
| 章节编号 | 小标题前后各空一行 | 每个章节小标题以 `01/02/03` 开头，标题前后各空一行 |
| 图片位排版 | 一条图注独占一行、上下各空一行 | 同左 |
| 发布节奏 | 每天 1 条，一天不超过 2 条 | 按周更节奏，避免同天堆多条 |
| 黄金时段 | 19:00–23:00，或 8:00–9:30 | 无强制，配合群发通知 |
| 去 AI 味 | 第一人称、短句、具体踩坑；**生成时就说人话**，成稿只删套话与伪诗意句 | 现场细节开场；小标题不同构；段尾不上价值；「未来可期/无限可能/直接放在这里/一节课告诉你」禁用 |
| 交付形态 | **每条笔记一份 .docx + 一个配图文件夹**（文字 + 该篇全部图） | 整篇 .docx + 图片内嵌；不交 Markdown |
| 图片交付 | 图一律**原字节**：文件夹里的原图或 `配图-原图/`（`export_docx_images.py` 导出）；发布拖文件，不从 Word 复制图片、不让编辑器再压一次 | 同左 |

公众号正文五段式：**问好 → 开场（设问 / 提问 / 开门见山 / 现场细节，四选一，同批不重复） → 课堂理论（按授课章节）→ 课堂实验（步骤 + 规范与注意事项 + 成果展示多图 + 实验总结）→ 结语（点评/总结 + 下期预告）**。实验总结要写清成功或失败的原因、合理推论和解决方式——这是教学记录区别于普通科普号的关键段落，不能省，也不能由 AI 代写。

## 默认交付：一份 Word 发布包（不是聊天里几段文字）

用户说「社媒创作」「这节课件出内容」「做一期」时，**默认一次交齐两个平台，并落成 Word**：

| 部分 | 内容 |
|---|---|
| 一、公众号发布包 | 标题备选 ≤64 字、五段式正文（≥2000 字；「（图片：…）」独占一行、上下空行；章节小标题 `01/02/03` 编号且标题前后空行；开场方式注明）、图片位清单表、作者与声明块（只写身份）、发布配套；**不写摘要** |
| 二、小红书笔记包 | 3–5 条，**每条单独一份 .docx + 一个文件夹**：文件夹内放该篇 docx 与 `配图/`（该篇用到的全部图片，按出现顺序编号）。每条内容：推荐标题 + 8 风格标题表（≤20 字）+ 正文 200–800 字 + 封面 + 配图顺序 + 标签 3–6 + 作者与声明 + 建议发布 |
| 三、图片清单 | 每条笔记封面 / 公众号重点配图：**实拍怎么拍**（优先）+ 截图/自绘说明；确需 AI 生成时给提示词，并在图注标「AI 生成：模型名」 |
| 四、发布排期 | 日期 / 平台 / 内容 / 时间 / 备注，小红书每天 1 条、间隔均匀、19:00–23:00 或 8:00–9:30 |
| 五、合规、人感与素材自检 | 合规（`check_post.py`）＋人感（`check_tone.py`）＋素材来源（`check_media.py`）三条命令与结果、未解决项、人工确认项 |
| 六、文献对照清单（含科学主张时必交） | `reference-{主题}.xlsx`：匹配论文、原文链接、原文相符语句、对应社媒语句、核对状态；正文挂 `[R#]` 编号；附发布前核对提醒 |

构建方式（源稿按 `assets/pack-template.md` 写；下文命令用 `python`，macOS/Linux 上写作 `python3`，同一套脚本）：

```bash
python scripts/check_post.py -p wechat -f wechat.md
python scripts/check_post.py -p xhs -f xhs_notes.md --collection
python scripts/build_content_pack.py -f pack.md -o 发布包-主题.docx \
  --author "任课教师" --lint lint.txt
# 小红书：每条笔记一个文件夹，内含该篇 docx 与该篇全部配图
python scripts/build_xhs_notes.py -f xhs_notes.md -o 小红书-主题 \
  --manifest media/media_manifest.json --author "任课教师"
```

**交付只给 .docx 与图片文件夹，不给 Markdown。** md 只在本地当构建源，不进交付目录；每条笔记的文件夹长这样：

```
小红书-主题/
  01 原理篇/
    01 原理篇.docx
    配图/01_ph-03_成品平铺（封面）.jpg …
  02 实验踩坑/
    02 实验踩坑.docx
    配图/…
```

完整字段、字数红线、图片清单写法、Markdown 解析规则见 `references/content-pack.md`。error 必须为 0 才能交付；`warn` 逐条判断并说明保留原因。

## 素材自动落地：抽图 → 配位 → 嵌图

用户只丢课件和一堆照片/视频时，不要再让他自己找图：

```bash
# 1. 抽：PDF/PPTX 按 200 dpi 整页渲染 + 照片转正去重 + 视频抽帧
python scripts/extract_media.py --course 课件.pdf --course 课件.pptx \
  --photos ./课堂照片 --video ./课堂视频 --out ./media

# 1b. 美化：像素级增强（不改尺寸、不生成、原图保留），manifest 自动改指 polished/
python scripts/polish_images.py -m media/media_manifest.json

# 2. 看：Read media/p001-1.png、media/ph-01.jpg，按「理论示意/操作过程/成果/花絮」配位

# 3. 写：图片位写成 （图片：图注｜@p001-1） 或 （图片：图注｜@ph-02）

# 4. 嵌：带 manifest 构建，缺图直接报错
python scripts/build_content_pack.py -f pack.md -o 发布包-主题.docx \
  --manifest media_manifest.json --require-media --lint lint.txt
```

- 抽不出的（纯文字页、矢量图表）就留灰色提示位，写清楚要拍什么/截哪一页，不拿不相干的图凑数。
- 视频不能嵌进 Word，只在「（视频：文件名）」注明，帧图（`@vd-01f1`）可当参考配图。
- 图注和图片绑定、居中排版，构建日志会打 `images 9/9 · missing 0`；详见 `references/media-pipeline.md`。
- **图要原样交出去**：`python scripts/export_docx_images.py -d 成稿.docx -o 配图-原图` 把成稿里的图按正文顺序导出成 `01.jpg / 02.png …`（字节与原图一致，不缩放、不重编码），并生成 `配图清单.md`。发布时**拖文件**进编辑器；**不要从 Word 里 Ctrl+C 图片再粘**——剪贴板给的是屏幕分辨率位图（12 cm 宽只有约 454 px），粘到公众号／小红书一定糊。

## 去 AI 味：口语化放在生成前，成稿只做减法

成稿必须过一遍「人感」，但**不做「诊断 → 改写」的流水线**。改写这一步会把话越改越假：为了不像模板，模型加比喻、加金句、把短句拼排比，结果比原稿更人机。方法收在 `references/human-signal.md`，规则做成脚本 `scripts/check_tone.py`（v1.4，24 条，T-001…T-024）。

```bash
python scripts/check_tone.py -p wechat -f 推文.md            # 单篇
python scripts/check_tone.py -p xhs -f 笔记.md               # 小红书
python scripts/check_tone.py -p xhs --dir ./小红书图文-文案   # 一批笔记，自动跳过排期/选题表
python scripts/check_tone.py -p wechat -f 推文.md --json --strict
```

- **先写对，再检查**：把 `human-signal.md` 的「生成前置 11 条」直接写进写作指令——第一人称、短句、每段一个新事实、具体到动作与数字、不给物拟人、不用空镜句、emoji 按语义少量、不用指令腔、语气可以暖。口语化在第一稿完成，不靠事后改。
- **成稿只做三种删除**：删套话（T-001/T-002/T-003）、删伪诗意空镜句（T-021：就直接放在这里 / 一节课告诉你 / 故事从这里开始 / 答案藏在…里）、删整段无信息的抒情。删不动就留着。
- **禁止的「去味」动作**：重写句子、换词求优美、加比喻、加金句、硬塞口头禅/网梗、把 emoji 当语气词连串撒（🌈✨💫）、加没发生的感官细节、打乱结构、动数字单位试剂温度时间。
- **科学表述优先于好听**：术语、浓度、时间、机理顺序与课件逐字对齐；宁可写得笨，不许写得漂亮而错。
- **准出**：`check_post.py` error 0；`check_tone.py` error 0 且 T-021 已清；其余 warn 逐条写「保留 / 已删」。人感分只作参考，不再作为门槛。
- **和合规分工**：`check_post.py` 管能不能发，`check_tone.py` 管有没有空话；结论并列报，例如 `合规 PASS（error 0/warn 2）· 人感提示 3 条（T-021 已清）`。

## 内置提示词：原文直取，不用复制

规范里的两条 AI 提示词已**逐字内嵌**在 `references/prompts.md` §1，一个字都没改。命中关键词就直接把原文当本轮指令执行，用户永远不需要再复制粘贴。

| 关键词/意图 | 平台 | 用哪条原文 | 配套流程 | 自检 |
|---|---|---|---|---|
| 社媒创作、出一期内容、课件给你了 | 双平台 | W-01 + X-01 + 笔记包 | `references/content-pack.md` | `-p wechat` / `-p xhs --collection` |
| 公众号、推文、写一篇推文、长文、群发、社课记录 | wechat | **W-01**（12 条原文） | `references/wechat.md` | `-p wechat` |
| 小红书、笔记、起个标题、标题、发布、风格标题 | xiaohongshu | **X-01**（原文一句） | `references/xiaohongshu.md` | `-p xhs` |
| 拆小红书、把推文拆成笔记 | xiaohongshu | 先 W-01 成稿，再用 X-01 起标题 | 两套流程串行 | `-p xhs --collection` |
| 视频号、抖音、B站 | video/bilibili | 规范无成文提示词 | `references/platform-specs.md` | `-p video` |
| 检查、能不能发、过一下规范 | 全平台 | 无（走规则） | `references/checklist.md` | 脚本直跑 |

**执行纪律**：取原文时 Read `references/prompts.md`，不许凭记忆重述；只替换 `{主题}` 占位，12 条条数与顺序不动；第 10 条"实验总结留空我来写"必须遵守，任何模型都不代写。

## 两个平台是两套流程，不要混

- **公众号**：1 篇长文（1500–2500 字）＋群发通知＋搜索型标题（≤64 字，如「香水的原理与制作」）＋实验章多图＋实验总结留空＋三类声明＋发布前勾原创（首次漏勾不可补）。**不写摘要**；章节小标题统一「01/02/03 章名」并逐章空一行；全文不出现任何学生姓名。详见 `references/wechat.md`。
- **小红书**：同一内容拆 3–5 条短帖（篇幅按内容定，贴近 1000 字上限）＋强封面（艺术/成果图，少用纯文字海报）＋钩子标题（≤20 字，8 风格各 1 条后推荐一个）＋标签 3–6＋正文只写身份「任课教师/助教/学生作者」不带姓名＋每天 1 条、19:00–23:00 或 8:00–9:30。详见 `references/xiaohongshu.md`。

## 生成流程

1. **读素材**：PDF/PPTX 先 `extract_media.py` 抽图抽文（PDF 文字层用 `pdftotext -layout`），照片按「理论示意 / 操作过程 / 成果展示 / 花絮」分类，后面直接分配位置。
2. **搭骨架**：公众号按五段式列小标题，每章标题写成「01 章名」「02 章名」并逐章空一行；小红书把同一篇拆成 2–4 条独立帖子，每条只讲一个点（如「原理」「实验步骤」「踩坑」「成品」）。
3. **填内容**：理论部分忠于课件，可改写但不改科学结论；网络用语少量；emoji 按平台量放（小红书正文 2–5、公众号 0–2），落在分点开头、注意项或互动句，不用装饰性符号；不煽情、不写不像学生说话的话。
4. **补图片位**：能配到真图的写成「（图片：说明｜@素材id）」，让脚本直接嵌图；还没素材的写「（图片：说明要拍什么）」，方便现场补拍。
5. **写标题**：小红书按 X-01 原文＋附件 1 的八种风格各给 1 条（≤20 字）并推荐一个；公众号给 2–3 条概括可搜标题（≤64 字）。
6. **去 AI 味**：写第一稿时就把 `references/human-signal.md` 的「生成前置 11 条」当指令（第一人称、短句、每段一个新事实、emoji 按语义少量、不用指令腔、语气可以暖），成稿后只做减法：删套话、删 T-021 伪诗意空镜句、删无信息段。跑 `python scripts/check_tone.py -p <平台> -f 成稿.md`，error 必须 0、T-021 清零，其余 warn 逐条判断并记录保留理由。不重写句子，不动事实、数字、术语、图片位、声明、留空总结。
7. **过合规**：套 `references/compliance.md` 的声明模板，逐项过 `references/checklist.md`。
7b. **文献核对（科学轨，含科学主张时必做）**：按 `references/science-track.md` 做四轮概念检测；先完成主张抽取、缺参考标记与候选方向脚手架，再**询问作者是否开启 PubMed 检索**——同意且连接器可用才走 MCP 检索匹配；拒绝或连接器不可用则留 `unverified` 走手动自查。落 `references.json`，跑 `python scripts/check_references.py -f 成稿.md -r references.json`；用 `build_reference_excel.py` 出 reference Excel。存疑表述进「作者待确认清单」，技能侧不改写事实层；类比 / 概念讲解句按 `references/concept-analogy-map.md` 过四问，配图按图片准确性清单核对。**发布前必须提醒作者**：逐条点开链接，把原文相符句与社媒语句逐字核对一致，再勾原创声明。文学性表达走 `references/literature-track.md`。
8. **机器三检**（合规 `check_post.py` v2.3：纯标准库、**79 条规则**、退出码 0/1/2、支持 --fix；人感 `check_tone.py` v1.4：**24 条规则**；素材 `check_media.py` v1.1：**7 条规则**，查 AI 图与低分辨率；配图 `export_docx_images.py` v1.0：把成稿里的图原样取出）：

   ```bash
   # 单篇：公众号
   python scripts/check_post.py -p wechat -f 推文.md
   # 单篇：小红书（标题单独传参时用 --title/--body）
   python scripts/check_post.py -p xhs -f note.md
   # 合集：一篇 md 里装了多条笔记，按「## 」自动切分
   python scripts/check_post.py -p xhs -f 笔记包.md --collection
   # 批量目录、JSON 输出、CI 严格模式
   python scripts/check_post.py -p auto --dir ./drafts --json --strict
   # 自动修机械错误（化学式下标、mL、中文标点、图片括号），另存修复稿
   python scripts/check_post.py -p wechat -f 推文.md --fix --out fixed.md
   # 人类报告另存、忽略个别规则
   python scripts/check_post.py -p xhs -f 笔记包.md --collection --report report.md
   python scripts/check_post.py -p xhs -f note.md --ignore X-COVER-002

   # 人感：单篇 / 一批（自带 24 条 T-* 规则）
   python scripts/check_tone.py -p wechat -f 推文.md
   python scripts/check_tone.py -p xhs --dir ./小红书图文-文案 --strict

   # 素材来源：AI 图必须标注；--no-ai 严格禁 AI
   python scripts/check_media.py -m media/media_manifest.json
   python scripts/check_media.py -m media/media_manifest.json --no-ai
   python scripts/check_media.py -m media/media_manifest.json --backfill  # 旧清单按 kind 补 origin

   # 配图：从成稿里原样导出，发布拖文件而不是从 Word 复制
   python scripts/export_docx_images.py -d SciPop发布包-主题.docx -o 配图-原图
   ```

   其他可用参数：`--platform`（含中文别名）、`--file`/`-`（stdin）、`--title`/`--body`、`--collection`、`--dir`、`--json`、`--strict`、`--quiet`、`--suggest-footer`、`--fix`/`--out`、`--report`、`--ignore CODE`、`--list-rules`、`--explain CODE`、`--selftest`（9 用例 39 断言）。完整调用契约见 `references/check-post-api.md`；人感脚本参数与 JSON schema 见 `references/human-signal.md`。

9. **出 Word**：把成稿填进 `assets/pack-template.md` 结构写成 `pack.md`，构建一份 .docx；`--lint` 把两份自检报告拼成的 `lint.txt` 附在文末。小红书另出「每条笔记一份 docx + 一个配图文件夹」。

   ```bash
   python scripts/build_content_pack.py -f pack.md -o 发布包-主题.docx \
     --author "任课教师" --manifest media_manifest.json --lint lint.txt
   python scripts/build_xhs_notes.py -f xhs_notes.md -o 小红书-主题 \
     --manifest media/media_manifest.json --author "任课教师"
   ```

10. **交付**：present_files 交出总包 docx 与小红书各篇文件夹（docx + 配图），聊天里只报「字数 / 合规结论 / 人感结论 / 未解决项 / 要人工确认的三件事」；用户明确要聊天里看全文时再贴正文。不交付 .md 源稿。

## 分平台要点

- **小红书**：封面优先艺术感/滤镜/精美海报，少用纯文字封面；多图时把最抓眼的成果图单独做封面引流（例：讲扎染污水，就用团队扎染成品图当封面）。标签从 `#科普 #实验 #手工 #教程 #生活` 里挑 3–6 个，再加平台推荐标签。可用定时发布；发布后修改宽松，可补改文案。
- **公众号**：标题兼顾搜索，例「香水的原理与制作」「鲁米诺实验预告」；正文从课件提炼，不整段照搬。发布后标题最多改 3 次、累计 9 个字符，正文一般不超过 120 字符改动，所以发布前把错别字和数字核完。
- **视频号/抖音**：账号未与公众号绑定，用成员个人号发，标题或评论区注明「本课程课上拍摄」；封面用第一帧，模糊就截清晰帧，要好看；标题可以有梗；BGM 和标签自选。课堂录像批量出竖屏短片的完整流水线（盘点素材、3 秒钩子、模板卡点、授权曲库、每条 BGM 不同、剪映 MCP 交接与自检）见 `references/short-video-editing.md`。
- **B站**：现阶段同步公众号内容，图文转动态、视频转视频。

## 合规底线

- 两大平台发布前**必须勾原创声明**；公众号首次未声明无法补声明，这是硬伤。
- 小红书正文注明作者身份，格式为「任课教师/助教/学生作者」，**不写姓名**。
- 稿件全文不出现任何学生姓名（含讲课人、组员、演示者、作者署名），一律用身份或「一位同学」这类表述指代。
- 固定带三类声明：知识产权（网络素材侵权必删、课件禁外传盗用、部分内容 AI 生成）、宣传属性（拓展兴趣、不做广告、无商业来往、教育交流）、素材水印（按需）。
- 转载只选官方认证、影响力大的公众号，如实标注转载来源，遵守平台规范。
- 评论区：友好交流可回复、点赞、置顶；科学讨论用真诚、科学、礼貌的语气；恶意评论先报老师，再按平台规则维权，未构成恶劣影响可讨论后不理。
- 禁止水军、骂战、不文明语言、违法信息传播——团队挂学校名号，出事会上升到学校层面。

## 参考文件

- `references/content-pack.md`：Word 发布包规格（七块结构、字数红线、图片清单写法、构建命令、Markdown 解析规则）。
- `scripts/export_docx_images.py`：从成稿 .docx 按正文顺序**原样导出配图**（不缩放、不重编码），产出 `配图-原图/` 与 `配图清单.md`（像素、显示宽度、有效 dpi、判断）；`--min-dpi`（默认 150）不达标返回 2，支持 `--json`、`--selftest`（9 条断言）。
- `scripts/check_media.py`：素材来源门禁 v1.1，**7 条规则**（MED-001…007，含 MED-007 低分辨率提示：短边 <720 或宽 <1000 会糊），查 AI 图是否写模型、图注是否标「AI 生成」、`origin` 是否合法；`--no-ai` 严格禁 AI，`--backfill` 按 `kind` 给旧清单补 `origin`；只读 manifest，不碰图片。
- `references/media-pipeline.md`：素材流水线（PDF/PPTX 抽图、照片转正去重、视频抽帧、按位配图、嵌图规则与版权自检）。
- `references/human-signal.md`：**去 AI 味内嵌版 v2**（口语化前置 8 条、事后三种删除、伪诗意空镜句清单、平台口径、误判豁免、准出四条）。
- `assets/pack-template.md`：发布包源稿模板，直接复制填空。
- `scripts/build_content_pack.py`：Markdown → .docx 构建器（封面、目录、分页、表格、灰色图片位、linter 附录、页码）。
- `scripts/build_article_docx.py`：**单篇**公众号文章 → 单份 .docx（整篇正文 + 真图嵌入 + 图注「图 N｜…」+ 页码），适合「不要发布包、只要整篇文章」的交付。
- `scripts/build_xhs_notes.py`：**小红书分篇交付**——合集 md 按「## 」切分，每条笔记出一个文件夹，内含该篇 .docx（正文 + 图片 + 图注 + 标签 + 声明）与 `配图/`（该篇全部配图，按出现顺序编号），支持 `--manifest`、`--require-media` 缺图即失败。
- `scripts/upgrade_media.py`：把已抽好的旧清单按页/片号对回原始 `.pptx`，**id 不变**只换文件，用来补救「从压缩 PDF 抽图」造成的糊图；`--dry-run` 先看会换哪几张。
- `scripts/extract_media.py`：课件抽图 / 照片转正去重 / 视频抽帧，产出 `media/` + `media_manifest.json` + 索引表。PDF **默认 200 dpi 整页渲染**（`--pdf-pages auto|all|none`、`--pdf-dpi 300` 用于印刷）；同目录有同名 PDF 时 pptx 失败自动回退到渲染。
- `scripts/polish_images.py`：**像素级美化 v1.0**（色阶 / 白平衡 / 暗部提亮 / 降噪 / 饱和度 / 锐化），`-m` 清单模式或 `-d` 目录模式，`--profile auto|photo|slide|frame|none`、`--dry-run`、`--overwrite`、`--revert`、`--selftest`（18 条断言）。**不生成、不超分、不裁切**，manifest 记 `generated:false` 与原图路径；彩色主导场景自动跳过白平衡。
- `references/platform-specs.md`：四类平台的完整规范、发布节奏、分享与数据分析方法。
- `references/prompts.md`：**规范原文提示词逐字版**（W-01 公众号 12 条、X-01 小红书标题一句、附件 1/2 实例原文、运行协议）。改动原文即失效。
- `references/wechat.md`：公众号全流程（W-01 驱动，标题/字数/实验章/声明/发布限制/常见硬伤）。
- `references/xiaohongshu.md`：小红书全流程（X-01 驱动，8 风格标题/拆条/封面/标签/排期/常见硬伤）。
- `references/compliance.md`：声明模板、转载话术、评论回复模板、原创质疑处置案例。
- `references/checklist.md`：公众号 / 小红书 / 视频发布前逐项检查表。
- `scripts/check_post.py`：v2.3 自检脚本，**79 条规则**（TXT 26／W 24／X 21／V 4／COL 4），支持单篇、合集、目录批量、JSON、严格模式、`--fix` 机械自动修。
- `scripts/check_tone.py`：v1.4 去 AI 味自检，**24 条规则**（T-001…T-024），查套话开场、抽象大词、假深刻、强行升华、伪诗意空镜句、符号堆砌、小红书通篇无 emoji、指令腔与硬否定扎堆等；只诊断不改写，退出码 0/1/2，支持 `--dir`、`--json`、`--strict`、`--selftest`（26 条断言）。
- `references/check-post-api.md`：给其他 AI / CI 的完整调用契约（参数表、JSON schema、退出码、规则分组、推荐姿势）。
- `references/science-track.md`：**科学轨**——生物/化学/医学方向多轮概念检测、PubMed 检索流程、引用落点、reference Excel 列定义、发布前原文核对强制提醒、生物高危清单；核查分工硬规则（只标记不改写事实）、类比复核、图片准确性核查、常见研究误区。
- `references/concept-analogy-map.md`：**概念与类比复核**——类比触发定位、追问式核查四问、高频概念 ↔ 常见误解 ↔ 科学修正对照表、类比使用规则。
- `references/literature-track.md`：**文学轨**——流畅性与诗意检查、句长交替与意象分寸；记录「切换模型后文风更通畅」个案观察及不依赖厂商模型的对策。
- `references/short-video-editing.md`：**短视频流水线**——素材盘点、3 秒钩子结构、模板卡点、授权曲库与每条不同 BGM、剪映 MCP 交接流程与成片自检。
- `scripts/build_reference_excel.py`：由 `references.json` 生成 reference 对照表（.xlsx，无 openpyxl 降级 .csv）。
- `scripts/check_references.py`：文献引用门禁 v1.0，核对正文 `[R#]` 与清单一致性、字段齐全、未处置状态；退出码 0/1/2，支持 `--json --strict --allow-pending --selftest`。

## 变更记录


- **2026-12-21（小红书改口径：标题理由与互动提示取消）**：八风格标题表之后不再写「我最推荐」与三四条理由，笔记正文不再用「评论区说说」这类低成本互动收尾；`X-CTA-001` 退役，门禁 79 → **78 条**（TXT 26／W 24／X 20／V 4／COL 4）。`xiaohongshu.md` 第 2、4 步与踩坑清单、`platform-specs.md` 正文要点、`pack-template.md`、`checklist.md`、`content-pack.md` 同步。
- **2026-12-21（小红书篇幅不再写死）**：拆条 3–5 篇、素材少就少发；字数不预设 200–800，动笔前先问作者这篇能讲多少，再贴近平台 1000 字上限写。`X-BODY-001` 降为 info（下限 150）、`X-BODY-002` 改判「贴近上限」（info，>950 提示），`X-BODY-003` 仍是 error（>1000 被截断）。
- **2026-12-20（SciPop 1.5.0 · 图糊在源头 + 像素级美化）**：成稿里的课件页发虚，查下来不是 Word 压的——docx 内嵌字节与 `media/` 完全一致，源图只有 `1600×900`（等于 80 dpi 渲染）。① `extract_media.py` 改为**整页渲染**：页面含 ≥20 字符文本或 ≥120 个矢量绘图时按 200 dpi 出 `pNNN-page.png`（16:9 页 `4000×2250`），页内有效 dpi <150 的内嵌图跳过并记 note；新增 `--pdf-pages auto|all|none`、`--pdf-dpi`；缺 `python-pptx` 或读取失败时**自动回退同目录同名 PDF**。② 新增 `scripts/polish_images.py`（v1.0，18 条断言）做**像素级美化**：EXIF 转正 → 灰世界白平衡（±12% 封顶，仅中性场景）→ 暗部提亮 → 自动色阶（`preserve_tone=True` 保色）→ 噪声超阈值才中值降噪 → 饱和度 +6% → UnsharpMask；slide 档只轻锐化。**不是生成**：不超分、不补细节、不重绘，manifest 写 `polish{generated:false}` 与 `polished{method:"… no generative model"}`，`--revert` 全部还原。③ 两个 Word 构建器加 **180 dpi 显示宽度封顶**（`photo_width` / `photo_width_cm`），像素不够就收窄并在日志列出「宽 800px → 显示 11.3 cm」。④ 文档：硬约束表加「图片清晰度」「图片美化」两行，`media-pipeline.md` 增设「抽图分辨率」「美化边界」两节，`checklist.md`、`content-pack.md` 同步；CLI 新增 `polish` 动词。踩坑记录：第一版对视频帧做逐通道 autocontrast + 灰世界，把化学发光的蓝光"校正"成整张偏红——彩色主导场景必须 `preserve_tone=True` 且跳过白平衡。
- **2026-12-11（SciPop 1.4.1 · 空行落到 Word）**：三个 Word 生成器补上段距——图片前 14 pt、图注后 18 pt、章节标题 20/10 pt（`####` 12/10 pt），发布包打开就能看到图注与正文之间的那道空行，不再只是 Markdown 里空着。

- **2026-12-11（SciPop 1.4.0 · 排版、篇幅、开场）**：四条硬规则。① **图注独占一行**——`TXT-025`（图注写进正文句子或一行塞多条，error）、`TXT-026`（图注前后缺空行，warn）；② **章节标题前后各空一行**——`W-FMT-002` 扩为前后都查，小红书新增 `X-FMT-001`；③ **公众号正文 ≥2000 字**——`W-BODY-001` 升 error，统计先剔除图注、声明与标签；④ **开场方式轮换**——设问 / 提问 / 开门见山 / 现场细节四选一，一批笔记由 `COL-004` 查重。`check_post.py` v2.3、79 条（TXT 26／W 24／X 21／V 4／COL 4）、9 用例 39 断言；`pack-template.md` 的样例改成新标准；`wechat.md` 注明 W-01 的 1000–2000 字为旧口径，以 2000 下限为准。
- **2026-12-09（SciPop 1.3.8 · 图别从 Word 复制）**：新增 `scripts/export_docx_images.py`（v1.0，9 条断言）——从成稿 docx 按正文顺序**导出原字节图片**到 `配图-原图/`，附 `配图清单.md`（像素、显示宽度、有效 dpi、判断）。docx 里存的本来就是原图，糊的是交付动作：Word 里 Ctrl+C 图片给的是屏幕分辨率位图，12 cm 宽约 454 px。`media-pipeline.md` 增设「把图原样交出去」，`checklist.md`、硬约束表同步；另校正过期条数（人感 24 条、素材 7 条）。

- **2026-12-09（SciPop 1.3.7 · 图片不糊）**：图片一律按原像素交付。`extract_media.py` 同目录有同名 `.pptx` 就优先用它（PDF 是压缩导出版，抽出来铺满版面会糊），照片按原始字节复制、不再重存 JPEG，视频帧按原生分辨率抽；新增 `scripts/upgrade_media.py` 把旧清单按页/片号对回原始 pptx（id 不变）；`check_media.py` v1.1 新增 `MED-007`（短边 <720 或宽 <1000 提示会糊），7 条规则、14 条断言；`build_xhs_notes.py` 重建前清空 `配图/`，不再留新旧两份。
- **2026-12-09（SciPop 1.3.6 · 语气别太硬）**：`T-020` 拆开 emoji 与感叹号，只抓 emoji 密度和连串「！！」，单个感叹号不再计入；`check_tone.py` v1.4、**24 条**、26 条断言；新增 `T-024`（info）「硬否定扎堆」——每 300 字超过 3 处「别／不要／不能／禁止」且不是安全操作句时提示，改法留余地。`human-signal.md` 生成前置扩到 11 条（英文摘要同步），允许感叹号、波浪线、语气词与颜文字，命令句只在安全提示保留；`SKILL.md`、`checklist.md` 同步。
- **2026-12-09（SciPop 1.3.5 · 指令腔）**：新增 `T-023`（warn）——`一条条过 / 逐条过 / 给你们看 / 别自己乱加 / 手把手教你` 这类指挥读者、复述步骤的说法；`check_tone.py` v1.3、23 条、20 条自测断言；`human-signal.md` 生成前置扩到 10 条（英文摘要同步），高危清单补一行；README／site／docs／CLI 条数 22→23。
- **2026-12-09（SciPop 1.3.4 · 图片不用 AI 生成的）**：发布用图改为「真实素材默认、AI 图例外且必须署名」。① 新增 `scripts/check_media.py`（v1.0，6 条 MED 规则）：`origin=ai` 必须写 `ai_model`、图注必须含「AI 生成」、`origin` 只认 `course/photo/video_frame/screenshot/diagram/ai`；旧清单缺字段给 warn 并提供 `--backfill` 按 `kind` 补齐；`--no-ai` 严格模式下任何 AI 图直接失败；自测 11 条断言。② `extract_media.py` 起写入 `origin`，新清单天生可查。③ 文档：`media-pipeline.md` 新增「图片来源口径」，`pack-template.md` 素材说明改为「未使用 AI 生成图片，如有则图注注明」、第三块从「图片提示词」改为「图片清单（先拍，拍不到才考虑生成）」，`checklist.md`、`xiaohongshu.md`、`content-pack.md`（交付四件事→五件事）同步；README／site／docs／CLI 加 `media` 动词。
- **2026-12-09（SciPop 1.3.3 · emoji 善用）**：① `check_tone.py` v1.2、**22 条**——T-020 改名「符号堆砌」（只抓每 200 字 >3 个），新增 T-022（info）「小红书正文 ≥100 字且 emoji 0 个」，只提示不拦截；自测 18 条断言。② 口径：小红书正文 2–5 个、标题 ≤1 个，公众号正文 0–2 个、标题不用；一处最多一个，放分点开头／注意项／互动句，禁止连串与无关装饰符号。③ `human-signal.md` 生成前置扩到 9 条（含英文摘要同步）、`xiaohongshu.md`、`checklist.md`、本文件硬约束表与流程同步；README／site／docs／CLI 的条数由 21 改 22。
- **2026-12-09（SciPop 1.3.2 · 分篇 Word + 配图文件夹 + 去 AI 味降级）**：① **小红书每条笔记一份 .docx**——新增 `scripts/build_xhs_notes.py`，合集 md 按「## 」切分，每条笔记一个文件夹（该篇 docx + `配图/` 全部配图，按出现顺序编号，`--require-media` 缺图即失败）；② **交付不再给 Markdown**，md 只作本地构建源，交付只给 .docx / .xlsx / 图片文件夹；③ **去 AI 味换路线**——`references/human-signal.md` 改 v2：口语化前置到生成指令、成稿只做三种删除、明确禁止重写句子/加比喻/加金句，科学表述以课件为准；`check_tone.py` 升 v1.1，新增 `T-021` 伪诗意空镜句（就直接放在这里 / 一节课告诉你 / 故事从这里开始 / 答案藏在…里，warn），规则 20 → 21，人感分退出准出门槛，自测 15 条断言全过；④ SKILL 的硬约束表、默认交付、构建命令、生成流程第 6/8/9/10 步、参考文件同步改写。

- **2026-12-09（SciPop 1.3.1 · 去摘要 + 匿名 + 章节编号）**：三条硬规则落地——① 公众号**取消摘要**：`pack-template.md`、`content-pack.md`、`wechat.md` 删除摘要段，分享卡片文案不再单独撰写；② **不出现任何学生姓名**：署名只留身份（`作者：任课教师`），正文提到学生一律用身份或「一位同学」，两个 build 脚本 `--author` 默认值改为不带姓名；③ **章节小标题必须 `01/02/03` 编号且逐章空行**：模板与 wechat 规范同步，`check_post.py` 升 v2.2 新增 `W-FMT-001`（缺编号，error）、`W-FMT-002`（章节前缺空行，warn），`W-AUTH-001` 改为只认身份关键词。规则总条数 73 → 75（W 组 22 → 24），自测扩到 8 用例 33 断言。

- **2026-12-01（生物准确性核查增强：分工硬规则 + 类比复核 + 图片核查 + 检索闸门）**：科学轨新增 §1.1 核查分工硬规则——技能侧只定位、分级、标记、给候选方向与保守口径建议，事实层不自动改写，存疑项全部进「作者待确认清单」由作者核实处置；§3.1 加交互闸门——先备脚手架再询问作者是否开启 PubMed 检索，拒绝或连接器不可用走手动自查；新增 §8 概念讲解与类比复核、§9 图片准确性核查、§10 常见生物研究误区指导。新文件 `references/concept-analogy-map.md`：类比触发定位、追问式核查四问、高频概念 ↔ 常见误解 ↔ 科学修正对照表。检查表补类比四问、图片清单、待确认清单、检索闸门与误区排查项。合规 73 条、人感 20 条口径未改动。

- **2026-12-01（SciPop 1.2.0 · 缺参考检测 + 文学补句建议）**：门禁新增 REF-008，对「研究表明 / 证明 / 数据显示」等引出结论却无引用的句子告警；对照表与清单新增 `suggested_reference` 候选参考方向；文学轨补「位置 + 缺什么 + 可加哪类句子」的补句建议；科学轨明确逐句覆盖全稿，技能侧检查不代替作者发布前复核。

- **2026-12-01（SciPop 1.1.1 · 版本制度）**：新增 `docs/versioning.md`，规定 MAJOR / MINOR / PATCH 版本幅度、每次改动必做步骤与打标签发布流程；CLI `--version` 改读 `VERSION` 文件，不再硬编码；站点版本号与下载文件名与 `VERSION` 同步；CHANGELOG 增加 1.1.1 条目与 `Unreleased` 占位。

- **2026-12-01（双轨分流 + 文献门禁 + 短视频流水线）**：新增科学轨 `references/science-track.md`（四轮概念检测、PubMed MCP 检索与纳入标准、引用落点、reference Excel 列定义、发布前逐条核对原文强制提醒、生物高危清单）与文学轨 `references/literature-track.md`（流畅性/诗意检查、模型文风观察记录与不依赖厂商模型的对策）；新增短视频流水线 `references/short-video-editing.md`（素材盘点、钩子结构、模板卡点、授权曲库、每条 BGM 不同、剪映 MCP 交接与自检）。脚本新增 `build_reference_excel.py`（reference 对照表生成）与 `check_references.py`（引用门禁，独立于 73 条合规与 20 条人感规则）；交付包新增「六、文献对照清单」，流程插入 7b 文献核对步。check_post.py 仍为 73 条、check_tone.py 仍为 20 条，条数未改。

- **2026-11-28（SciPop 1.0.0 · 公开通用版）**：把原 EBC 内部技能改造为面向所有科学学科的公开项目版——技能改名 `scipop`、机构与校名统一为 `{机构}` 占位、作者身份放宽到「任课教师/助教/学生作者」、示例不再默认生物化学；新增统一命令行 `cli/scipop.py`（doctor/demo/selftest/lint/tone/pack/article/media）与 release 打包脚本；清理所有平台分发技巧类表述，并由 `tools/policy_check.py` 长期拦截；规则自测全绿。
- **2026-11-28（去 AI 味内嵌）**：并入 Human Signal 与 avoid-ai-writing 的方法，新增 `references/human-signal.md`（六层诊断、本课程高危清单、三档强度、平台口径、五维准出与一票否决）与 `scripts/check_tone.py`（20 条 T-* 规则、稳定性证据/改法、`--dir` 批量、JSON schema、selftest）；SKILL.md 增加「去 AI 味」章节、生成流程第 6 步与「合规 + 人感」双检；硬约束速查补平台口径；发布包「五、合规自检」改为双检结论。

- **2026-11-28（单篇文章 docx）**：新增 `scripts/build_article_docx.py`，把一篇公众号 md 直接构建成整篇文章 docx（支持「（图片：图注｜@素材id）」嵌图、图注编号、居中按比例定宽、`--manifest`/`--require-media` 缺图拦截），补上「只要整篇文章、不要七块发布包」的交付形态。

- **2026-11-28（素材自动嵌图）**：新增 `scripts/extract_media.py`（PDF 逐页抽图、PPTX 逐片抽图、照片 EXIF 转正与去重、视频抽 3 帧）与 `references/media-pipeline.md`；`build_content_pack.py` 支持 `（图片：图注｜@素材id）` 直接嵌图、图注绑定、`--manifest` 与 `--require-media` 缺图拦截；SKILL.md 增加「抽图→配位→嵌图」流程与依赖说明。

- **2026-11-25（发布包版）**：新增「社媒创作 → Word 发布包」默认交付：`assets/pack-template.md` 七块结构、`references/content-pack.md` 规格、`scripts/build_content_pack.py`（封面/目录/分页/表格/图片位灰斜体/lint 附录/页码），小红书笔记包、图片提示词、排期、自检一次出齐；description 扩充「社媒创作 / 笔记包 / 图片提示词 / Word」触发词。

- **2026-11-25（脚本 v2.1）**：`check_post.py` 扩充到 73 条规则，新增不文明语言、化学式下标、数字单位空格、中英标点、日期格式、图片位过简、引号配对、数据口径、公众号发布配套/转载来源/章节配图/标题关键词、小红书封面/配图素材/排期同日/发布时段/作者身份/标签重复、视频封面等；新增 `--fix`（5 类机械替换）、`--out`、`--report`、`--ignore`；自测扩到 7 用例 28 断言；新增 `references/check-post-api.md` 对外契约文档。
- **2026-11-25（修订）**：撤销 P01–P10 衍生注册表，`references/prompts.md` 改为**规范原文逐字版**（W-01 公众号 12 条原文、X-01 小红书标题原文、附件 1 八风格实例、附件 2 扎染实例结构锚点）；新增 `references/wechat.md` 与 `references/xiaohongshu.md` 两套独立平台流程；SKILL.md 增加"关键词→原文提示词→平台流程"触发分发表，明确公众号与小红书处理方式不同。
- **2026-11-25**：`scripts/check_post.py` 升级 v2.0（47 条规则、稳定 code、退出码约定、`--collection` 多篇切分、平台差异化声明要求、`--selftest` 16 条断言）；SKILL.md 增加"内置提示词（免复制）"章节与新脚本用法。
- 科学事实校核习惯沿用：色素/反应机理写错一次就是硬伤，拿不准时查课件原文并在文末标注待核。
