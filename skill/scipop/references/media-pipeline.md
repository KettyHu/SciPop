# 图片/视频素材流水线（课件抽图 → 笔记配图 → Word 嵌图）

**In English.** The media pipeline: what extraction can and cannot do, one-time dependencies, the `extract_media.py` invocation, how the model assigns figures to slots by looking at them, the `（图片：说明｜@id）` syntax, building the Word file with figures, and a 30-second manual check before delivery.

解决的是最费时间的一步：课件里的图、手机里的课堂实拍，怎么落到稿子里对应的「（图片：…）」位置上。

## 能做什么、不能做什么

| 素材 | 能自动做 | 做不到 / 需要人 |
|---|---|---|
| PDF 课件 | 逐页抽内嵌位图，标页码 | **PPT 导出的 PDF 是压缩版**（45 MB 的 pptx 能导成 2.5 MB），图只有原像素的几分之一，抽出来铺满版面就糊；有 .pptx 一律用 pptx |
| PPTX 课件 | 逐张幻灯片抽图片形状，标页号 + 幻灯片标题 | 组合形状已递归；SmartArt/图表按图形对象，需截图 |
| 课堂照片 | 统一转正（EXIF 旋转）、去重、按文件名猜分类、读拍摄时间 | 哪张配哪段要人（或模型看图）判断 |
| 课堂视频 | 列清单、读时长、每段抽 3 帧（12%/45%/78%） | Word 不能内嵌播放，视频只能写「（视频：文件名）」+ 帧图做参考 |

**版权与肖像**：抽出来的课件图属团队内部资料，外发前确认授权；学生正脸照片要征得同意（规范要求）。网络图必须注明来源。

## 图片来源口径（先定这条，再谈排版）

发布用的图只收三种：**课堂实拍**、**课件/教材/文献截图**、**自己画的示意图**。AI 生成图**默认不用**——读者点进来是想看你们真的做了什么，不是看一张不会出错但也没发生过的图。

确实需要的例外（例如根本拍不到、画不出的机制示意）：

1. 图注必须写「AI 生成：{模型名}」，读者第一眼就能看到；
2. manifest 里 `origin: "ai"` 且 `ai_model` 写同一个模型名；
3. 交付说明里单独列一行，写清哪几张、什么模型、为什么只能生成；
4. 不拿 AI 图当封面，也不拿它冒充实拍或课件。

机器检查（只读清单，不碰图片本身）：

```bash
python scripts/check_media.py -m media/media_manifest.json          # AI 图必须标注
python scripts/check_media.py -m media/media_manifest.json --no-ai  # 严格：出现任何 AI 图即失败
python scripts/check_media.py -m media/media_manifest.json --backfill  # 旧清单按 kind 补 origin
```

`origin` 取值：`course`（课件）、`photo`（实拍）、`video_frame`（视频帧）、`screenshot`（网页/文献截图）、`diagram`（自绘）、`ai`。旧清单没这个字段会报 `MED-004 warn`，`--backfill` 按 `kind` 推导补齐，不猜图片内容。

## 〇、环境依赖（一次性）

```bash
python -m pip install python-docx pymupdf python-pptx pillow imageio-ffmpeg
```

缺库时的降级：没有 pymupdf 时 PDF 抽图不可用（PPTX 也走不了，改用另存 PDF 后人工截图）；**没有 python-pptx 时脚本自动改用同目录同名 PDF 做整页渲染**，仍然出图，只是少一层「原始位图」；没有 imageio-ffmpeg 且系统无 ffmpeg 时，视频只列清单、不抽帧，脚本会提示。`check_post.py` 只用标准库，永远可跑；`polish_images.py` 只要 Pillow。

## 一、抽素材：`extract_media.py`

```bash
python scripts/extract_media.py \
  --course 课件.pdf --course 课件.pptx \
  --photos ./课堂照片 --video ./课堂视频 \
  --out ./media
```

产出：

- `media/`：`p012-1.png`（第 12 页第 1 张）、`s07-1.png`（第 7 张幻灯片第 1 张）、`ph-01.jpg`（照片）、`vd-01f1.jpg`（视频帧）
- `media/media_manifest.json`：id、来源文件、页码/片号、尺寸、sha1、分类、拍摄时间，供构建脚本解析（默认写在 `--out` 目录里，跟着素材走）
- `media/media_index.md`：给人看的索引表

