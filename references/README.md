# references 索引

| 文件 | 什么时候读 |
|---|---|
| `拆解规范.md` | 所有 Agent 产出前必读对应小节；字段与判定标准 |
| `长文本策略.md` | 总控分批、续跑、别名归一、成本控制 |
| `质检标准.md` | 质检员验收、报告评分、金问题模板与 `eval.py` 用法 |
| `平台差异.md` | 拆解前确认载体（起点/番茄/盐选/出版），调整口径与深度 |
| `提问与仿写.md` | 拆完后的问答：六类问法（开篇/推进/节奏/伏笔/人物/世界观）、回答三段式、仿写方案表 |

> 本 skill 自包含；不依赖 `novel-writer` 的 references。需要写作方法论对照时，可参考 `novel-writer/references/`（人物五维、伏笔账本、节奏数值），但不复制其文件。

## 数据契约速记

- `characters/_registry.json`：别名 → 人物 id；空串=未定。`collect_aliases.py --write-registry` 出初版，人工确认后再改。
- `report.md` 由 `render_report.py` 生成，不手写；`validate.py` 会提示 docs/report 是否比数据旧。
- 金问题：`_review/golden-questions.jsonl`，`eval.py` 跑 Top-3 命中率，低于 80% 退出码 1。

## 示例产物：`examples/demo-library/demo/`

合成短篇《拾遗斋》（6 章 / 3,204 字）的完整拆解，用来对照格式、跑通命令，不是真实作品。

```
demo/
├─ book.json  chapters.jsonl  characters/  relations.json
├─ plot.json  foreshadow.json  world.json  style.json
├─ cards.jsonl  index.json  report.md  docs/  _review/aliases.md
```

```bash
python scripts/validate.py examples/demo-library/demo
python scripts/build_index.py examples/demo-library/demo
python scripts/render_docs.py --book examples/demo-library/demo
python scripts/render_report.py examples/demo-library/demo
python scripts/eval.py examples/demo-library/demo --write-template
python scripts/query.py --book examples/demo-library/demo "铜钥匙"
```

