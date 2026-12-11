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

## 拆完之后怎么问

```bash
python scripts/query.py --book <slug> "开篇 钩子 悬念" --top 5
python scripts/query.py --book <slug> "伏笔 回收" --top 5
python scripts/query.py --book <slug> "节奏 爽点 升级" --top 5
python scripts/query.py --book <slug> --character <人物id> "欲望 恐惧"
```

回答按 `references/提问与仿写.md` 的三段式：**书里怎么做（章节+原话）/ 你能照抄的动作 / 不要照抄的部分**。六类问法（开篇、推进、节奏、伏笔、人物、世界观）与仿写方案表见该文件；检索 0 命中就直说没拆到，不拿通用常识冒充本书结论。

## 目录

```
SKILL.md                 工作手册（入口）
agents/                  10 个角色提示词（通读/人物/关系/剧情/伏笔/世界观/文风/质检…）
references/              拆解规范 / 长文本策略 / 平台差异 / 提问与仿写 / 质检标准
scripts/                 ingest / merge_chapters / chapter_cards / stats / build_index / query / validate / render_docs / render_report / collect_aliases / eval
examples/demo-source.txt 6 章演示文本（验证脚本用）
```

拆解产物**不在这里**：默认书库 `03-写作/_拆解库/<slug>/`（skill 外，`.gitignore` 已排除 `books/`）。

## 状态

- v0.4.0 · 2026-12-11（新增「提问与仿写」：六类问法 + 三段式回答 + 仿写方案表）
- 已用 100 章《诡秘之主》与 15 章番茄短篇实测：validate 0 错、docs 八份齐全、142 张卡、20 条金问题 top-3 命中 20/20（MRR 0.95）
- 已安装到 `~/.dsh/skills/novel-deconstructor`；GitHub 仓库 `huimengshiyezi/novel-deconstructor`
