# 图片/视频素材流水线（课件抽图 → 笔记配图 → Word 嵌图）

**In English.** The media pipeline: what extraction can and cannot do, one-time dependencies, the `extract_media.py` invocation, how the model assigns figures to slots by looking at them, the `（图片：说明｜@id）` syntax, building the Word file with figures, and a 30-second manual check before delivery.

解决的是最费时间的一步：课件里的图、手机里的课堂实拍，怎么落到稿子里对应的「（图片：…）」位置上。

## 能做什么、不能做什么

| 素材 | 能自动做 | 做不到 / 需要人 |
|---|---|---|
| PDF 课件 | 逐页抽内嵌位图，保原始分辨率，标页码 | 纯文字页没有图；矢量图形（图表、曲线）抽不出位图，需截页 |
| PPTX 课件 | 逐张幻灯片抽图片形状，标页号 + 幻灯片标题 | 组合形状已递归；SmartArt/图表按图形对象，需截图 |
| 课堂照片 | 统一转正（EXIF 旋转）、去重、按文件名猜分类、读拍摄时间 | 哪张配哪段要人（或模型看图）判断 |
| 课堂视频 | 列清单、读时长、每段抽 3 帧（12%/45%/78%） | Word 不能内嵌播放，视频只能写「（视频：文件名）」+ 帧图做参考 |

**版权与肖像**：抽出来的课件图属团队内部资料，外发前确认授权；学生正脸照片要征得同意（规范要求）。网络图必须注明来源。

## 〇、环境依赖（一次性）

```bash
python -m pip install python-docx pymupdf python-pptx pillow imageio-ffmpeg
```

缺库时的降级：没有 pymupdf 时 PDF 抽图不可用（PPTX 也走不了，改用另存 PDF 后人工截图）；没有 imageio-ffmpeg 且系统无 ffmpeg 时，视频只列清单、不抽帧，脚本会提示。`check_post.py` 只用标准库，永远可跑。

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

规则：小于 160 px 的图标默认丢弃（`--min-px 240` 可调高）；同一张图重复出现只留一份并计数；照片统一转 JPEG、修正方向。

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

小红书另有分篇交付：**每条笔记一个文件夹，文字与图放在一起**，谁拿到哪篇就直接发哪篇。

```bash
python scripts/build_xhs_notes.py -f xhs_notes.md -o 小红书-主题 \
  --manifest media/media_manifest.json --require-media
```

- 合集按「## 笔记 N｜…」切分，每条产出 `NN 篇名/NN 篇名.docx` + `NN 篇名/配图/`。
- 配图按正文出现顺序编号命名（`01_ph-03_成品平铺（封面）.jpg`），文件名带素材 id，方便回头找原图。
- 该篇用到的图**全部**复制过去，不共享全局 `media/`：文件夹拷走即可单独发布。
- 日志逐篇打 `配图 6/6`；任一篇缺图会列出 id，`--require-media` 直接失败，不许带着缺图交付。

## 五、交付前自检（人工 30 秒）

- [ ] 每张图都能解释它上面那段文字，不是「看着好看就放」
- [ ] 图注没有暴露学生全名、班级、成绩等隐私
- [ ] 课件图没有整页截到校徽以外的内部信息（未公开数据、教师批注）
- [ ] 同一张图没有在公众号和小红书重复当封面
- [ ] 视频位写清了文件名，视频号发布时对应上传
