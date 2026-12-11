# 《拾遗斋（合成示例）》拆解报告

> 由 `scripts/render_report.py` 生成于 2026-12-11 19:33:46；数据变化后请重跑，勿手改。

## 一、这本书拆了什么

| 项 | 值 |
|---|---|
| 书名 | 拾遗斋（合成示例） |
| 作者 | 测试样本 |
| 平台/类型 | 短篇 / 悬疑 |
| 拆解范围 | 示例全书（6 章） |
| 章节数 | 6 |
| 正文字数 | 3204 |
| 章节事件 | 30 |

## 二、六类档案

| 模块 | 数量 |
|---|---|
| 人物档案 | 5 |
| 关系边 | 5 |
| 主线/支线/转折/高潮 | 6 / 2 / 3 / 1 |
| 伏笔 | 3 |
| 世界观条目（规则/势力/地理/社会） | 3 / 3 / 3 / 2 |
| 写作手法条目 | 6 |
| 检索卡片 | 15（character 4，relation 1，plot 2，foreshadow 3，world 2，style 3） |

## 三、引文与可信度

| 项 | 值 |
|---|---|
| 带引文卡片 | 15 |
| 低置信卡片（low 或 <0.8） | 0 |
| 候选名总数（aliases.md） | 3 |
| 已归并 / 未归并 | 6 / 0 |

## 四、文案节奏（脚本统计）

| 指标 | 值 |
|---|---|

## 五、覆盖与缺口

- 结论覆盖：6 章 / 15 卡；每 10 章约 25.0 卡。
- 本报告的「可信度」来自引文校验与卡片 confidence，不替代人工复核。

## 六、文件与重生成

| 文件 | 说明 |
|---|---|
| `chapters.jsonl` / `source/` | 章节事实层 |
| `characters/*.json` | 人物档案（含引文） |
| `relations.json` / `plot.json` / `foreshadow.json` / `world.json` / `style.json` | 六模块数据 |
| `cards.jsonl` / `index.json` | 卡片与检索索引 |
| `docs/` | 人类可读文档（`render_docs.py` 生成） |

重生成：`python scripts/validate.py <book>` → `python scripts/render_docs.py <book>` → `python scripts/build_index.py <book>` → 本脚本。