规则：

- **原图直通**：照片按原始字节复制，除非 EXIF 方向需要转正（转正另存 PNG，无损），**不重采样、不二次压缩**；课件图取 pptx 里的原始位图，不做缩放。
- 视频帧按视频原生分辨率抽，不再缩到 960 px。
- 小于 160 px 的图标默认丢弃（`--min-px 240` 可调高）；同一张图重复出现只留一份并计数。
- `--course 课件.pdf` 而同目录有同名 `.pptx` 时，脚本自动改用 pptx 并提示——这一步能救回一倍的清晰度。
- 已经抽过的旧清单可以补升：`python scripts/upgrade_media.py --manifest media/media_manifest.json --pptx 课件.pptx`，id 与页码不变，只把文件换成原图。

## 一之一、抽图分辨率：图糊的第一个原因

课件页发虚，九成不是 Word 压的，是源图本身就小。真实案例：一份 30 页课件的成稿里 8 张课件页全是 `1600×900`，按 14.5 cm 放进 docx 算出约 280 dpi，看着够——其实是 **80 dpi 截屏**（`1440/72×80`），字边必然是软的。核对过 docx 内嵌字节与 `media/` 里完全一致，Word 没有二次压缩。

PDF 里有两类东西，对应两种抽法：

| 抽法 | 拿到什么 | 什么时候用 |
|---|---|---|
| 抽内嵌位图 | 作者当年粘进 PPT 的那张压缩 JPEG，常见 600–1200 px | 整页就是一张照片的页（扫描页、实拍图） |
| **整页渲染**（默认） | 页面原样重绘，200 dpi → 16:9 页面 `4000×2250`，矢量文字锐利 | 有文字、图表、箭头的讲课页 |

内建规则（`extract_media.py`）：

- 页面文本 ≥20 字符或矢量绘图 ≥120 个，在 `--pdf-pages auto`（默认）下整页渲染成 `pNNN-page.png`。
- 页内某张内嵌位图的有效 dpi <150 → 跳过，日志记「整页渲染里已经有了」。有效 dpi = 像素宽 ÷（该图页面宽度 pt ÷ 72）。
- 印刷或封面大图用 `--pdf-dpi 300`（`6000×3375`，单张 2–4 MB）；只要原始位图用 `--pdf-pages none`；`all` 表示每页都渲染。
- 手机实拍短边别低于 1000 px，低了重拍；脚本不靠放大救清晰度。

> 已知限制：PowerPoint 导出的 PDF 里，带发光/软边的形状可能被写成「白底矩形 + 软遮罩」，MuPDF 渲染时遮罩没生效，标题或按钮后会留白框。遇到这种页改从 PowerPoint 直接「另存为图片」，或换 PDFium 渲染。
- 课件要真正清晰，2026-12-21 验证可行的次序是：**先把 PPT 自带的字体装上，再让本机 PowerPoint 导出**。Canva 一类工具会把字体嵌进 pptx（`ppt/fonts/*.fntdata`），那是 EOT 外壳：去掉开头 182–254 字节的 EOT 头（长度 = 文件长 − `FontDataSize`，header 偏移 4 字节）就是标准 TTF，拷进 `%LOCALAPPDATA%\Microsoft\Windows\Fonts` 并写 `HKCU\Software\Microsoft\Windows NT\CurrentVersion\Fonts` 即可。字体到位后 PowerPoint COM `Slide.Export(path, "PNG", 4000, 2250)` 导出的页面与设计稿一致（鲁米诺课件实测 8 页平均色差 1.2–1.9/255，无白带、无换字）。
- 反过来，缺字体时两条路都会坏，别拿它们的输出当交付：PDF 导出会把带软遮罩的白色形状拍平成实心白块（讲义里那次是标题后面一条白纸带），PowerPoint 导出则直接换字体（粗黑体 → 宋体，字距也变）。
- 视频帧别做色调拉伸：暗场提亮和自动色阶一起上，绿色蓝光会被拉成刺眼的青白，不再是实验里那束光。`polish_images.py` 的 `frame` 档因此只提亮 + 锐化。

