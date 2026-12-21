# SciPop

把一节科学课的课件、照片和上课记录，整理成一份可以发布的图文包：一篇公众号文章、几条小红书笔记、配图位置和检查报告。

**中文** · [English](#english)

项目主页：[kettyhu.github.io/SciPop](https://kettyhu.github.io/SciPop/)　第一次用可以先看：[docs/quickstart.md](docs/quickstart.md)

---

## 它能做什么

你把手头已经有的东西交给它：

| 你有的 | 可以是 |
|---|---|
| 课件 | 这节课的 PDF 或 PPTX |
| 照片 | 手机拍的实验、板书、学生作品 |
| 录像 | 一段操作或课堂录像（可选） |
| 文字记录 | 教研会纪要、课堂要点、以前发过的推文 |

它整理出一份 Word 文件（`pack.docx`），里面有六个部分：

| 部分 | 内容 |
|---|---|
| 1. 公众号文章 | 标题、正文、配图位置、作者署名、原创声明。正文按「问好 → 主题 → 开场 → 原理 → 实验 → 结语」来写 |
| 2. 小红书笔记 | 2–4 条，每条有推荐标题和 8 种风格的备选标题（≤20 字）、正文（200–800 字）、封面建议、配图顺序、3–6 个话题标签 |
| 3. 图片清单 | 每个配图位置该拍什么，可以用哪张已有素材 |
| 4. 发布排期 | 哪天发哪个平台、哪一篇 |
| 5. 检查报告 | 合规、语气、图片出处、文献四类检查的结果和修改建议 |
| 6. 素材清单 `media_manifest.json` | 每张图来自哪里：课件第几页、哪张照片、视频第几帧 |

只要其中一样也可以单独生成：`article` 只出公众号文章，`notes` 只出小红书笔记。

## 怎么用

### 方法一：装进 AI 助手（不用碰命令行）

1. 打开 [Releases](https://github.com/KettyHu/SciPop/releases)，下载最新的 `scipop-skill-v2.0.0.zip`
2. 解压，得到一个 `scipop` 文件夹（里面第一个文件是 `SKILL.md`）
3. 把这个文件夹放进助手存放技能的目录，然后重启助手

| 助手 | 放在哪里 |
|---|---|
| 豆包（办公模式） | `<User Data>\.doubao\agent_mode\workspace\.user_skills\scipop` |
| Claude Code | `~/.claude/skills/scipop` |
| 其他能读 `SKILL.md` 的助手 | 它自己的 `skills/` 目录 |

装好之后直接跟助手说：

> 这是我们这节化学课的课件和照片，帮我出一份公众号和小红书的发布包。

也可以说「把这份教研纪要整理成推文」「这篇稿子帮我过一下规范」「拆成小红书笔记」。

### 方法二：用命令行

需要 Python 3.9 或更新版本。检查和抽图只用 Python 自带的标准库；生成 Word 要装 `python-docx` 和 `Pillow`，从 PPTX 抽图要装 `python-pptx`。

```bash
git clone https://github.com/KettyHu/SciPop.git
cd SciPop

python cli/scipop.py doctor     # 检查环境，看目录和脚本齐不齐
python cli/scipop.py demo       # 用仓库自带的样稿跑一遍检查
python cli/scipop.py selftest   # 跑脚本自测，最后一行应为 all green
```

命令一览：

| 命令 | 作用 |
|---|---|
| `python cli/scipop.py media` | 从课件、照片、录像里抽图（PDF 默认 200 dpi 整页渲染），输出到 `media/` 并生成 `media_manifest.json` |
| `python cli/scipop.py polish` | 像素级美化：色阶 / 白平衡 / 降噪 / 锐化，只调像素不生成，原图保留 |
| `python cli/scipop.py lint` | 合规检查，78 条规则 |
| `python cli/scipop.py tone` | 语气检查，24 条规则，只提示不改写 |
| `python cli/scipop.py imagecheck` | 图片出处和分辨率检查，7 条规则 |
| `python cli/scipop.py refs` | 核对正文里的文献引用 |
| `python cli/scipop.py pack` | 把写好的 `pack.md` 生成完整的 Word 发布包 |
| `python cli/scipop.py article` | 把一篇公众号稿生成带图的 Word |
| `python cli/scipop.py notes` | 把小红书笔记生成每篇一个文件夹（Word + 配图）|
| `python cli/scipop.py exportimg` | 把 Word 里的图片按原文件导出 |
| `python cli/scipop.py upgrade` | 从原来的 PPTX 重新提取课件图，图片编号不变 |
| `python cli/scipop.py doctor` / `demo` / `selftest` | 环境检查 / 样例 / 自测 |

每个命令后面都可以加 `--help`，比如 `python cli/scipop.py lint --help`，会列出全部参数。

一次完整的流程：

```bash
# 1. 抽图：课件、照片、录像 → media/ 和 media_manifest.json
python cli/scipop.py media --course slides.pdf --course slides.pptx \
  --photos ./photos --video ./clip.mp4 --out ./media

# 2. 写稿：把 skill/scipop/assets/pack-template.md 复制成 pack.md 再填
#    正文里要放图的位置写成：（图片：图注｜@p001-1）

# 3. 检查
python cli/scipop.py lint -p wechat -f wechat.md
python cli/scipop.py lint -p xhs -f notes.md --collection
python cli/scipop.py tone -p wechat -f wechat.md

# 4. 生成 Word 发布包
python cli/scipop.py pack -f pack.md -o pack.docx --author "李老师" \
  --manifest media/media_manifest.json --require-media

# 5. 导出原图：发布时上传这些文件，不要从 Word 里复制
python cli/scipop.py exportimg -d pack.docx -o 配图
```

退出码有三种：`0` 全部通过，`1` 有警告（自己判断要不要改），`2` 有错误（改完再发）。

`--require-media` 的意思是：稿子里写了 `@p001-1`，就必须能在 `media/` 里找到对应的文件，缺图直接报错。不加这个参数时，缺的图会留一个灰色占位，并在附录里列出来。

## 发布前要满足的几条要求

下面是最常碰到的几条。规则写在检查脚本里，出错时会给出规则编号和改法。

| 项目 | 要求 |
|---|---|
| 公众号标题 | 不超过 64 字 |
| 公众号正文 | 不少于 2000 字（图注、声明、标签不算），建议 2000–2500 字 |
| 公众号结构 | 不写摘要；每章小标题以 `01` `02` `03` 开头，标题前后各空一行 |
| 小红书篇数 | 一次 2–4 条，一条只讲一个点 |
| 小红书标题 | 不超过 20 字，emoji 最多 1 个 |
| 小红书正文 | 200–800 字（平台上限 1000）|
| 图片 | 每条图注单独占一行，图注上下各空一行 |
| 署名 | 不出现学生姓名，只写身份（如「EBC 生化社」）|
| 开场 | 同一批稿子的开场要在设问、提问、开门见山、现场细节之间轮换 |

完整规则可以在 `skill/scipop/references/` 里看，或者运行 `python cli/scipop.py lint --list-rules`。

## 四类检查

| 检查 | 脚本 | 规则数 | 查什么 |
|---|---|---|---|
| 合规 | `check_post.py` | 78 | 标题和正文字数、原创声明、作者署名、配图密度、化学式下标、单位写法、标点、排期冲突、标签重复、段落过长等 |
| 语气 | `check_tone.py` | 24 | 套话开头、「赋能」这类空泛大词、强行升华、装饰性比喻、段落一样长、没有事实细节等。只提示，不改原文 |
| 图片出处 | `check_media.py` | 7 | 每张图有没有来源记录；AI 生成的图有没有在图注写模型名；分辨率够不够 |
| 文献 | `check_references.py` | — | 正文的 `[R#]` 能不能对上文献表；表里有没有还没处理完的 `unverified` / `conflict` 条目 |

检查只看文本和清单，不会改你的内容。`--fix` 可以自动修机械问题（化学式下标、单位大小写、标点、图注括号格式）。

**关于语气检查，有两点要说明：**

- 语气检查只能标出套话和空泛表达，不能保证稿子读起来自然。最终口吻主要还是取决于你调用的模型本身；在可以切换模型的 AI 平台上，建议换不同模型跑同一批素材，对比哪一版更自然。
- 语气是个比较复杂的问题，当前这版检查器只做诊断、不改写，输出生硬的地方仍会受模型本身限制。这部分以后可能继续完善。

还有一件容易出错的事：**从 Word 里复制图片，贴进编辑器会变模糊。** Word 文件里存的是图片原文件，但复制到剪贴板时给的是屏幕分辨率的截图。发布时请直接上传 `exportimg` 导出的原图。`--min-dpi`（默认 150）会在图片不够清晰时返回错误。

## 适合什么样的课

不限学科。只要这节课有课件、有照片，或者有一段课堂记录，就能用。

| 学科 | 可以放什么 |
|---|---|
| 生物 | 解剖照片、显微镜照片、遗传学课件 |
| 化学 | 滴定曲线、合成实验、安全培训材料 |
| 物理 | 误差分析、电路搭建、测量实验 |
| 地理 | 野外调查、天气记录、岩石标本 |
| 天文 | 观星活动、长曝光照片 |
| 工程 / 科创社团 | 制作过程、原型测试、比赛记录 |
| 文科、社科 | 课堂图片、素材 |

没有实验的课也能用，规则里没有要求必须有实验台或试剂。

## 它不会做的事

- 不会编数据。浓度、温度、产率、引文都必须来自课件或任课老师，没有的数字就留空。
- 不会替你写实验总结。模板里的「实验总结」栏是空的，由上过这节课的人自己写。
- 不会生成图片。它会写每个图位该拍什么，优先用真实照片、课件截图和视频帧。AI 生成图只能算例外，并且要在图注和素材清单里写明是哪个模型生成的。
- 不会帮你发布。它不登录平台、不保存账号信息、不读取平台数据，发布由你自己操作。
- 不会给流量建议。不写怎么涨粉、怎么上热门，`tools/policy_check.py` 会拦下这类措辞。

## 仓库结构

```text
SciPop/
├── cli/scipop.py                 # 命令行入口，上面所有命令都从这里进
├── skill/scipop/                 # 技能本体，Release 里的 zip 就是打包这个文件夹
│   ├── SKILL.md                  # 给 AI 助手看的说明：什么时候触发、怎么写、怎么交付
│   ├── references/               # 15 份规范文档：各平台写法、规则说明、图片与文献流程
│   ├── scripts/                  # 11 个脚本：检查、抽图、导出图片、生成 Word
│   ├── assets/pack-template.md   # 发布包模板
│   └── agents/                   # 助手配置文件（豆包、OpenAI）
├── docs/                         # quickstart 上手 / pipeline 流程 / comparison 对比 / versioning 版本规则
├── site/                         # 项目主页
├── examples/demo-lesson/         # 一篇示例稿和它应有的检查结果
├── tools/                        # package_skill.py 打发布包，policy_check.py 查措辞
├── .github/workflows/            # CI、GitHub Pages、自动发布
├── VERSION
├── CHANGELOG.md
├── DISCLAIMER.md
└── LICENSE
```

## 版本和更新

- 版本号只有一个来源：根目录的 `VERSION` 文件（当前是 1.4.1）。
- 每次改动都记在 `CHANGELOG.md`，中英双语。改动大小怎么对应 MAJOR / MINOR / PATCH，见 [docs/versioning.md](docs/versioning.md)。
- 推一个 `vX.Y.Z` 格式的标签，GitHub Actions 会自动从 `skill/scipop/` 打出 `scipop-skill-vX.Y.Z.zip` 挂到 Release。所以 Release 里的包和标签对应的源码是一致的。
- 提交说明的格式是 `type(scope): 中文摘要 / English summary`。

## 使用前请知道

- 这是一个独立项目，和微信、小红书、抖音、哔哩哔哩、微博、知乎，以及任何学校、社团、竞赛组织都没有关系。平台名称只用来说明产物发到哪里。
- 项目不登录平台、不保存账号信息、不调用发布接口、不抓取平台数据。发出去的内容由发布者负责，包括内容是否准确、图片使用是否经过同意、隐私和版权。
- 完整声明见 [DISCLAIMER.md](DISCLAIMER.md)。

## 关于 AI 参与

这个仓库的 README、`docs/`、`CHANGELOG.md` 和大部分代码，由维护者提出需求、AI 助手（豆包）起草初版，再由维护者实际运行、测试和修改。技能里的规则文本改自 EBC 生化社 2025 年底起使用的内部发稿规范。

## 来源和许可

SciPop 来自广州外国语学校 AP&AL 的 EBC 生化社（EcoBioChem Alliance）每周发推文时用的内部规范。公开版去掉了校名和单一学科的限制：机构名统一写成 `{机构}`，示例覆盖多个学科。

- 代码（`cli/`、`tools/`、`skill/scipop/scripts/`、`.github/workflows/`）：MIT
- 文档和规则文本（`skill/scipop/references/`、`assets/`、`docs/`、README）：CC BY 4.0，注明出处即可复用

细则见 [LICENSE](LICENSE)。

---

## English

SciPop turns the slides, photos, video and notes from one science lesson into a publishing pack: a WeChat article, a few Xiaohongshu notes, image slots and a check report.

Project home: [kettyhu.github.io/SciPop](https://kettyhu.github.io/SciPop/) · First time here? Read [docs/quickstart.md](docs/quickstart.md).

### What it does

Give it what you already have:

| You have | It can be |
|---|---|
| Slides | The lesson's PDF or PPTX |
| Photos | Lab work, the whiteboard, student work, taken on a phone |
| Video | A clip of the procedure or the class (optional) |
| Written notes | Meeting minutes, key points, a past article |

You get one Word file (`pack.docx`) with six parts:

| Part | What is in it |
|---|---|
| 1. WeChat article | Title, body, image slots, author line, originality statement. Body follows: greeting → topic → opening → theory → experiment → closing |
| 2. Xiaohongshu notes | Two to four notes. Each has a recommended title plus eight title options in different styles (≤20 characters), body (200–800 characters), a cover idea, image order and three to six hashtags |
| 3. Image list | What to shoot for each image slot, and which existing material can fill it |
| 4. Schedule | Which piece goes out on which platform, and when |
| 5. Check report | Results and suggested fixes from the compliance, tone, image and reference checks |
| 6. Media manifest `media_manifest.json` | Where each figure came from: a slide page, a photo file, a video frame |

Need only one piece? `article` builds the WeChat article alone; `notes` builds the Xiaohongshu notes alone.

### How to use it

#### Option 1: install it as an AI skill

1. Open [Releases](https://github.com/KettyHu/SciPop/releases) and download the latest `scipop-skill-v2.0.0.zip`.
2. Unzip it. You get one folder, `scipop`, with `SKILL.md` inside.
3. Put that folder into your assistant's skills directory and restart the assistant.

| Assistant | Where the folder goes |
|---|---|
| Doubao (office mode) | `<User Data>\.doubao\agent_mode\workspace\.user_skills\scipop` |
| Claude Code | `~/.claude/skills/scipop` |
| Any assistant that reads `SKILL.md` | Its own `skills/` directory |

Then just ask:

> Here are the slides and photos from this week's chemistry class. Make a WeChat article and a Xiaohongshu pack for me.

You can also ask it to turn meeting minutes into a post, check a draft before publishing, or split an article into Xiaohongshu notes.

#### Option 2: use the command line

Python 3.9 or newer. Checking and media extraction use only the standard library. Building Word files needs `python-docx` and `Pillow`; pulling figures out of a PPTX needs `python-pptx`.

```bash
git clone https://github.com/KettyHu/SciPop.git
cd SciPop

python cli/scipop.py doctor     # check the skill folder and scripts
python cli/scipop.py demo       # run the checks on a bundled sample
python cli/scipop.py selftest   # run the script self-tests; should end with all green
```

Commands:

| Command | What it does |
|---|---|
| `python cli/scipop.py media` | Extract figures from slides, photos and video into `media/` (PDF pages render at 200 dpi), and write `media_manifest.json` |
| `python cli/scipop.py polish` | Pixel-only clean-up: levels, white balance, denoise, sharpen. Nothing is generated, originals are kept |
| `python cli/scipop.py lint` | Compliance check, 78 rules |
| `python cli/scipop.py tone` | Tone check, 24 rules, reports only, never rewrites |
| `python cli/scipop.py imagecheck` | Image origin and resolution check, 7 rules |
| `python cli/scipop.py refs` | Check in-text references against the reference list |
| `python cli/scipop.py pack` | Build the full Word pack from `pack.md` |
| `python cli/scipop.py article` | Build a single WeChat article as a Word file with figures |
| `python cli/scipop.py notes` | Build one folder per Xiaohongshu note (Word file plus its images) |
| `python cli/scipop.py exportimg` | Export the pictures inside a Word file at their original bytes |
| `python cli/scipop.py upgrade` | Re-extract slide figures from the original PPTX, keeping their IDs |
| `python cli/scipop.py doctor` / `demo` / `selftest` | Environment check / sample run / self-test |

Every command accepts `--help`, for example `python cli/scipop.py lint --help`, which lists all its flags.

A full run looks like this:

```bash
# 1. extract media: slides, photos, video -> media/ and media_manifest.json
python cli/scipop.py media --course slides.pdf --course slides.pptx \
  --photos ./photos --video ./clip.mp4 --out ./media

# 2. write the draft: copy skill/scipop/assets/pack-template.md to pack.md and fill it in
#    an image slot in the text looks like: （图片：图注｜@p001-1）

# 3. run the checks
python cli/scipop.py lint -p wechat -f wechat.md
python cli/scipop.py lint -p xhs -f notes.md --collection
python cli/scipop.py tone -p wechat -f wechat.md

# 4. build the Word pack
python cli/scipop.py pack -f pack.md -o pack.docx --author "Ms. Li" \
  --manifest media/media_manifest.json --require-media

# 5. export original images: upload these files when publishing, do not copy from Word
python cli/scipop.py exportimg -d pack.docx -o images
```

Exit codes: `0` everything passed, `1` warnings (read them and decide), `2` errors (fix before publishing).

`--require-media` means every `@p001-1` in the draft must have a matching file in `media/`, or the build stops. Without it, a missing figure becomes a grey placeholder and is listed in the appendix.

### Rules to meet before publishing

These are the ones people run into most. The rules are enforced by the check scripts, which name the rule code and how to fix it.

| Item | Requirement |
|---|---|
| WeChat title | 64 characters or fewer |
| WeChat body | At least 2,000 characters (captions, statements and tags excluded); 2,000–2,500 works best |
| WeChat layout | No abstract; each section heading starts with `01`, `02`, `03`; one blank line before and after each heading |
| Xiaohongshu count | Two to four notes per run, one point per note |
| Xiaohongshu title | 20 characters or fewer, at most one emoji |
| Xiaohongshu body | 200–800 characters (platform limit 1,000) |
| Images | One caption per line, with a blank line before and after it |
| Byline | No student names, role only (for example "EBC") |
| Openings | Rotate between a rhetorical question, a direct question, the conclusion up front, and a scene detail across a batch |

The complete list is in `skill/scipop/references/`, or run `python cli/scipop.py lint --list-rules`.

### The four checks

| Check | Script | Rules | What it looks at |
|---|---|---|---|
| Compliance | `check_post.py` | 78 | Title and body length limits, originality statement, byline, image-slot density, chemistry subscripts, unit style, punctuation, schedule clashes, duplicate tags, overlong paragraphs |
| Tone | `check_tone.py` | 24 | Stock openers, vague filler words, forced uplift, decorative metaphors, paragraphs that all run the same length, drafts with no concrete detail. Reports only; never edits your text |
| Image origin | `check_media.py` | 7 | Whether each image has an origin record, whether AI-made images name their model in the caption, whether resolution is high enough |
| References | `check_references.py` | — | Whether every `[R#]` matches a row in the reference list, and whether any `unverified` or `conflict` row is still unresolved |

The checks read text and manifests; they never change your content. `--fix` repairs mechanical problems only: chemistry subscripts, unit capitalisation, punctuation, caption bracket format.

**About the tone check:**

- The tone check can only flag stock phrases and vague wording; it cannot guarantee a natural voice. How natural the draft sounds depends mainly on the model you call. On a platform that lets you switch models, run the same material through different models and compare the drafts.
- Tone is a hard problem. The current checker diagnoses only and does not rewrite; stiff phrasing may still come from the model itself. This part may be refined later.

One more thing people get wrong: **copying a picture out of Word and pasting it into an editor makes it blurry.** The Word file stores the original image, but the clipboard gets a screen-resolution bitmap. Upload the files written by `exportimg` instead. `--min-dpi` (default 150) returns an error when an image is not sharp enough for the size it is shown at.

### What subjects it works for

Any subject. If the lesson has slides, photos, or a written record, it can be used.

| Subject | What you can put in |
|---|---|
| Biology | Dissection photos, microscope images, genetics slides |
| Chemistry | Titration curves, synthesis labs, safety briefings |
| Physics | Error analysis, circuit builds, measurement labs |
| Earth science / geography | Field surveys, weather logs, rock samples |
| Astronomy | Observation nights, long-exposure photos |
| Engineering / STEM clubs | Builds, prototype tests, competition logs |
| Humanities / social studies | Classroom photos and other material |

Lessons without a lab work too. Nothing in the rules asks for a bench or a reagent.

### What it does not do

- It does not make up numbers. Concentrations, temperatures, yields and quotations come from the slides or the teacher; a missing number stays blank.
- It does not write the lab summary. That box ships empty and is filled in by the person who ran the lesson.
- It does not generate images. It says what to shoot for each slot and uses real photos, slide captures and video frames first. AI-made images are an exception and must name the model in the caption and in the manifest.
- It does not publish for you. It never logs in to a platform, stores account details, or reads platform data.
- It gives no reach advice. Nothing about growing followers or trending; `tools/policy_check.py` rejects that wording.

### Repository layout

```text
SciPop/
├── cli/scipop.py                 # command-line entry point for every command above
├── skill/scipop/                 # the skill itself; the release zip is this folder
│   ├── SKILL.md                  # instructions for the AI assistant: triggers, structure, delivery
│   ├── references/               # 15 reference documents: platforms, rule details, media and reference workflow
│   ├── scripts/                  # 11 scripts: checks, media extraction, image export, Word builders
│   ├── assets/pack-template.md   # publishing pack template
│   └── agents/                   # assistant manifests (Doubao, OpenAI)
├── docs/                         # quickstart / pipeline / comparison / versioning
├── site/                         # project home page
├── examples/demo-lesson/         # a sample article and its expected check results
├── tools/                        # package_skill.py (release zip), policy_check.py (wording guard)
├── .github/workflows/            # CI, GitHub Pages, release
├── VERSION
├── CHANGELOG.md
├── DISCLAIMER.md
└── LICENSE
```

### Versions and releases

- The version number lives in one place: the `VERSION` file at the repo root (currently 1.4.1).
- Every change is recorded in `CHANGELOG.md` in Chinese and English. How change size maps to MAJOR / MINOR / PATCH is in [docs/versioning.md](docs/versioning.md).
- Pushing a `vX.Y.Z` tag makes GitHub Actions build `scipop-skill-vX.Y.Z.zip` from `skill/scipop/` and attach it to the release, so the zip matches the tagged source.
- Commit messages follow `type(scope): 中文摘要 / English summary`.

### Before you use it

- This is an independent project. It is not connected to WeChat, Xiaohongshu, Douyin, Bilibili, Weibo, Zhihu, or any school, club or competition. Platform names only describe where the output is meant to go.
- The project never logs in to a platform, stores credentials, calls a publishing API, or scrapes platform data. Whatever you publish is your own content, and you are responsible for its accuracy, image consent, privacy and copyright.
- Full statement: [DISCLAIMER.md](DISCLAIMER.md).

### How AI was involved

The README, `docs/`, `CHANGELOG.md` and most of the code in this repository were drafted by an AI assistant (Doubao) at the maintainer's request, then run, tested and edited by the maintainer. The rule texts in the skill are adapted from the internal publishing guideline that EBC has used since late 2025.

### Credit and license

SciPop comes from the internal publishing guideline of EBC (EcoBioChem Alliance) at Guangzhou Foreign Language School AP&AL, written for its weekly posts. The public edition drops the school name and the single-subject focus: institution names are written as `{机构}` placeholders and the examples cover several subjects.

- Code (`cli/`, `tools/`, `skill/scipop/scripts/`, `.github/workflows/`): MIT
- Documents and rule texts (`skill/scipop/references/`, `assets/`, `docs/`, README): CC BY 4.0 with attribution

See [LICENSE](LICENSE) for details.
