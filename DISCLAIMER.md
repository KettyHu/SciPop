# Disclaimer · 免责声明

Applies to the repository SciPop, its releases, its skill package and every file distributed with it.
本声明适用于 SciPop 仓库、其发布版本、技能包，以及随其分发的全部文件。

## 1. No affiliation · 与任何平台、机构无隶属关系

SciPop is an independent, non-commercial open-source project maintained by an individual. It is **not** affiliated with, authorised by, endorsed by, sponsored by, vetted by, or in any way connected with:

- Tencent or WeChat / 微信公众号 / 微信视频号;
- Xiaohongshu / 小红书 (Xingyin Information Technology);
- ByteDance, Douyin / 抖音, Bilibili / 哔哩哔哩, Weibo / 微博, Zhihu / 知乎, or any other social platform;
- any school, club, association, competition body (including HOSA), publisher or standards organisation.

It is also not a product of, nor an official tool of, any of the above. No partnership, approval, sponsorship or endorsement is claimed, implied or should be inferred from the mention of a platform name.

SciPop 是个人维护的独立、非商业开源项目。它与腾讯／微信公众号／视频号、小红书、字节跳动／抖音、哔哩哔哩、微博、知乎，以及任何学校、社团、协会、竞赛组织（含 HOSA）、出版或标准机构**均无隶属、授权、背书、赞助或审核关系**。文中出现平台名称仅用于说明输出格式，不构成任何合作、认可或推荐关系。

## 2. Names and marks · 名称与商标

Platform and company names in this repository are used only to say what a given output *is for*, in the ordinary descriptive sense. All trademarks, service marks, logos and brand assets belong to their respective owners. This repository contains no platform logo, no platform brand asset, no copied interface text, and no reproduction of a platform's proprietary rules, terms of service, review guidelines or internal documents.

仓库内出现的平台与公司名称，仅以描述性方式说明某份产物的用途。全部商标、服务标志、标识与品牌资产归各自权利人所有。本仓库不含任何平台标识、品牌素材、界面文案，也不复制任何平台的专有规则、服务条款、审核标准或内部文件。

The names "SciPop", "EBC" and "EcoBioChem Alliance" are not licensed for endorsement, and a fork must not present itself as the original project.

「SciPop」「EBC」「EcoBioChem Alliance」不授权用于背书；任何衍生版本不得把自己表述为原项目。

## 3. No platform access, no automation · 不接触平台、不做自动化

SciPop does not log in to any platform, hold any account credential, call any platform API for publishing, scrape any platform page, or read any platform analytics. It has no posting, scheduling, messaging or account-management capability. Every step that touches a platform is performed manually by the user, in the user's own account and session.

SciPop 不登录任何平台、不保存任何账号凭据、不调用任何平台的发布接口、不抓取平台页面、不读取平台数据。它没有发布、定时、私信或账号管理能力。所有涉及平台的操作都由用户在自己的账号与登录状态中手动完成。

## 4. No distribution advice · 不提供任何分发技巧

By design and by enforced policy, this repository contains no guidance on how content is ranked, recommended, distributed or promoted; no engagement tactics; no account-growth methods; no discussion of platform review behaviour. `tools/policy_check.py` fails the build if such wording enters the shipped files.

The project keeps only editorial rules that a teacher can defend on their own: length limits, declaration blocks, author identity, figure placement, tag hygiene, schedule sanity, and an image-provenance check. Those rules are the maintainer's own editorial standard, not a restatement of any platform's policy.

本仓库不包含任何关于排序、推荐、分发、推广的内容，也没有互动技巧、账号增长方法或对平台审核行为的讨论；一旦这类措辞进入产物，`tools/policy_check.py` 会让构建失败。项目中保留的只有教师自己能站得住的编辑规则：篇幅、声明、作者身份、图片位、标签规范、排期合理性与去模板化检查。这些规则是维护者自己的编辑标准，不是对任何平台政策的转述。

## 5. Your content, your responsibility · 内容与责任

Anything produced with SciPop is user-generated content. The user who publishes it is solely responsible for:

- factual accuracy of every number, quotation and conclusion;
- consent and image rights for photos and video of students, minors, colleagues or third parties;
- personal information and privacy obligations;
- compliance with the terms of service, community rules and advertising rules of whatever platform is used;
- copyright and academic-integrity obligations of their school or institution.

The project provides an editing and checking tool. It does not provide legal, medical, regulatory or platform-policy advice, and its rule set is not a guarantee that any post will be accepted, reviewed favourably, or left undisturbed by a platform.

用 SciPop 产出的任何内容都属于用户生成内容。发布者对以下事项负全部责任：数据、引语与结论的真实性；涉及学生、未成年人、同事或第三方的照片与视频的同意与肖像权；个人信息与隐私义务；所使用平台的服务条款、社区规范与广告规范；以及所在学校或机构的著作权与学术诚信要求。本项目提供的是编辑与检查工具，不提供法律、医疗、监管或平台政策意见；其规则集不构成任何平台一定会接受、推荐或不予处理的保证。

## 6. AI-generated material · AI 生成说明

This repository was built with an AI assistant (Doubao) working under the maintainer's direction. That covers:

- `README.md`, `DISCLAIMER.md`, `docs/`, `CHANGELOG.md` and the release notes: drafted by the assistant, then read and edited by the maintainer;
- most of `cli/`, `tools/`, the workflows and the skill package: drafted by the assistant, then run, tested and corrected by the maintainer;
- the rule texts and reference documents: rewritten by the assistant from the maintainer's own internal editorial guideline, which predates this repository.

The maintainer ran the self-tests, the policy check and the packaging check recorded in this repository, and corrected every failure those checks found before each release. Statements about other projects come from their public repositories as observed on the dates given; anything that could not be verified that way was left out rather than guessed.

本仓库在维护者主导下由 AI 助手（豆包）参与完成，范围包括：README、本声明、docs、CHANGELOG 与发布说明（由助手起草、维护者逐段核对修改）；`cli/`、`tools/`、工作流与技能包的主体（由助手起草、维护者运行测试并修正）；规则文本与参考文档（由助手依据维护者早于本仓库存在的内部编辑规范改写）。每次发布前，维护者运行仓库内的自测、政策检查与打包检查，并修掉检查发现的全部失败项。关于其他项目的数据取自其公开仓库在文中标注日期的观测结果；无法核实的说法一律不写。

## 7. No warranty, limited liability · 无担保、责任限制

The software and documents are provided "as is", without warranty of any kind, express or implied, including fitness for a particular purpose. To the maximum extent permitted by law, the maintainer and contributors are not liable for any loss arising from use of this repository, including lost drafts, rejected submissions, account action taken by a platform, or damage to a third party's rights.

软件与文档按「现状」提供，不附带任何明示或默示担保，包括对特定用途适用性的担保。在法律允许的最大范围内，维护者与贡献者不对因使用本仓库产生的任何损失负责，包括稿件丢失、投稿被拒、平台对账号的处理，或对第三方权利的侵害。

## 8. Takedown and contact · 联系与处理

If you hold rights to material referenced here and believe something infringes them, open an issue on the repository or contact the maintainer through GitHub. Claims are reviewed and material is removed or corrected where the claim holds.

若你认为本仓库引用的内容侵犯了你的权利，请在仓库开 issue 或通过 GitHub 联系维护者。核实成立的，相关内容会被删除或改写。