## 一之二、美化图片：`polish_images.py`（只调像素，不生成）

```bash
python scripts/polish_images.py -m media/media_manifest.json --dry-run   # 先看会做什么
python scripts/polish_images.py -m media/media_manifest.json             # 处理并改指 polished/
python scripts/polish_images.py -d ./课堂照片 --out ./课堂照片/polished    # 没有清单时
python scripts/polish_images.py -m media/media_manifest.json --revert    # 全部退回原图
```

工序，全部确定性、按顺序：

| 步骤 | 做什么 | 边界 |
|---|---|---|
| EXIF 转正 | 手机竖拍不再躺倒 | 只在内存里转，写出的文件已正 |
| 白平衡 | 灰世界，单通道最多 ±12% | **只在 photo 档且画面接近中性（R/G/B 均值极差 ≤30）时做**；彩色光主导的画面自动跳过 |
| 暗部提亮 | photo γ0.96、frame γ0.97 | slide 档不做 |
| 自动色阶 | 只对 photo，`preserve_tone=True`，三通道同一条曲线 | 逐通道拉伸会把彩色场景拉偏色；frame 干脆不做 |
| 降噪 | 噪声指标 >2.0 才做，中值 3×3 混合 55–60% | 干净图不动，免得糊细节 |
| 饱和度 | photo +4% | frame / slide 都不动：暗场里的蓝光一拉就变青白 |
| 锐化 | UnsharpMask：photo 90%/r1.2、frame 80%/r1.0、slide 60%/r0.8 | 不给文字边加白边 |

**这不是 AI 生图**：没有扩散模型、没有超分、没有补细节、没有重绘、没有去人。像素只是被重新分配了对比度和锐度，画面内容没有多出任何东西。

- 尺寸不变，成品写进 `media/polished/`，原图留在 `media/` 根目录；重复执行不叠加工序，`--overwrite` 才从原图重跑。
- manifest 每条记 `polish{version, profile, actions[], generated:false, source}`，顶部记 `polished{version, at, count, method:"… no generative model"}`，另出 `polished/polish_report.json`。
- 所以这些图**不要**标「AI 生成」：`origin` 不变，`check_media.py` 也不会把它当 AI 图。
- 只能救曝光、噪点、轻微虚焦；没有像素的地方救不回来——重抽（`--pdf-dpi 300`）或重拍才是正解。

## 二、看图配位：由模型做，脚本不做

抽完先 `Read` 几张图（`p001-1.png`、`ph-01.jpg` 这类路径直接可看），按四类归位：

1. **理论示意图** → 公众号理论章、小红书「原理篇」
2. **操作过程** → 实验章步骤之间
3. **成果展示** → 实验章成果段、小红书封面候选（最抓眼的一张）
4. **花絮/合影** → 结语、团队记录向笔记

判断标准：能解释紧邻那段文字的才放；同一张图不要在两处重复；封面优先选色块大、对比强、不带文字的实拍。

## 三、写进稿子：`（图片：说明｜@id）`

```markdown
（图片：PPT 第 5 页扎染过程图，捆扎、浸染、拆线三步｜@p005-1）
（图片：各组成品平铺，蓝白对比强｜@ph-02）
（图片：成品对比实拍｜@vd-01f1）
```

- 竖线前是图注（会印在图下方「图 N｜…」），竖线后 `@` 接 manifest 里的 id，也可直接写文件名（`@IMG_0102.jpg`）。
- 不写 `@id` 的「（图片：…）」仍是灰色排版提示，适合还没拍到、需要现场补拍的位。
- id 写错或素材缺失：构建时保留灰色提示并标「缺图 @xxx」，`--require-media` 下直接退出码 3，逼着补齐再交付。
- `@vd-01` 这种指向视频原片的引用不能嵌 Word（只认图片格式），会降级成灰色提示；要图就用帧 `@vd-01f1`。

## 四、构建 Word：带图交付

```bash
python scripts/build_content_pack.py -f pack.md -o 发布包-主题.docx \
  --manifest media_manifest.json --require-media --lint lint.txt
```

