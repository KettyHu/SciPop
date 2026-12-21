# 发布前检查表

**In English.** Pre-publish checklists, one general and one per format: declarations, author identity, title and body limits, image count, tag hygiene, schedule spacing, and the tone items that apply everywhere. Items that a script cannot judge are marked for human confirmation.

按平台逐项打勾。任何一项不通过，先改再发。

## 通用（所有平台）

- [ ] 科学内容与课件一致：试剂、浓度、温度、时间、反应现象无改写错误
- [ ] 含科学主张的内容已过科学轨四轮检测（`science-track.md`），无源主张已删除或降级
- [ ] 每条科学主张挂 `[R#]` 编号，文末参考文献与编号对应
- [ ] 「研究表明 / 证明 / 数据显示」类引出结论的句子已挂引用；无引用处在自检块标 `[缺参考]` 并在清单建行
- [ ] 缺参考条目已给检索式 / 候选参考方向；未编造论文题录、链接、标识符或引文
- [ ] reference Excel 已随包交付：匹配论文、原文链接、原文相符语句、对应社媒语句、核对状态齐全
- [ ] **发布前逐条核对**：点开原文链接，把原文相符句与社媒语句逐字对照一致；`unverified` / `conflict` 已处置，`partial` 口径已降级
- [ ] 没有编造论文标题、链接、标识符（PMID/PMCID/DOI）或原文语句
- [ ] 没有编造未在课件或实验中出现的结论、数据、引文
- [ ] Doubtful scientific statements are in the "author pending-confirmation sheet" (location / original sentence / issue type / open question / suggested direction / candidate reference); the skill did not rewrite the factual layer directly
- [ ] Analogy and concept-explanation sentences passed the four questions (mapping / real features / boundary and counter-examples / accurate fallback); an accurate statement and boundary note follow the analogy
- [ ] Image pixels are enough: short side ≥720, width ≥1000 (`MED-007`); courseware pages are 200 dpi whole-page renders from `extract_media.py`, never a phone screenshot of the screen
- [ ] No picture was stretched: if the build log says `按原生像素收窄`, that image was too small — narrow it or re-extract
- [ ] Polish was pixel-only (`polish_images.py`: levels / white balance / denoise / sharpen); no upscaling, redraw, watermark removal or face removal, and no figure caption claims 「AI 生成」
- [ ] All images are real photos, courseware captures or own diagrams; `check_media.py` reports no error; any AI-generated image carries "AI 生成：<model>" in its caption and `ai_model` in the manifest
- [ ] Figures checked against the figure-accuracy list: labels and terms, structure and proportions, colour coding, scale and units, before-after, source and licence, caption wording, portrait privacy
- [ ] The author was asked whether to enable PubMed search; rows not enabled or without a connector stay `unverified` and are self-checked by the author before publishing
- [ ] Common pitfalls checked: correlation-as-causation, in-vitro extrapolation to humans, sensitivity / specificity mixing, dose wording, enzyme and pathway direction, single-case extrapolation, safety-conclusion extrapolation
- [ ] 图片版权清楚：网络图注来源，他人课件图已获授权或已替换
- [ ] 涉及他人肖像的照片已征得同意
- [ ] 涉及危险操作已加「请勿自行模仿/需专业指导」
- [ ] 已加水印（需要保护的素材）
- [ ] 错别字、团队名（Science Department / {机构}）核对无误
- [ ] **全文未出现任何学生姓名**（含讲课人、组员、演示者、署名），一律用身份或「一位同学」指代

## 小红书

- [ ] 标题 ≤20 字，含 emoji 后仍不超限
- [ ] 标题后没有推荐理由、没有「我最推荐」式点评，八条风格平铺
- [ ] **emoji 2–5 个，都在该在的位置**（分点开头／注意项），一处最多一个，标题最多 1 个；没有 🌈✨💫 连串，也不是一个都没有
- [ ] 篇幅按内容量定、贴近 1000 字上限而不注水，且未被平台截断
- [ ] 开头两行有钩子，不是从「大家好」开始的长铺垫
- [ ] 正文自然收尾，没有「评论区说说」「你猜」这类互动提示
- [ ] 封面为艺术/滤镜/精美成果图，不是纯文字海报
- [ ] 配图 ≤15 张，尽量不带文字
- [ ] 标签 3–6 个，含至少 2 个话题标签（#科普 #实验 #手工 #教程 #生活）
- [ ] 正文含作者身份「任课教师/助教/学生作者」（不写姓名）
- [ ] 发布时**勾选原创声明**
- [ ] 带知识产权与「不做广告/无商业合作」声明
- [ ] 发布时间设置在 19:00–23:00 或 8:00–9:30
- [ ] 当天发布不超过 2 条，与前一条间隔均匀
- [ ] 同一篇公众号内容已拆成 2–4 条，不是一次发完
- [ ] **每条笔记单独一份 .docx**，文件名与文件夹名一致（`01 篇名/01 篇名.docx`）
- [ ] **每条笔记一个文件夹，该篇文字与该篇全部配图都在里面**（`配图/` 编号连续、张数与正文一致）
- [ ] 交付目录里没有 .md 文件（md 只作构建源）
- [ ] `build_xhs_notes.py` 日志逐篇 `配图 n/n`，无「缺图」

