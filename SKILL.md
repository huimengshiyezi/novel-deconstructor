---
name: novel-deconstructor
description: 爆款小说拆解助手——把一本成品小说（网文/短篇/剧本原著均可）反向工程成可检索、可引用的「私人图书馆」：人物档案（身份/性格/欲望/恐惧/核心矛盾/关键选择/弧光）、人物关系网与变化时间线、剧情结构（主线/支线/转折/高潮/卷幕）、伏笔链路（埋设→回收→弃坑）、世界观四层（规则/势力/地理/社会逻辑）、写作手法（开篇/视角/节奏/文风/可照抄技法）。交付两层：① 可直接阅读的 Markdown 文档（总览/世界观/人物志/剧情线/伏笔表/写作手法/卡片索引/章节梗概）；② 带引文的 JSON 卡片库与 BM25 检索入口。每条结论都带原文章节与引文；拆完可按开篇/推进/节奏/伏笔/人物提问，答案给「书里怎么做 / 可照抄动作 / 不要照抄」。当用户说「拆解这本小说」「拆书」「把这本书变成素材库」「分析人物关系/伏笔/剧情结构/写作手法」「学习这本书怎么写的」「模仿这本书开篇/节奏」时触发。不写小说/短篇/剧本（走 novel-writer / short-story-writer / short-drama-writer），不做全文摘要器，不做仿写正文或洗稿。
version: 0.4.0
updated: 2026-12-11
agent_created: true
---

# 爆款小说拆解工作手册（反向工程 · 私人图书馆）

## 这个 skill 干什么

把一本**已经写完**的小说，拆成一套**可检索、可引用**的素材资产：

- 章节事实层：每章发生了什么、谁在场、原话是什么
- 六类档案：人物 / 关系 / 剧情 / 伏笔 / 世界观 / 写作手法
- **可读文档层**：`docs/` 下的世界观、人物志、剧情线、伏笔表、写作手法、卡片索引、章节梗概，打开就能读
- 卡片库 + 检索入口：JSON 是后端，能按人物、模块、章节提问，答案带出处

它的立场是**学习写法**，不是复制内容；产物只供个人研究，不对外分发。

**负边界**：写小说 → `novel-writer`；写短篇 → `short-story-writer`；写剧本 / 改编 → `short-drama-writer` / `novel-adaptation-writer`；只想要剧情梗概 → 不需要本 skill。

---

## 🚦 第 0 步：硬闸门（不可跳过）

开工前一次问清 5 件事，缺一不可：

1. **书源**：文件在哪？什么格式（txt / md / docx）？是你自有的、公版的，还是仅个人研究？
2. **范围**：先拆**试读段**（前 20–100 章 / 3 万字），还是直接全书？
3. **档位**：快速 / 标准 / 精读（见下表）？
4. **用途**：自己学写法 / 给写作 skill 当参考 / 做内容分析？**不用于发布或洗稿。**
5. **交付**：Markdown + JSON + 命令行检索（默认），要不要另出静态 HTML 浏览页？

**硬规则**：

- 未经确认**不跑全书**；默认先跑试读段，出样张给用户看。
- 不整本复制原文对外；引文只用于定位与学习。
- 不把「AI 推断」写成「原文事实」：每条结论必须有 `{chapter, quote}`，没有就标 `confidence: low` 或删除。
- 不在 skill 目录里堆原书：书与产物放 skill **外**的 `_拆解库/<slug>/`（与 skill 目录平级），用完可整体归档；skill 内只放代码与模板。

---

## 三档模式

| | 快速 | **标准（默认）** | 精读 |
|---|---|---|---|
| 章节层 | 每 5 章抽 1 章深读 + 全书摘要 | **逐章**事实层 | 逐章 + 关键章回读 |
| 人物 | 主角 + 主要配角 | 全部有名有戏角色 | 全部 + 次要功能角色 |
| 伏笔 | 只抓明示伏笔 | 明示 + 暗示，标置信度 | 逐条回读埋设/回收上下文 |
| 适合 | 先判断值不值得拆 | 建可用的私人图书馆 | 当写作教材逐章研究 |
| 停点 | 样张（10 章） | 试读段（100 章）→ 全书 | 每卷一次人工抽检 |

**成本控制**：章节层用便宜模型，模块综合与质检用强模型；每批 20 章落盘一次，断点可续。

---

## 核心原则（七条）

1. **先事实层，后模块**：不要让人物/伏笔 Agent 各自重读全书。先把「章节事实」抽干净，六模块都在事实层上合成，缺证据再定向回读原章。
2. **证据强制**：`evidence: [{chapter, quote}]`，`quote` 必须是原文可检索的子串；`validate.py` 会逐条核。
3. **别名注册表**：人物首次出现就登记正名/别名/首现章；`collect_aliases.py --write-registry` 生成 `_review/aliases.md` + `characters/_registry.json`，用户一次拍板后填 registry，禁止模型自行合并人物档。
4. **两级粒度**：原子知识点（每章 5–10 条，保覆盖）+ 主题卡片（每模块若干张，保检索好用）。
5. **人工确认点只有三个**：模式与范围、别名表、试读段样张。其余自动跑。
6. **可续跑**：`chapters/` 与 `_state/` 记录进度；中断后从最后完成批继续。
7. **宁缺毋滥**：拿不准的伏笔标 `status: uncertain`，不硬编“已回收”。

