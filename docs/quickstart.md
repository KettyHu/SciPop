# Quickstart · 十分钟从零到第一份发布包

Ten minutes from an empty folder to one Word pack. Commands are identical on Windows, macOS and Linux; only the path separator changes.
从空文件夹到一份 Word 发布包，大约十分钟。三个系统命令相同，只有路径分隔符不同。

## 0. Check the environment · 检查环境

```bash
git clone https://github.com/KettyHu/SciPop.git
cd SciPop

python cli/scipop.py doctor
python cli/scipop.py selftest
python cli/scipop.py demo
```

`doctor` prints the Python version, finds the skill folder, lists the scripts it ships and any optional imports. `selftest` must end with `all green`. `demo` lints a bundled sample and exits `0` unless a gate reports an error.

`doctor` 打印 Python 版本，检查技能目录、目录里的脚本与可选依赖；`selftest` 必须以 `all green` 结束；`demo` 用内置样稿跑门禁，只要没有 error 就返回 `0`。

Word building needs `python-docx` and `Pillow`. PPTX extraction needs `python-pptx`. The three gates need nothing outside the standard library.

出 Word 需要 `python-docx` 与 `Pillow`，抽 PPTX 图需要 `python-pptx`；三道门禁只用标准库。

## 1. Gather the raw material · 收齐原始素材

One class, three folders:

```text
week-12/
├── courseware/       # PDF and/or PPTX of the lesson
├── photos/           # phone photos, any orientation
└── clip/             # optional: a short video of the procedure
```

一个班一份材料，三个文件夹：`courseware/` 放课件 PDF 或 PPTX，`photos/` 放手机照片，`clip/` 放一段可选的操作录像。

No material at all? Write `notes.md` with three things you remember: what was demonstrated, what failed, what you changed next time. The pipeline runs on that alone.

完全没有素材也能开始：写一份 `notes.md`，记下「演示了什么、哪里失败了、下次怎么改」，整条流水线照样能跑。

## 2. Extract media · 抽素材

```bash
python cli/scipop.py media \
  --course week-12/courseware/lesson.pdf \
  --course week-12/courseware/lesson.pptx \
  --photos week-12/photos \
  --video week-12/clip/demo.mp4 \
  --out week-12/media
```

You get `week-12/media/` with page figures (`p001-1.png`), corrected photos (`ph-01.jpg`) and sampled frames (`vd-01f1.jpg`), plus `media_manifest.json`. Open a few and decide which carry theory, procedure, result and candid.

产出 `week-12/media/`（课件页图 `p001-1.png`、校正后的照片 `ph-01.jpg`、抽帧 `vd-01f1.jpg`）和 `media_manifest.json`。翻几张，决定哪些属于原理、步骤、结果、花絮。

## 3. Draft the pack · 写源稿

Copy `skill/scipop/assets/pack-template.md` to `week-12/pack.md` and fill the seven blocks. Two rules matter more than prose quality:

- a figure you want embedded is written `（图片：图注｜@p001-1）`;
- the `实验总结` block stays empty. You write it, not the model.

把 `skill/scipop/assets/pack-template.md` 复制成 `week-12/pack.md`，填七个区块。两条规则比文笔重要：要嵌的图写成 `（图片：图注｜@p001-1）`；`实验总结` 留空，由你写。

Slots without a source stay as `（图片：要拍什么）`. The builder lists them at the end, so whoever goes to shoot knows what is missing.

An id must point at a file that already exists in `media/`. The builder embeds that file, centres it and numbers the caption; it never draws or generates a picture. If you do make a cover with an image tool, save it into `media/` and give it an id, and it will be embedded like any classroom photo.

还没拍的图位写成 `（图片：要拍什么）`，打包时会在附录列出缺哪些，拍照的人照着补就行。id 必须指向 `media/` 里已经存在的文件：构建器只把那个文件居中嵌入并编号图注，不画图、不生成图。自己用图像工具做的封面，存进 `media/` 并给个 id，就能像课堂照片一样被嵌入。

## 4. Run the three gates · 过三道门禁

```bash
python cli/scipop.py lint -p wechat -f week-12/wechat.md
python cli/scipop.py lint -p xhs -f week-12/notes.md --collection
python cli/scipop.py imagecheck -m week-12/media/media_manifest.json
python cli/scipop.py refs -f week-12/wechat.md -r week-12/references.json
```

The image gate reads the manifest: every picture must say where it came from, an AI-made picture must name its model and carry an 「AI 生成」 caption, and low-resolution pictures are flagged. The reference gate matches every in-text `[R#]` against the reference manifest: a resolved row needs the paper, a working link and a verbatim matching sentence; `unverified` or `conflict` rows block delivery until handled.

图片门禁读 manifest：每张图都要说明来源，AI 图必须写模型名并在图注标「AI 生成」，分辨率不够会提示。文献门禁把正文每个 `[R#]` 编号对照文献清单：已核对条目必须有论文、可打开链接和逐字相符的原文语句；`unverified` / `conflict` 状态在处理完之前不能交付。

Read exit codes, not vibes: `0` pass, `1` warnings (judge each and record why you kept it), `2` errors (do not deliver). `--json` gives machine-readable output for a script.

看退出码，不看感觉：`0` 过，`1` 有 warn（逐条判断并写明保留理由），`2` 有 error（不交付）。`--json` 给脚本用的结构化输出。

## 5. Build the Word pack · 出交付包

```bash
python cli/scipop.py pack -f week-12/pack.md -o week-12/pack-week12.docx \
  --author "李老师" --manifest week-12/media/media_manifest.json \
  --require-media --lint week-12/lint.txt
```

`--require-media` fails the build if any `@id` has no file behind it. Without it, missing figures become grey placeholders and get listed in the appendix.

`--require-media` 让缺图的构建直接失败；不加则留灰色提示位，并在附录列出缺了哪些。

## 6. Publish, then archive · 发布与归档

The `.docx` is the archive artifact: article, note pack, prompts, schedule and gate report in one file. Keep it next to the manifest, so a later editor can trace every figure back to its page.

发布之后把 docx 和 manifest 放在一起留着。三个月后有人问「这张图哪来的」，答案在 manifest 里。

Publishing itself is manual, in your own account. SciPop does not log in, does not post, and does not read platform data.

发布动作由你自己在账号里完成。SciPop 不登录、不发布、不读取平台数据。

## Troubleshooting · 常见问题

| Symptom · 现象 | Cause · 原因 | Fix · 处理 |
|---|---|---|
| `skill/scipop not found` | `scipop.py` run from another directory | run from the repo root, or set `SCIPOP_HOME` |
| `ModuleNotFoundError: docx` | builders need `python-docx` | `pip install python-docx Pillow` |
| pack built but figures missing | `@id` not in the manifest, or `--require-media` off | check `media_manifest.json`, rerun with `--require-media` |
| linter exits `1` on a clean draft | a `warn` rule matched | read the code, decide, write the reason into the pack |

| 现象 | 原因 | 处理 |
|---|---|---|
| 提示找不到 `skill/scipop` | 在别的目录运行了 `scipop.py` | 回到仓库根目录，或设置 `SCIPOP_HOME` |
| `ModuleNotFoundError: docx` | 缺 `python-docx` | `pip install python-docx Pillow` |
| 打包成功但图没进去 | `@id` 不在 manifest，或没开 `--require-media` | 查 `media_manifest.json`，加 `--require-media` 重跑 |
| 干净的稿子却 exit `1` | 命中了某条 warn | 读 code，做判断，把理由写进发布包 |
