# Versioning · 版本号与发布规则

> Every change lands in a release note, and the version number moves by how big the change is. This file is the rule; `VERSION` is the only version-number source of truth, and `CHANGELOG.md` records every change bilingually.

每次改动都要写进 release 变更记录；版本号按改动幅度递增。本文件是规则，`VERSION` 是唯一版本号事实源，`CHANGELOG.md` 用中英双语记录每一次变更。

## 1. SemVer 幅度 · Bump magnitude

版本号 `MAJOR.MINOR.PATCH`，一档一档升，一个 commit 只定一档，幅度按「本 commit 里最大的改动」定，不叠加。

| 位 · Slot | 何时升 · When to bump | 例子 · Examples |
| --- | --- | --- |
| **MAJOR** | 破坏性、不兼容改动：既有发布包格式、门禁退出码、规则 code、CLI 动词/参数、脚本输入输出契约变了，旧模板或旧脚本跑不通 | 门禁退出码重排；pack DOCX 区块结构调整；脚本对外 JSON 契约改字段 |
| **MINOR** | 向后兼容的新增：新门禁、新脚本、新参考文档、新 CLI 动词、新平台规则；老用法不受影响 | 文献门禁入仓；短视频流水线参考文档；新增 `refs` 动词 |
| **PATCH** | 向后兼容的修复与文档：错别字、措辞澄清、注释、样例微调、文档链接；无行为变化 | README 链接修正；指南页措辞；脚本注释补齐 |

English:

- **MAJOR** — breaking, incompatible changes: pack format, gate exit codes, rule codes, CLI verbs/flags, or script input/output contracts change so old templates or scripts no longer run.
- **MINOR** — backward-compatible additions: a new gate, script, reference document, CLI verb, or platform rule; existing usage keeps working.
- **PATCH** — backward-compatible fixes and docs: typos, wording clarifications, comments, fixture tweaks, doc links; no behavior change.

## 2. 每次改动的必做步骤 · Required steps per change

1. **跑检查 · Run the gates** (all green before continuing):
   ```bash
   python cli/scipop.py selftest
   python tools/policy_check.py
   python tools/package_skill.py --check
   ```
2. **改版本号 · Bump `VERSION`** by the magnitude in §1. `VERSION` is the single source of truth; do not hardcode another copy.
3. **写变更记录 · Add a changelog entry** at the top of `CHANGELOG.md`: version, date, and `Added / Changed / Fixed / Unchanged` sections in Chinese and English, naming the files that moved.
4. **同步面向用户的版本串 · Sync user-facing version strings** to match `VERSION`: `cli/scipop.py --version` (reads `VERSION`), the version number / download filename in `site/index.html`, every `scipop-skill-v*.zip` link in `README.md`, and the counts quoted next to 合规 / 语气 / 图片 in both. `python <scipop-update>/scripts/check_sync.py --stage public --offline` audits exactly these before the push.
5. **提交并发标签 · Commit and tag**: push `main`, then tag `vX.Y.Z` and push the tag. `release.yml` rebuilds and attaches `scipop-skill-vX.Y.Z.zip` to the release, so the download matches the tagged source.

## 3. 规则 · Rules

- 未发布、开发中的改动先记在 `CHANGELOG.md` 的 `## [Unreleased]` 段；发布时再落到版本号与日期。
  Work-in-progress changes go under `## [Unreleased]` in `CHANGELOG.md`; promote them to a numbered version with a date at release time.
- 标签不可变：发错的版本号不回收、不复用，下一档继续递增。
  Tags are immutable: a mistaken version number is not reused; bump to the next slot.
- 脚本自身的小版本（如 `check_post.py` 的 `VERSION = "2.1"`）是脚本内契约版本，不随仓库 SemVer 变动；只有脚本对外行为或契约变化才动它。
  Per-script `VERSION` strings are internal contract versions, not the repo SemVer; bump them only when that script's external behavior or contract changes.
- 打标签前不跳过三套检查；`release.yml` 也会在打包前再跑一次 `selftest` 与 `policy_check`。
  Do not skip the three checks before tagging; `release.yml` reruns `selftest` and `policy_check` before packaging.

## 4. 发布产物 · Release artifact

- 标签 `v*` 触发 `release.yml`：从 `skill/scipop/` 构建 `dist/scipop-skill-vX.Y.Z.zip`，单个顶层 `scipop/` 目录，挂到对应 release。
  A `v*` tag triggers `release.yml`, which builds `dist/scipop-skill-vX.Y.Z.zip` from `skill/scipop/` (single top-level `scipop/` folder) and attaches it to the release.
- 发版说明由 `tools/release_notes.py` 从 `CHANGELOG.md` 该版本条目生成，`release.yml` 用 `--notes-file` 发布；重推同一个 tag 时用 `gh release edit` 重写正文。没有该版本的条目，脚本退出 1，发版中止。
  The release body is generated from that version's `CHANGELOG.md` section by `tools/release_notes.py` and published with `--notes-file`; re-pushing a tag rewrites the body through `gh release edit`. No section for the version means exit 1 and no release.
- 下载包内容必须与标签源码一致；不要在打包后再改 `skill/` 内容而不升版本。
  The asset matches the tagged source; do not change `skill/` content after packaging without a version bump.