---

## 产出目录

```
<书库>/<slug>/              # 书库默认 03-写作\_拆解库\<slug>，在 skill 外
├─ book.json              # 元信息 + 拆解配置 + 进度
├─ source/0001.md …       # 规范化章节原文（引文校验用，只读）
├─ chapters.jsonl         # 事实层（一章一行）
├─ characters/<id>.json   # 人物档案（每人一份）
├─ relations.json         # 关系边 + 变化时间线
├─ plot.json              # 主线/支线/转折/高潮/卷结构
├─ foreshadow.json        # 伏笔链
├─ world.json             # 世界观四层
├─ style.json             # 写作手法（统计 + 定性 + 引文）
├─ cards.jsonl            # 检索卡片（原子 + 主题）
├─ index.json             # BM25 索引
├─ docs/                  # 可直接阅读的文档（脚本渲染，唯一的人类交付层）
│  ├─ 00-总览.md  01-世界观.md  02-人物志.md
│  ├─ 03-剧情线.md  04-伏笔表.md  05-写作手法.md
│  └─ 06-卡片索引.md  07-章节梗概.md
├─ report.md              # 拆解报告（覆盖度/置信度/缺口）
├─ _state/                # 进度与批次：batch-NN.done、chapters-*.jsonl、merged-*/
└─ _review/               # 待人工确认：别名表、低置信条目
```

字段定义与判定标准见 `references/拆解规范.md`；长文本分批见 `references/长文本策略.md`；平台选书与写法差异见 `references/平台差异.md`；拆完怎么提问/仿写见 `references/提问与仿写.md`；验收见 `references/质检标准.md`。

---

## 标准工作流

### 阶段 0 · 预处理（脚本，秒级）

```bash
python scripts/ingest.py --input <书.txt> --out ../_拆解库/<slug> --title "书名" [--chunk 3000]
```

产出 `<书库>/<slug>/book.json`、`source/`、`<书库>/<slug>/chapters.jsonl`（此时只有章节骨架）。检查切章是否符合预期；不对就调 `--pattern` 重切。番茄单章下载（数字小节 1/2/3…）会自动按 `digit-section` 切，并剥掉书名/简介头部。长篇试拆先加 `--max-chapters 100`（只取前 N 章，`book.json.scope` 记为 `first_100`）；书名/简介头不想并入首章时加 `--drop-head`；**只拆中间段**用 `--start-chapter 101 --end-chapter 200`（1-based、含两端；书头连续 5 个以上 <200 字的“章”会被自动判为目录并跳过，书里真有超短章时加 `--no-skip-toc` 关掉）；**续拆**用 `--append`（`--input` 只给新增章节文件，编号自动接续）。

### 阶段 1 · 章节事实层（Agent，批量）

按 20 章一批派 **通读员**（`agents/通读员.md`）：

- 输入：本批 `source/*.md`
- 产出：追加 `<书库>/<slug>/chapters.jsonl`（summary / events / characters / locations / pov / hook_type），每条事件带引文
- 每批完成写 `_state/batch-NN.done`；失败重跑该批，不影响已完成批
- 批量合并：`python scripts/merge_chapters.py <书库>/<slug>`，合并后批次文件自动归档到 `_state/merged-<时间>/`

**批量完成后先做一次别名归并**：

```bash
python scripts/collect_aliases.py <书库>/<slug> --write-registry
# 出 _review/aliases.md（人工确认表）和 characters/_registry.json（初版，未定项留空）
```

请用户确认一次，把确认结果填进 `_registry.json` 的 `aliases`（空串=未定，格式见 `references/拆解规范.md`「别名归并」）；不要把候选名硬塞进人物档。再跑 validate：别名一对多、registry 指向不存在 id、与人物档冲突都会报 ERROR。

### 阶段 2 · 实体层（Agent，可并行）

- **人物档案师**：读事实层 + 定向回读人物关键章 → `characters/*.json`
- **关系测绘师**：读事实层 + 人物档 → `<书库>/<slug>/relations.json`

### 阶段 3 · 结构层（Agent，读事实层 + 定向回读）

- **剧情结构师** → `<书库>/<slug>/plot.json`
- **伏笔追踪师** → `<书库>/<slug>/foreshadow.json`
- **世界观考古师** → `<书库>/<slug>/world.json`

### 阶段 4 · 风格层（脚本 + Agent）

```bash
python scripts/stats.py <书库>/<slug>     # 句长/对话比/章节钩子分布等
```

**文风分析师**读统计 + 抽样章节 → `<书库>/<slug>/style.json`（每条技法配 1–2 条原文例 + 可照抄动作）。

### 阶段 5 · 卡片化与索引（Agent + 脚本）

**质检员**或总控把六模块压成 `<书库>/<slug>/cards.jsonl`（原子事实 + 主题卡，带 evidence/tags），然后：

