#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把拆解产物渲染成可直接阅读的 Markdown 文档。

用法: python scripts/render_docs.py --book ../_拆解库/demo
输出: <book>/docs/*.md

数据源：chapters.jsonl + characters/relations/plot/foreshadow/world/style/cards.jsonl。
缺哪个模块就跳过对应文档，不会报错。
"""
import argparse
import json
import os

MODULE_CN = {
    "character": "人物",
    "relation": "关系",
    "plot": "剧情",
    "foreshadow": "伏笔",
    "world": "世界观",
    "style": "写作手法",
}
STATUS_CN = {"paid": "已回收", "planted": "埋设中", "uncertain": "存疑"}


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    for line in open(path, encoding="utf-8"):
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


TITLES = {}


def quote_block(chapter, quote, indent=""):
    if not quote:
        return ""
    q = quote.replace("\n", " ").strip()
    label = chapter
    t = TITLES.get(chapter, "")
    if t and t.startswith("第") and t != chapter:
        label = "%s %s" % (chapter, t)
    return "%s> %s  \n%s> —— %s\n\n" % (indent, q, indent, label)


def write(out, name, text):
    with open(os.path.join(out, name), "w", encoding="utf-8") as f:
        f.write(text)
    print("wrote docs/%s (%d 字)" % (name, len(text)))


def render_overview(meta, chapters, counts, out):
    lines = ["# 《%s》拆解总览" % meta.get("title", "未命名"), ""]
    lines += [
        "| 项 | 值 |",
        "|---|---|",
        "| 作者 | %s |" % meta.get("author", "未知"),
        "| 主角 | %s |" % counts.get("protagonist", "—"),
        "| 题材 | %s |" % meta.get("genre", "未标注"),
        "| 平台 | %s |" % meta.get("platform", "未标注"),
        "| 拆解范围 | %s 章 · %s 字 |"
        % (len(chapters), "{:,}".format(sum(c.get("chars", 0) for c in chapters))),
        "| 人物 / 关系 / 伏笔 | %s / %s / %s |" % (counts["chars"], counts["relations"], counts["foreshadow"]),
        "| 卡片 | %s 张 |" % counts["cards"],
        "",
        "## 文档地图",
        "",
        "| 文档 | 内容 |",
        "|---|---|",
        "| [01-世界观](01-世界观.md) | 一句话世界观、世界规则、势力、地理、社会逻辑 |",
        "| [02-人物志](02-人物志.md) | 主要人物的身份、欲望、恐惧、关键选择、成长弧与原文依据 |",
        "| [03-剧情线](03-剧情线.md) | 卷结构、主线、支线、转折、高潮 |",
        "| [04-伏笔表](04-伏笔表.md) | 每条伏笔的埋设、回收、状态和原文 |",
        "| [05-写作手法](05-写作手法.md) | 视角、句长与对话数据、开篇、技法、情绪曲线 |",
        "| [06-卡片索引](06-卡片索引.md) | 可检索卡片全文与出处 |",
        "| [07-章节梗概](07-章节梗概.md) | 逐章摘要与关键事件 |",
        "",
        "## 怎么读",
        "",
        "1. 先读 01 和 03，建立这本书“世界怎么运转、故事怎么推进”的骨架。",
        "2. 再读 02 和 04，看人物动机和伏笔怎么互相咬合。",
        "3. 写自己的东西时，用 06 的卡片做检索，用 07 回查具体章节。",
        "4. 所有引文都来自原文，可直接核对；引文只用于定位，不替代原文。",
        "",
    ]
    if meta.get("note"):
        lines += ["## 拆解说明", "", meta["note"], ""]
    write(out, "00-总览.md", "\n".join(lines))


def render_world(world, out):
    lines = ["# 世界观", ""]
    if world.get("one_line"):
        lines += ["## 一句话世界观", "", "> %s" % world["one_line"], ""]
    if world.get("rules"):
        lines += ["## 世界规则（能做什么、代价是什么）", "", "| # | 规则 | 代价 | 出处 |", "|---|---|---|---|"]
        for i, r in enumerate(world["rules"], 1):
            lines.append("| %d | %s | %s | %s |" % (i, r.get("rule", ""), r.get("cost", ""), r.get("chapter", "")))
        lines.append("")
        for i, r in enumerate(world["rules"], 1):
            if r.get("quote"):
                lines += ["### 规则 %d 原文" % i, ""]
                lines.append(quote_block(r.get("chapter", ""), r["quote"]).rstrip())
                lines.append("")
    if world.get("factions"):
        lines += ["## 势力", "", "| 势力 | 目标 | 与主角/世界的关系 |", "|---|---|---|"]
        for f in world["factions"]:
            lines.append("| %s | %s | %s |" % (f.get("name", ""), f.get("goal", ""), f.get("relation", "")))
        lines.append("")
    if world.get("geography"):
        lines += ["## 地理与空间", "", "| 地点 | 功能 |", "|---|---|"]
        for g in world["geography"]:
            lines.append("| %s | %s |" % (g.get("name", ""), g.get("function", "")))
        lines.append("")
    if world.get("social_logic"):
        lines += ["## 社会逻辑", ""]
        for s in world["social_logic"]:
            lines.append("- **%s**：%s" % (s.get("aspect", ""), s.get("note", "")))
        lines.append("")
    write(out, "01-世界观.md", "\n".join(lines))


def render_characters(chars, relations, out):
    lines = ["# 人物志", ""]
    if chars:
        lines += ["**出场人物（按重要度）**：%s" % " · ".join(
            "%s（%s）" % (c.get("name", c["id"]), c.get("role", "")) for c in chars), ""]
        lines += ["**目录**：%s" % "；".join(
            "%d. %s" % (i, c.get("name", c["id"])) for i, c in enumerate(chars, 1)), ""]
    rels = relations.get("edges", []) if relations else []
    for c in chars:
        seen = set()
        lines += ["## %s（%s）" % (c.get("name", c["id"]), c.get("role", "")), ""]
        if c.get("aliases"):
            lines += ["别名：%s" % "、".join(c["aliases"]), ""]
        lines += [
            "**身份**：%s" % c.get("identity", ""),
            "",
            "**性格**：%s" % "、".join(c.get("personality", [])),
            "",
            "**欲望**：%s" % c.get("desire", ""),
            "",
            "**恐惧**：%s" % c.get("fear", ""),
            "",
            "**核心矛盾**：%s" % c.get("core_conflict", ""),
            "",
        ]
        if c.get("speech_style"):
            lines += ["**说话方式**：%s" % c["speech_style"], ""]
        if c.get("key_choices"):
            lines += ["### 关键选择", "", "| 章 | 选择 | 代价 |", "|---|---|---|"]
            for k in c["key_choices"]:
                lines.append("| %s | %s | %s |" % (k.get("chapter", ""), k.get("choice", ""), k.get("cost", "")))
            lines.append("")
            for k in c["key_choices"]:
                if k.get("quote"):
                    seen.add(k["quote"].replace("\n", "").strip())
                    lines.append(quote_block(k.get("chapter", ""), k["quote"]).rstrip())
                    lines.append("")
        if c.get("arc"):
            lines += ["### 成长弧", "", "| 阶段 | 章 | 状态 |", "|---|---|---|"]
            for a in c["arc"]:
                lines.append("| %s | %s | %s |" % (a.get("stage", ""), a.get("chapter", ""), a.get("state", "")))
            lines.append("")
            for a in c["arc"]:
                if a.get("quote"):
                    seen.add(a["quote"].replace("\n", "").strip())
                    lines.append(quote_block(a.get("chapter", ""), a["quote"]).rstrip())
                    lines.append("")
        my_rels = [r for r in rels if r.get("from") == c["id"] or r.get("to") == c["id"]]
        if my_rels:
            lines += ["### 关系", ""]
            for r in my_rels:
                other = r.get("to") if r.get("from") == c["id"] else r.get("from")
                target = next((x.get("name") for x in chars if x["id"] == other), other)
                lines.append("- **%s**（%s）" % (target, r.get("type", "")))
                for ch in r.get("changes", []):
                    lines.append("  - %s：%s" % (ch.get("chapter", ""), ch.get("event", "")))
            lines.append("")
        if c.get("evidence"):
            lines += ["### 原文依据", ""]
            for e in c["evidence"]:
                q = (e.get("quote") or "").replace("\n", "").strip()
                if not q or q in seen:
                    continue
                seen.add(q)
                lines.append(quote_block(e.get("chapter", ""), e.get("quote", "")).rstrip())
                lines.append("")
    write(out, "02-人物志.md", "\n".join(lines))


def render_plot(plot, out):
    lines = ["# 剧情线", ""]
    if plot.get("structure_note"):
        lines += ["> %s" % plot["structure_note"], ""]
    if plot.get("volumes"):
        lines += ["## 卷结构", "", "| 卷 | 章节 | 功能 |", "|---|---|---|"]
        for v in plot["volumes"]:
            chs = v.get("chapters", [])
            span = "%s–%s" % (chs[0], chs[-1]) if chs else ""
            lines.append("| %s | %s | %s |" % (v.get("name", ""), span, v.get("function", "")))
        lines.append("")
    if plot.get("mainline"):
        lines += ["## 主线", ""]
        for m in plot["mainline"]:
            lines.append("%s. **%s**（%s）%s" % (m.get("id", ""), m.get("beat", ""), m.get("chapter", ""),
                                                  "\n\n" + quote_block(m.get("chapter", ""), m.get("quote", "")).rstrip() if m.get("quote") else ""))
            lines.append("")
    if plot.get("sublines"):
        lines += ["## 支线", ""]
        for s in plot["sublines"]:
            chs = s.get("chapters", [])
            span = "%s–%s" % (chs[0], chs[-1]) if chs else ""
            lines += ["### %s %s（%s）" % (s.get("id", ""), s.get("name", ""), span), ""]
            for b in s.get("beats", []):
                lines.append("- %s（%s）" % (b.get("beat", ""), b.get("chapter", "")))
                if b.get("quote"):
                    lines.append("  > %s" % b["quote"])
            lines.append("")
    if plot.get("turning_points"):
        lines += ["## 转折点", "", "| 章 | 事件 | 之前 | 之后 |", "|---|---|---|---|"]
        for t in plot["turning_points"]:
            lines.append("| %s | %s | %s | %s |" % (t.get("chapter", ""), t.get("event", ""), t.get("before", ""), t.get("after", "")))
        lines.append("")
    if plot.get("climaxes"):
        lines += ["## 高潮与回收", "", "| 章 | 事件 | 兑现了什么 |", "|---|---|---|"]
        for c in plot["climaxes"]:
            lines.append("| %s | %s | %s |" % (c.get("chapter", ""), c.get("event", ""), c.get("payoff", "")))
        lines.append("")
    write(out, "03-剧情线.md", "\n".join(lines))


def render_foreshadow(fs, out):
    items = fs.get("items", []) if fs else []
    lines = ["# 伏笔表", ""]
    if not items:
        write(out, "04-伏笔表.md", "# 伏笔表\n\n（本书没有伏笔模块）\n")
        return
    paid = sum(1 for i in items if i.get("status") == "paid")
    lines += ["共 %d 条：已回收 %d 条，埋设中 %d 条，存疑 %d 条。"
              % (len(items), paid, sum(1 for i in items if i.get("status") == "planted"),
                 sum(1 for i in items if i.get("status") == "uncertain")), ""]
    lines += ["| ID | 伏笔 | 维度 | 埋设 | 回收 | 状态 |", "|---|---|---|---|---|---|"]
    for i in items:
        lines.append("| %s | %s | %s | %s | %s | %s |"
                     % (i.get("id", ""), i.get("name", ""), i.get("dimension", ""), i.get("plant_chapter", ""),
                        i.get("payoff_chapter") or "—", STATUS_CN.get(i.get("status", ""), i.get("status", ""))))
    lines.append("")
    for i in items:
        lines += ["## %s %s" % (i.get("id", ""), i.get("name", "")), ""]
        if i.get("notes"):
            lines += [i["notes"], ""]
        if i.get("plant_quote"):
            lines += ["**埋设**（%s）" % i.get("plant_chapter", ""), ""]
            lines.append(quote_block(i.get("plant_chapter", ""), i["plant_quote"]).rstrip())
            lines.append("")
        if i.get("payoff_quote"):
            lines += ["**回收**（%s）" % i.get("payoff_chapter", ""), ""]
            lines.append(quote_block(i.get("payoff_chapter", ""), i["payoff_quote"]).rstrip())
            lines.append("")
    write(out, "04-伏笔表.md", "\n".join(lines))


def render_style(style, stats, out):
    lines = ["# 写作手法", ""]
    if not style:
        write(out, "05-写作手法.md", "# 写作手法\n\n（本书没有风格模块）\n")
        return
    lines += ["**叙事视角**：%s" % style.get("pov", ""), ""]
    s = style.get("sentence_stats") or {}
    if s or stats:
        lines += ["## 句长与对话数据", "", "| 指标 | 数值 |", "|---|---|"]
        for k, label in (("sentence_avg", "平均句长"), ("sentence_median", "句长中位数"),
                         ("sentence_p90", "句长 P90"), ("long_sentence_ratio", "长句占比"),
                         ("short_sentence_ratio", "短句占比"), ("dialogue_ratio", "对话占比")):
            v = s.get(k, stats.get(k))
            if v is not None:
                lines.append("| %s | %s |" % (label, v))
        lines.append("")
        lines += ["> 数据只描述“这本书长什么样”，不是好坏标准；写自己的书时用来对照，不要硬抄。", ""]
    if style.get("hook_distribution"):
        lines += ["## 章末钩子类型", "", "| 类型 | 占比 |", "|---|---|"]
        for k, v in style["hook_distribution"].items():
            lines.append("| %s | %.0f%% |" % (k, v * 100))
        lines.append("")
    if style.get("openings"):
        lines += ["## 开篇样本", ""]
        for o in style["openings"]:
            lines += ["### %s · %s" % (o.get("chapter", ""), o.get("type", "")), ""]
            if o.get("quote"):
                lines.append(quote_block(o.get("chapter", ""), o["quote"]).rstrip())
                lines.append("")
            if o.get("verdict"):
                lines += [o["verdict"], ""]
    if style.get("techniques"):
        lines += ["## 可学技法", ""]
        for t in style["techniques"]:
            lines += ["### %s" % t.get("name", ""), ""]
            if t.get("desc"):
                lines += [t["desc"], ""]
            for e in t.get("examples", [])[:2]:
                lines.append(quote_block(e.get("chapter", ""), e.get("quote", "")).rstrip())
                lines.append("")
            if t.get("imitable_action"):
                lines += ["**怎么用**：%s" % t["imitable_action"], ""]
    if style.get("emotion_curve"):
        lines += ["## 情绪曲线", "", "| 区间 | 峰值章 | 类型 |", "|---|---|---|"]
        for e in style["emotion_curve"]:
            lines.append("| %s | %s | %s |" % (e.get("range", ""), e.get("peak_chapter", ""), e.get("type", "")))
        lines.append("")
    write(out, "05-写作手法.md", "\n".join(lines))


def render_cards(cards, out):
    lines = ["# 卡片索引", "", "卡片是“结论 + 出处”的最小检索单元；写东西时先搜这里，再回原文核对。", ""]
    groups = {}
    for c in cards:
        groups.setdefault(c.get("module", "other"), []).append(c)
    order = [m for m in ("character", "relation", "plot", "foreshadow", "world", "style") if m in groups]
    if order:
        lines += ["**模块索引**：%s" % " · ".join(
            "%s（%d）" % (MODULE_CN.get(m, m), len(groups[m])) for m in order), ""]
    for mod in order:
        if mod not in groups:
            continue
        lines += ["## %s（%d）" % (MODULE_CN.get(mod, mod), len(groups[mod])), ""]
        for c in groups[mod]:
            lines += ["### %s %s" % (c.get("id", ""), c.get("title", "")), ""]
            lines += [c.get("text", ""), ""]
            if c.get("tags"):
                lines += ["标签：%s" % "、".join(c["tags"]), ""]
            for e in c.get("evidence", []):
                lines.append("- %s：%s" % (e.get("chapter", ""), e.get("quote", "")))
            lines.append("")
    write(out, "06-卡片索引.md", "\n".join(lines))


def render_chapters(chapters, out):
    lines = ["# 章节梗概", ""]
    lines += ["> 逐章摘要用于定位，不替代原文。共 %d 章。" % len(chapters), ""]
    for c in chapters:
        lines += ["## %s %s" % (c.get("id", ""), c.get("title", "")), ""]
        meta = []
        if c.get("chars"):
            meta.append("%d 字" % c["chars"])
        if c.get("pov"):
            meta.append("视角：%s" % c["pov"])
        if meta:
            lines += ["（%s）" % " · ".join(meta), ""]
        lines += [c.get("summary", ""), ""]
        if c.get("events"):
            for e in c["events"]:
                lines.append("- %s" % e.get("text", ""))
                if e.get("quote"):
                    lines.append("  > %s" % e["quote"])
            lines.append("")
    write(out, "07-章节梗概.md", "\n".join(lines))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--book", required=True)
    args = ap.parse_args()
    book = os.path.abspath(args.book)
    meta = load_json(os.path.join(book, "book.json"))
    if not meta:
        raise SystemExit("缺 book.json")
    out = os.path.join(book, "docs")
    os.makedirs(out, exist_ok=True)

    chapters = load_jsonl(os.path.join(book, "chapters.jsonl"))
    TITLES.clear()
    for c in chapters:
        TITLES[c.get("id")] = c.get("title", "")
    chars = []
    cdir = os.path.join(book, "characters")
    if os.path.isdir(cdir):
        chars = [load_json(os.path.join(cdir, f)) for f in sorted(os.listdir(cdir))
                 if f.endswith(".json") and not f.startswith("_")]
        chars = [c for c in chars if c.get("id")]
    _rank = {"主角": 0, "男主": 1, "女主": 1, "重要": 2}
    chars.sort(key=lambda c: _rank.get(c.get("role", ""), 3))
    relations = load_json(os.path.join(book, "relations.json"))
    plot = load_json(os.path.join(book, "plot.json"))
    fs = load_json(os.path.join(book, "foreshadow.json"))
    world = load_json(os.path.join(book, "world.json"))
    style = load_json(os.path.join(book, "style.json"))
    stats = load_json(os.path.join(book, "style-stats.json"), {})
    cards = load_jsonl(os.path.join(book, "cards.jsonl"))

    counts = {"chars": len(chars), "relations": len((relations or {}).get("edges", [])),
              "foreshadow": len((fs or {}).get("items", [])), "cards": len(cards),
              "protagonist": next((c.get("name") for c in chars if c.get("role") in ("主角", "男主", "女主")), "—")}
    render_overview(meta, chapters, counts, out)
    if world:
        render_world(world, out)
    if chars:
        render_characters(chars, relations, out)
    if plot:
        render_plot(plot, out)
    if fs:
        render_foreshadow(fs, out)
    if style:
        render_style(style, stats, out)
    if cards:
        render_cards(cards, out)
    if chapters:
        render_chapters(chapters, out)
    print("完成：%s" % out)


if __name__ == "__main__":
    main()
