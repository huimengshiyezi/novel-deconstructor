# novel-deconstructor · 爆款小说拆解

把一本成品小说反向工程成「私人图书馆」：六类档案 + 可读 Markdown + 带引文的检索库。供个人学习写法，不用于发布或洗稿。

## 怎么跑（最短路径）

```bash
cd 03-写作/novel-deconstructor
python scripts/ingest.py --input <书.txt> --out ../_拆解库/<slug> --title "书名" --max-chapters 100 --drop-head
# 派通读员按 20 章一批写 chapters.jsonl → merge_chapters.py 合并 → collect_aliases.py 确认别名
# 派人物/关系/剧情/伏笔/世界观/文风 Agent 产出各模块 json
python scripts/stats.py ../_拆解库/<slug>
python scripts/build_index.py ../_拆解库/<slug>
python scripts/render_docs.py --book ../_拆解库/<slug>
python scripts/validate.py ../_拆解库/<slug>
python scripts/query.py --book <slug> "主角为什么背叛"
```

## 目录

```
SKILL.md                 工作手册（入口）
agents/                  10 个角色提示词（通读/人物/关系/剧情/伏笔/世界观/文风/质检…）
references/              拆解规范 / 长文本策略 / 平台差异 / 质检标准
scripts/                 ingest / merge_chapters / chapter_cards / stats / build_index / query / validate / render_docs / render_report / collect_aliases / eval
examples/demo-source.txt 6 章演示文本（验证脚本用）
```

拆解产物**不在这里**：默认书库 `03-写作/_拆解库/<slug>/`（skill 外，`.gitignore` 已排除 `books/`）。

## 状态

- v0.3.0 · 2026-12-11
- 已用 100 章《诡秘之主》与 15 章番茄短篇实测：validate 0 错、docs 八份齐全、142 张卡、20 条金问题 top-3 命中 20/20（MRR 0.95）
- 尚未安装到 `~/.dsh/skills`；安装前按工坊流程停下确认