- 图片按位置插入，居中，图注在下方；竖图 9.5 cm、方图/4:3 12 cm、16:9 课件截图 14.5 cm，不跨页断裂（图注与图绑定）。
- 构建日志会打 `images 9/9 · missing 0`；`9/9` 说明所有配图位都落到了真图。
- **显示宽度有 180 dpi 上限**：`photo_width` / `photo_width_cm` 先按比例定宽，再用「原生像素 ÷ 180 dpi × 2.54」封顶（不低于 6 cm）。像素不够就收窄，日志打 `! N 张图按原生像素收窄了显示宽度` 并逐条列出 `宽 800px -> 显示 11.3 cm`。看到这行说明那张图本来就不够大——收窄保证不糊，但更好的做法是回去重抽或重拍。

小红书另有分篇交付：**每条笔记一个文件夹，文字与图放在一起**，谁拿到哪篇就直接发哪篇。

```bash
python scripts/build_xhs_notes.py -f xhs_notes.md -o 小红书-主题 \
  --manifest media/media_manifest.json --require-media
```

- 合集按「## 笔记 N｜…」切分，每条产出 `NN 篇名/NN 篇名.docx` + `NN 篇名/配图/`。
- 配图按正文出现顺序编号命名（`01_ph-03_成品平铺（封面）.jpg`），文件名带素材 id，方便回头找原图。
- 该篇用到的图**全部**复制过去，不共享全局 `media/`：文件夹拷走即可单独发布。
- 日志逐篇打 `配图 6/6`；任一篇缺图会列出 id，`--require-media` 直接失败，不许带着缺图交付。

## 五、把图原样交出去（发布用图）

成稿 docx 里存的是**原图字节**：构建时 `add_picture(path, width=Cm(...))` 只改显示宽度，不缩放、不重编码。糊的不是文件，是**交付方式**：

| 做法 | 结果 |
|---|---|
| Word 里选中图片 Ctrl+C，粘进公众号／小红书编辑器 | 剪贴板给的是**屏幕分辨率位图**，12 cm 宽的图只剩约 454 px，一定糊 |
| 从 `media/` 或笔记的 `配图/` 文件夹**拖文件**进编辑器 | 原字节上传，和源图一样清 |
| `export_docx_images.py` 从成稿导出后再拖 | 同上，且顺序和图注对得上，适合整包交付后回头取图 |

```bash
python scripts/export_docx_images.py -d SciPop发布包-主题.docx -o 配图-原图
python scripts/export_docx_images.py -d 成稿.docx -o 配图-原图 --min-dpi 200 --json
```

- 产出 `配图-原图/01.jpg`、`02.png`…（按正文出现顺序）与 `配图清单.md`（像素、显示宽度、有效 dpi、判断）。
- 有效 dpi = 像素 ÷（显示宽度 ÷ 2.54）。低于阈值（默认 150）就退出码 2，提醒「源图太小」或「显示宽度给太大」，仍会导出，不拦交付。
- 同一张图在文中出现两次只导一次，清单里标「与第 N 张同一文件」。
- 只读 docx，不改原稿；Word 正开着这份文件也能跑。

## 六、交付前自检（人工 30 秒）

- [ ] 每张图都能解释它上面那段文字，不是「看着好看就放」
- [ ] 图注没有暴露学生全名、班级、成绩等隐私
- [ ] 课件图没有整页截到校徽以外的内部信息（未公开数据、教师批注）
- [ ] 同一张图没有在公众号和小红书重复当封面
- [ ] 视频位写清了文件名，视频号发布时对应上传
- [ ] 课件页是整页渲染（`pNNN-page.png`，200 dpi）而不是屏幕截图；manifest 里没有短边 <1000 px 的课件页
- [ ] 美化过的图在 `media/polished/`，manifest 有 `polish.generated:false`；图注没有误写「AI 生成」
- [ ] 构建日志没有「按原生像素收窄」以外的缺图警告
- [ ] `check_media.py` 无 error；没有任何未标注的 AI 图，封面不是 AI 图
- [ ] 没有 `MED-007` 低分辨率提示：短边 ≥720、宽 ≥1000，放大到版面宽度不糊
- [ ] 已跑 `export_docx_images.py` 出 `配图-原图/`，发布用这些文件（拖进去），不是从 Word 复制图片
- [ ] 图注里没有「示意图」三个字糊过去——示意图也要能对上课程件的机制