## 微信公众号

- [ ] 标题 ≤64 字，建议 ≤20 字，概括可搜索
- [ ] emoji 只在正文偶尔用 0–2 个（如 ⚠️ 提示安全），标题与 `01/02` 章节号处一律不放
- [ ] 正文 ≥2000 字（不含图注、声明、标签；上限 5000 字）
- [ ] 五段齐全：问好 / 主题概括 / 课堂理论 / 课堂实验 / 结语
- [ ] 课堂理论按课件章节分小节，小标题以 `01/02/03` 编号开头，标题前后各空一行
- [ ] 开场是设问 / 提问 / 开门见山 / 现场细节之一，且与上期不同
- [ ] 没有单独写摘要段（已取消，分享卡片由平台截取正文首段）
- [ ] 实验部分含步骤、规范与注意事项、成果展示（多图）、实验总结
- [ ] 实验总结写清成功/失败原因、推论、解决方式
- [ ] 需要配图处已标「（图片：xxx）」，且一条图注独占一行、上下各空一行
- [ ] 结语有下期预告或互动引导
- [ ] 文末三段声明齐全（原创、知识产权、宣传属性）
- [ ] 发布时**勾选原创声明**（首次漏勾不可补）
- [ ] 发布前已确认标题不再需要大改（发布后仅 3 次、累计 9 字符）

## 视频号 / 抖音

- [ ] 标题有梗，不失实
- [ ] 标题或评论区注明「本课程课上拍摄」
- [ ] 封面清晰美观，第一帧模糊已换帧
- [ ] 开头 3 秒有画面钩子
- [ ] 每个源素材出一条独立短片，条数与素材数一致
- [ ] 模板 / 卡点取自客户端当期可用格式，剪辑点对齐节拍
- [ ] BGM 来自授权曲库，同批每条互不相同，无版权风险
- [ ] 标签 3–5 个
- [ ] 画面中无未授权肖像、无课件原文大段露出
- [ ] 科学字幕与课件一致；危险操作带「请勿自行模仿 / 需专业指导」

## B站

- [ ] 与公众号内容同步，图文转动态/视频转视频
- [ ] 简介写明「{机构}课堂记录」
- [ ] 转载内容标注来源

## 去 AI 味（三平台通用）

- [ ] 没有「直接放在这里」「一节课告诉你」「故事从这里开始」「答案藏在…里」这类伪诗意空镜句（T-021，必须清零）
- [ ] 开头 200 字内没有「随着…的发展」「在这个…的时代」「众所周知」
- [ ] 没有「首先/其次/最后」「一方面/另一方面」成组推进结构
- [ ] 抽象大词（赋能/闭环/抓手/维度/底层逻辑）不超过 2 个
- [ ] 「从本质上说」「不仅是…更是」「不是…而是」合计不超过 1 处
- [ ] 段尾没有升华（未来可期/无限可能/让我们…/意义所在）
- [ ] 没有宛如/画卷/交织/勾勒/绽放/彰显/赋予 这类装饰比喻
- [ ] 事实锚点够：数字+单位、年份、点位、页码（公众号每 100 字 ≥1 个）
- [ ] 至少一处「我/我们」，看得出谁在场、谁判断
- [ ] 没有整段只有抒情、没有新信息的段落（有就删）
- [ ] 没有指令腔：不写「一条条过」「给你们看」「别自己乱加」（T-023）
- [ ] 语气是暖的：感叹号、波浪线（～）、语气词（哦/啊/啦）、颜文字各留 1–2 处，没有连打「！！」
- [ ] 命令句已软化：「别/不要/必须」只留在安全提示，其余改成建议或第一人称做法
- [ ] 配图走原图：已跑 `python scripts/export_docx_images.py -d 成稿.docx -o 配图-原图`，发布拖文件，不从 Word 复制图片（复制会掉到屏幕分辨率）
- [ ] 已跑 `python scripts/check_tone.py -p <平台> -f 成稿.md`，error 0、T-021 清零；其余 warn 逐条判断并写明保留理由
- [ ] 没有为了「去味」重写句子、加比喻、加金句、加口头禅或网梗
- [ ] 科学表述逐字对齐课件，没有为了顺口改动数字、单位、试剂、温度、时间
- [ ] 没有为了去味编造经历、感官细节、对话、数据或评论
- [ ] 教学成组提问（「举证四问」）、引用、必要限定语已保留，没有被误删
- [ ] 问好/章节/图片位/视频位/实验总结留空/声明/作者身份一项没少

## 发布后

- [ ] 转发到团队群、年级群、朋友圈
- [ ] 仅对数据潜力好的内容做跨群/跨校扩散
- [ ] 发布后记录读者反馈（谁追问了哪个细节、哪段被引用），不追平台指标
- [ ] 评论区当天巡一遍，友好互动与科学讨论及时回复
