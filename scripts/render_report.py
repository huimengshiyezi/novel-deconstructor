#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从数据层重新生成 report.md（拆解报告），保证口径与数据一致。

用法: python render_report.py <book_dir>
报告含：生成时间、数据规模、覆盖与缺口、文案统计、文件清单。
每次数据改动后重跑；validate.py 会提示 docs/report 是否可能过期。
"""
import json
import os
import sys
import time
from collections import Counter

MODULES = ["character", "relation", "plot", "foreshadow", "world", "style"]


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    return json.load(open(path, encoding="utf-8"))


def load_jsonl(path):
    if not os.path.exists(path):
        return []
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python render_report.py <book_dir>")
    book = os.path.abspath(sys.argv[1])
    meta = load_json(os.path.join(book, "book.json"), {})
    chapters = load_jsonl(os.path.join(book, "chapters.jsonl"))
    chars = [load_json(os.path.join(book, "characters", f), {})
             for f in sorted(os.listdir(os.path.join(book, "characters")))
             if f.endswith(".json") and not f.startswith("_")]
    rel = load_json(os.path.join(book, "relations.json"), {})
    plot = load_json(os.path.join(book, "plot.json"), {})
    fore = load_json(os.path.join(book, "foreshadow.json"), {})
    world = load_json(os.path.join(book, "world.json"), {})
    style = load_json(os.path.join(book, "style.json"), {})
    cards = load_jsonl(os.path.join(book, "cards.jsonl"))

    total_chars = sum(c.get("chars", 0) for c in chapters)
    events = sum(len(c.get("events") or []) for c in chapters)
    card_mod = Counter(c.get("module") for c in cards)
    lows = [c for c in cards if c.get("confidence") == "low" or (
        isinstance(c.get("confidence"), (int, float)) and c["confidence"] < 0.8)]
    quotes = sum(1 for c in cards if any(e.get("quote") for e in (c.get("evidence") or [])))
    reg = load_json(os.path.join(book, "characters", "_registry.json"), {})
    unresolved = [k for k, v in (reg.get("aliases") or {}).items() if not v]
    cand = 0
    if os.path.exists(os.path.join(book, "_review", "aliases.md")):
        for ln in open(os.path.join(book, "_review", "aliases.md"), encoding="utf-8"):
            if ln.startswith("| ") and "候选名" not in ln and "---" not in ln:
                cand += 1

    style_c = style.get("chapters") or {}
    scopes = {"demo": "示例（合成文本，仅验证流程）", "first_100": "前 100 章（试拆样本）",
              "full": "全书"}
    scope = (meta.get("scope") or {})
    scope_mode = scope.get("mode") if isinstance(scope, dict) else scope

    L = []
    L.append("# 《%s》拆解报告" % (meta.get("title") or os.path.basename(book)))
    L.append("")
    L.append("> 由 `scripts/render_report.py` 生成于 %s；数据变化后请重跑，勿手改。"
             % time.strftime("%Y-%m-%d %H:%M:%S"))
    L.append("")
    L.append("## 一、这本书拆了什么")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|---|---|")
    L.append("| 书名 | %s |" % (meta.get("title") or "—"))
    L.append("| 作者 | %s |" % (meta.get("author") or "—"))
    L.append("| 平台/类型 | %s / %s |" % (meta.get("platform") or "—", meta.get("genre") or "—"))
    L.append("| 拆解范围 | %s |" % scopes.get(scope_mode, scope_mode or "—"))
    L.append("| 章节数 | %d |" % len(chapters))
    L.append("| 正文字数 | %d |" % total_chars)
    L.append("| 章节事件 | %d |" % events)
    L.append("")
    L.append("## 二、六类档案")
    L.append("")
    L.append("| 模块 | 数量 |")
    L.append("|---|---|")
    L.append("| 人物档案 | %d |" % len(chars))
    L.append("| 关系边 | %d |" % len(rel.get("edges") or []))
    L.append("| 主线/支线/转折/高潮 | %d / %d / %d / %d |" % (
        len(plot.get("mainline") or []), len(plot.get("sublines") or []),
        len(plot.get("turning_points") or []), len(plot.get("climaxes") or [])))
    L.append("| 伏笔 | %d |" % len(fore.get("items") or fore.get("foreshadows") or []))
    L.append("| 世界观条目（规则/势力/地理/社会） | %d / %d / %d / %d |" % (
        len(world.get("rules") or []), len(world.get("factions") or []),
        len(world.get("geography") or []), len(world.get("social_logic") or [])))
    L.append("| 写作手法条目 | %d |" % (
        len(style.get("techniques") or []) + len(style.get("openings") or []) +
        len(style.get("emotional_curve") or [])))
    L.append("| 检索卡片 | %d（%s） |" % (len(cards), "，".join(
        "%s %d" % (m, card_mod.get(m, 0)) for m in MODULES)))
    L.append("")
    L.append("## 三、引文与可信度")
    L.append("")
    L.append("| 项 | 值 |")
    L.append("|---|---|")
    L.append("| 带引文卡片 | %d |" % quotes)
    L.append("| 低置信卡片（low 或 <0.8） | %d |" % len(lows))
    L.append("| 候选名总数（aliases.md） | %s |" % (cand or "—"))
    L.append("| 已归并 / 未归并 | %d / %d |" % (
        len(reg.get("aliases") or {}) - len(unresolved), len(unresolved)))
    L.append("")
    if lows:
        L.append("低置信卡片待人工确认：" + "、".join(c.get("id", "?") for c in lows[:20]))
        L.append("")
    L.append("## 四、文案节奏（脚本统计）")
    L.append("")
    L.append("| 指标 | 值 |")
    L.append("|---|---|")
    for k, v in style_c.items():
        if isinstance(v, (int, float)):
            L.append("| %s | %s |" % (k, v))
    L.append("")
    L.append("## 五、覆盖与缺口")
    L.append("")
    L.append("- 结论覆盖：%d 章 / %d 卡；每 10 章约 %.1f 卡。" % (
        len(chapters), len(cards), len(cards) / max(len(chapters), 1) * 10))
    if unresolved:
        L.append("- 未归并候选名：%d 个（见 `_review/aliases.md`），人物卡覆盖率会偏低。" % len(unresolved))
    L.append("- 本报告的「可信度」来自引文校验与卡片 confidence，不替代人工复核。")
    L.append("")
    L.append("## 六、文件与重生成")
    L.append("")
    L.append("| 文件 | 说明 |")
    L.append("|---|---|")
    L.append("| `chapters.jsonl` / `source/` | 章节事实层 |")
    L.append("| `characters/*.json` | 人物档案（含引文） |")
    L.append("| `relations.json` / `plot.json` / `foreshadow.json` / `world.json` / `style.json` | 六模块数据 |")
    L.append("| `cards.jsonl` / `index.json` | 卡片与检索索引 |")
    L.append("| `docs/` | 人类可读文档（`render_docs.py` 生成） |")
    L.append("")
    L.append("重生成：`python scripts/validate.py <book>` → `python scripts/render_docs.py <book>` → "
             "`python scripts/build_index.py <book>` → 本脚本。")
    L.append("")

    out = os.path.join(book, "report.md")
    with open(out, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(L))
    print("写出 %s（%d 字）" % (out, len("\n".join(L))))


if __name__ == "__main__":
    main()
