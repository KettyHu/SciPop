# check_post.py v2.1 调用说明（给其他 AI / Agent / CI）

**In English.** Interface note for other agents and CI wanting to call `check_post.py` from outside the skill: the minimum invocation, the full flag table, what `--fix` will and will not touch, the JSON schema, exit codes, the 79 rules grouped, and the recommended way an agent should call it (run first, read the report, never claim a pass the linter did not return).

`scripts/check_post.py` 是《《科学课堂社媒发布规范》》的机器执行版。**纯 Python 标准库**，无第三方依赖，可直接复制到别的项目里用；规则、阈值、声明模板全部写在脚本内，不依赖本技能的对话上下文。

## 一、最小调用

```bash
python3 check_post.py -p wechat -f 推文.md          # 公众号单篇
python3 check_post.py -p xhs -f note.md             # 小红书单篇
python3 check_post.py -p xhs -f 笔记包.md --collection   # 一批笔记
python3 check_post.py -p auto --dir ./drafts --json --strict
cat note.txt | python3 check_post.py -p xhs -f -
```

`-p/--platform` 取值：`wechat`｜`xiaohongshu`｜`video`｜`bilibili`｜`auto`，同时接受中文别名（公众号／小红书／视频号／抖音／b站）。

## 二、参数全表

| 参数 | 作用 |
|---|---|
| `-f/--file` | 待检查文件；`-` 表示 stdin |
| `-t/--title`、`-b/--body` | 直接传标题/正文，覆盖文件解析 |
| `--collection` | 按「## 」切多篇，自动跳过"发布排期建议/封面方案/说明"章节 |
| `--dir` | 目录内所有 `.md/.txt` 批量检查 |
| `--json` | 输出机器可读 JSON（稳定 schema，见 §四） |
| `--strict` | warning 也算不通过（CI 用） |
| `--quiet` | 只打印一行结论 |
| `--suggest-footer` | 追加可粘贴的三类声明块 |
| `--fix` | 输出自动修复版（机械替换，不碰语义） |
| `--out PATH` | 把 `--fix` 结果写到文件 |
| `--report PATH` | 人类报告另存 `.md` |
| `--ignore CODES` | 忽略指定规则，逗号分隔 |
| `--list-rules` | 打印 79 条规则表 |
| `--explain CODE` | 单条规则：级别、说明、修法 |
| `--selftest` | 内置 7 用例 28 断言 |

## 三、--fix 的边界

只改这五类（改错也一定是对的）：半角图片/视频括号、ml/ML/°C、22 组化学式下标、数字与单位间空格、中文句里的 `, ; : .` 与冒号后空格。**字号、语气、删减、声明措辞一律不动**，避免把稿子改坏。

## 四、JSON schema（v2.1）

```json
{
  "tool": "scipop-check-post", "version": "2.1",
  "platform": "wechat", "source": "推文.md",
  "stats": {"title":"…","title_len":11,"body_len":2497,"cjk":0,"latin_words":0,
            "paragraphs":80,"sections":6,"image_slots":15,"video_slots":3,
            "emoji":0,"exclamations":0,"tags":0,"links":0},
  "summary": {"error":0,"warn":0,"info":0,"verdict":"PASS","strict":false,"exit_code":0},
  "issues": [{"code":"W-BODY-002","level":"warn","message":"公众号正文偏长",
              "fix":"压背景与花絮，保留实验章","evidence":"2612 字","section":""}]
}
```

合集模式额外有 `"mode":"collection"`、`"notes":[单篇对象…]`、`"collection_issues":[issue…]`。

## 五、退出码与判定

| 码 | 含义 |
|---|---|
| 0 | 无 error；`--strict` 下也无 warn |
| 1 | 有 error；`--strict` 下有 warn |
| 2 | 参数错误、文件不存在、无法解码 |

`verdict`：`FAIL`（有 error）／`WARN`（只有 warn）／`PASS`。

## 六、规则分组（共 79 条）

- `TXT-001…026` 通用 26 条：空稿、长段、重复句、emoji、感叹号、图片括号、单位混用、拉丁学名、绝对化、煽情、医疗功效、商业诱导、外链、声明缺失、强结论无出处、不文明语言、化学式下标、数字单位空格、中英标点、日期格式、图片位过简、图片位与正文挤在一行、图注前后缺空行、引号配对、数据口径。
- `W-*` 公众号 24 条：标题长度/风格/关键词、正文区间（≥2000，不含图注声明）、问好/主题/章节、实验章四要素、总结留空与代写、结语、配图数、章节配图、作者身份（只认身份不认姓名）、发布配套、转载来源、章节编号 `01/02/03`、章节标题前后空行。
- `X-*` 小红书 21 条：标题长度/钩子、正文区间、开头钩子、标签 3–6 与重复、配图 ≤15、互动引导、段落、外链、封面、配图素材、排期同日、发布时段、作者身份、小标题前后空行。
- `V-*` 视频 4 条：标题、拍摄归属、标签数、封面处理。
- `COL-001…004` 合集 4 条：标题重复、首行雷同、篇数、开场方式雷同。

v2.3 新增：`TXT-025`（图注与正文挤在同一行或一行塞多条图注，error）、`TXT-026`（图注前后缺空行，warn）、`X-FMT-001`（小红书小标题前后缺空行，warn）、`COL-004`（一批笔记开场方式雷同，warn）；`W-FMT-002` 扩为「章节标题前后缺空行」；`W-BODY-001` 升为 error、下限 2000 字（统计不含图注、声明、标签）。

完整表：`python3 check_post.py --list-rules`。

## 七、给 Agent 的推荐姿势

1. 生成稿 → 保存为 md → `--json` 跑一遍 → 只处理 `level=error` 的 issues → `--fix --out` 机械修正 → 再跑一遍确认 `summary.error==0`。
2. 小红书一批稿用 `--collection`，一次拿到每篇的字数、标签、封面与排期结论。
3 报告要给人看时用 `--report`，要进 CI 时用 `--strict --quiet`。
