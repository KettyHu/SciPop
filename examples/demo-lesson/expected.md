# Expected verdicts · 示例稿的预期结论

Run on 2026-11-28, Python 3.13, rule set v1.0.0. Numbers shift slightly when the fixture text changes; what matters is the *shape* of the verdict.

## Compliance · `lint -p wechat`

```
结论  WARN（error 0 / warn 6 / info 1）
```

| Level | Code | Why |
|---|---|---|
| WARN | `W-BODY-001` | 278 字，低于公众号建议下限 1000 字 |
| WARN | `W-EXP-002` | 实验章没有按「试剂-浓度-温度-时间-现象」列步骤 |
| WARN | `W-EXP-003` | 没写安全与注意事项（纸袋、碘液、废液处置） |
| WARN | `W-IMG-001` | 0 个图片位，成果段一张图都没有 |
| WARN | `W-SUM-001` | 缺「实验总结」留空位 |
| WARN | `TXT-0xx` | 声明块可再补一行（示例只保留了三类声明中的部分） |
| INFO | `W-TITLE-004` | 标题核心词没有在正文首段复述 |

**Read it like a teacher:** error 0 means it is legal to publish; six warnings mean it is a *thin* article — no figures, no safety section, no summary block. Which is exactly what a 220-word fixture should look like.

## What this fixture is *not*

It is not a model for a real post. A shippable article has ≥1000 characters, an image slot every 200–300 characters, an explicit safety paragraph and an empty `实验总结` block for the teacher to fill. See `skill/scipop/assets/pack-template.md`.