```bash
python scripts/chapter_cards.py <书库>/<slug>   # 每章补 1 张章节卡（保证「第几章发生了什么」可检索）
python scripts/build_index.py <书库>/<slug>
python scripts/query.py --book <slug> "沈砚为什么恨秦九"
```

### 阶段 6 · 质检与交付

```bash
python scripts/render_docs.py --book ../_拆解库/<slug>   # 渲染人类可读文档 docs/*.md
python scripts/render_report.py ../_拆解库/<slug>        # 重新生成 report.md（含覆盖/缺口/统计）
python scripts/validate.py ../_拆解库/<slug>             # 引文存在性 + 结构完整性 + 别名 + 文档新鲜度
python scripts/build_index.py ../_拆解库/<slug>          # 数据改动后重建检索索引
python scripts/eval.py ../_拆解库/<slug>                 # 金问题回归（--write-template 起模板）
```

**质检员**抽样 20 章回读、用 `eval.py` 跑 20 条金问题；报告由 `render_report.py` 生成，不手写。样张交用户确认后，再决定跑全书。

交付时先给 `docs/` 里的 Markdown（世界观 / 人物志 / 剧情线 / 伏笔表 / 写作手法 / 卡片索引 / 章节梗概），JSON 与 `scripts/query.py` 作为后端检索层，不直接甩 JSON 给用户。

### 阶段 7 · 问答与仿写（拆完之后）

拆完不等于用完。用户后续问“这本书怎么开篇 / 怎么推进 / 伏笔怎么埋的 / 我想学它写”时，按 `references/提问与仿写.md` 走：

1. `query.py` 检索（先卡片，必要时 `--module` / `--character` / `--chapter`）
2. 回 `docs/` 与 `source/` 的命中段落核对，不整章读
3. 按固定三段式回答：**书里怎么做（章节+原话）/ 你能照抄的动作 / 不要照抄的部分**

**禁止**：拿通用写作常识冒充“这本书的做法”；检索 0 命中就说没拆到。用户要“照着写一本”时，只给技法参考，正文转 `novel-writer` / `short-story-writer`。

---

## Agent 团队

| 角色 | 职责 | 提示词 |
|---|---|---|
| 总控（本 SKILL 执行者） | 调度、分批、闸门、汇总 | 本文件 |
| 通读员 | 章节事实层 | `agents/通读员.md` |
| 人物档案师 | 档案 + 弧光 | `agents/人物档案师.md` |
| 关系测绘师 | 关系网 + 变化 | `agents/关系测绘师.md` |
| 剧情结构师 | 主线/支线/转折/高潮 | `agents/剧情结构师.md` |
| 伏笔追踪师 | 埋设→回收 | `agents/伏笔追踪师.md` |
| 世界观考古师 | 四层设定 | `agents/世界观考古师.md` |
| 文风分析师 | 统计 + 技法 | `agents/文风分析师.md` |
| 质检员 | 引文/覆盖/一致性/金问题 | `agents/质检员.md` |

每个 Agent 产出前必须先读 `references/拆解规范.md` 对应章节，并在返回里附「规范加载检查」清单。

---

## 质检门禁（不过不交付）

| 项 | 阈值 |
|---|---|
| 结构完整 | `book.json` / `chapters.jsonl` / 六模块 / `cards.jsonl` / `index.json` 齐全，卡片与人物 id 唯一 |
| 引文可查 | **100%** 的 evidence、`key_choices[].quote`、`arc[].quote`、剧情/story beat 引文能在 source 精确找到（validate 报 ERROR 即失败，不设 98% 弹性） |
| 章节覆盖 | `source/*.md` 数 == `chapters.jsonl` 行数；每章至少 1 条 events |
| 人物一致 | 主要人物无“死后出场”；同一引文被多人当证据 → WARN 复核 |
| 伏笔 | 每条有埋设章；回收章 ≥ 埋设章；未回收有标注 |
| 检索 | 20 条金问题 top-3 命中 ≥ 16 条（`eval.py` 退出码 0），且答案含正确章节 |
| 可读交付 | `docs/` 八份文档齐全（00–07），人物志含引文，世界观/剧情/伏笔可读；`report.md` 由脚本生成且不早于数据 |
| 问答可用 | 抽 5 题（开篇/推进/节奏/伏笔/人物）按 `references/提问与仿写.md` 回答，每题含正确章节与引文；答不出时明确说未覆盖，不编 |

失败项写进 `<书库>/<slug>/report.md`，标红，不静默通过。

---

## 使用边界

- 产物是**个人研究笔记**：不公开、不整本转发、不用于训练或再分发；原书与拆解产物只放 `_拆解库`，不随 skill 目录分发（`.gitignore` 已排除 `books/`）。
- 引文单条尽量 ≤ 120 字，只用于定位与举证。
- 拆解结论是“对文本的解读”，不是作者意图的证明；`<书库>/<slug>/report.md` 里要写清置信度。
- 用户要求“照着写一本”时，转 `novel-writer` 做原创；本 skill 只提供技法参考，不产出仿写正文。
