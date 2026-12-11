#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""校验一本书的拆解产物：结构、id、章节引用、引文可查。

用法: python validate.py ../_拆解库/demo
退出码: 0 无 ERROR；1 有 ERROR。
"""
import json
import os
import re
import sys

WS = re.compile(r"\s+")


def norm(s):
    return WS.sub("", s or "")


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def load_jsonl(path):
    out = []
    if not os.path.exists(path):
        return out
    for i, line in enumerate(open(path, encoding="utf-8"), 1):
        line = line.strip()
        if line:
            out.append(json.loads(line))
    return out


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python validate.py <book_dir>")
    book = os.path.abspath(sys.argv[1])
    errs, warns = [], []

    meta = load_json(os.path.join(book, "book.json"))
    if not meta:
        sys.exit("ERROR: 缺 book.json")
    chapters = load_jsonl(os.path.join(book, "chapters.jsonl"))
    if not chapters:
        sys.exit("ERROR: 缺 chapters.jsonl")

    ids = [c.get("id") for c in chapters]
    if len(ids) != len(set(ids)):
        errs.append("chapters.jsonl 有重复 id")
    source = {}
    for c in chapters:
        fp = os.path.join(book, c.get("file", ""))
        if not os.path.exists(fp):
            errs.append("%s 缺原文 %s" % (c["id"], c.get("file")))
            continue
        txt = open(fp, encoding="utf-8").read()
        source[c["id"]] = norm(txt)
        if abs(len(txt) - c.get("chars", 0)) > 2:
            warns.append("%s 字数不符: 记录 %s / 实际 %s" % (c["id"], c.get("chars"), len(txt)))

    def check_quote(quote, chap, where):
        if not quote:
            errs.append("%s 引文为空" % where)
            return
        if chap not in source:
            errs.append("%s 引用不存在的章 %s" % (where, chap))
            return
        if norm(quote) not in source[chap]:
            errs.append("%s 引文在 %s 中找不到: %s" % (where, chap, quote[:40]))

    # 章节事实层
    for c in chapters:
        for k, ev in enumerate(c.get("events", [])):
            check_quote(ev.get("quote"), c["id"], "%s.events[%d]" % (c["id"], k))

    # 人物
    cdir = os.path.join(book, "characters")
    char_ids = set()
    char_names = []  # (正名, 别名集合, id)
    if os.path.isdir(cdir):
        for fn in sorted(os.listdir(cdir)):
            if not fn.endswith(".json") or fn.startswith("_"):
                continue
            ch = load_json(os.path.join(cdir, fn))
            cid = ch.get("id")
            if cid in char_ids:
                errs.append("人物 id 重复: %s" % cid)
            char_ids.add(cid)
            names = {ch.get("name", "")} | set(ch.get("aliases", []) or [])
            names.discard("")
            char_names.append((names, cid))
            for k, ev in enumerate(ch.get("evidence", []) or []):
                check_quote(ev.get("quote"), ev.get("chapter"), "%s.evidence[%d]" % (fn, k))
            for k, kc in enumerate(ch.get("key_choices", []) or []):
                check_quote(kc.get("quote"), kc.get("chapter"), "%s.key_choices[%d]" % (fn, k))
            for k, a in enumerate(ch.get("arc", []) or []):
                if a.get("quote"):
                    check_quote(a.get("quote"), a.get("chapter"), "%s.arc[%d]" % (fn, k))
            death = ch.get("death_chapter")
            if death:
                for kc in ch.get("key_choices", []) or []:
                    if kc.get("chapter") and kc["chapter"] > death:
                        errs.append("%s 死后出场: key_choices[%s] > %s" % (cid, kc.get("chapter"), death))

    # 引文串用检查：同一句引文被两个以上人物当作自己的证据 → 高概率错引
    quote_owners = {}
    for fn in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
        if not fn.endswith(".json") or fn.startswith("_"):
            continue
        ch = load_json(os.path.join(cdir, fn))
        for item in (ch.get("evidence", []) or []) + (ch.get("key_choices", []) or []):
            q = norm(item.get("quote"))
            if q:
                quote_owners.setdefault(q, set()).add(ch.get("id", fn))
    for q, owners in quote_owners.items():
        if len(owners) > 1:
            warns.append("同一引文被多人引用（%s）: %s" % ("、".join(sorted(owners)), q[:30]))

    # 别名冲突：同一别名出现在两个人物档的正确性检查
    alias_owner = {}
    for fn in sorted(os.listdir(cdir)) if os.path.isdir(cdir) else []:
        if not fn.endswith(".json") or fn.startswith("_"):
            continue
        ch = load_json(os.path.join(cdir, fn))
        cid = ch.get("id")
        for a in {ch.get("name", "")} | set(ch.get("aliases", []) or []):
            if not a:
                continue
            if a in alias_owner and alias_owner[a] != cid:
                errs.append("别名一对多: 「%s」同时属于 %s 与 %s" % (a, alias_owner[a], cid))
            alias_owner[a] = cid

    # 别名注册表（可选）：别名 → id，空值=未定
    reg_path = os.path.join(cdir, "_registry.json")
    if os.path.isfile(reg_path):
        reg = load_json(reg_path, {})
        for alias, cid in (reg.get("aliases") or {}).items():
            if not cid:
                continue
            if cid not in char_ids:
                errs.append("_registry.json 的「%s」指向不存在的人物 id: %s" % (alias, cid))
            elif alias in alias_owner and alias_owner[alias] != cid:
                errs.append("_registry.json 的「%s」与人物档冲突: 注册 %s / 档案 %s"
                            % (alias, cid, alias_owner[alias]))
        for name in reg.get("unresolved") or []:
            if (reg.get("aliases") or {}).get(name):
                errs.append("_registry.json 的 unresolved 项已有归属: %s" % name)

    # 关系
    rel = load_json(os.path.join(book, "relations.json"), {})
    for e in rel.get("edges", []) or []:
        for end in ("from", "to"):
            if e.get(end) not in char_ids:
                errs.append("关系 %s 的 %s 不在人物档: %s" % (e.get("id"), end, e.get(end)))
        for k, ev in enumerate(e.get("evidence", []) or []):
            check_quote(ev.get("quote"), ev.get("chapter"), "relations.%s.evidence[%d]" % (e.get("id"), k))
        for k, ch in enumerate(e.get("changes", []) or []):
            check_quote(ch.get("quote"), ch.get("chapter"), "relations.%s.changes[%d]" % (e.get("id"), k))

    # 伏笔
    fore = load_json(os.path.join(book, "foreshadow.json"), {})
    for it in fore.get("items", []) or []:
        check_quote(it.get("plant_quote"), it.get("plant_chapter"), "foreshadow.%s.plant" % it.get("id"))
        if it.get("status") == "paid" or it.get("payoff_chapter"):
            check_quote(it.get("payoff_quote"), it.get("payoff_chapter"), "foreshadow.%s.payoff" % it.get("id"))
            if it.get("payoff_chapter") and it.get("plant_chapter") and it["payoff_chapter"] < it["plant_chapter"]:
                errs.append("伏笔 %s 回收早于埋设" % it.get("id"))

    # 剧情
    plot = load_json(os.path.join(book, "plot.json"), {})
    for section in ("mainline", "turning_points", "climaxes", "sublines"):
        for b in plot.get(section, []) or []:
            if b.get("chapter") and b["chapter"] not in source:
                errs.append("plot.%s 引用不存在的章 %s" % (section, b["chapter"]))
            if b.get("quote"):
                check_quote(b.get("quote"), b.get("chapter"), "plot.%s" % section)
            for k, beat in enumerate(b.get("beats", []) or []):
                if beat.get("quote"):
                    check_quote(beat.get("quote"), beat.get("chapter"), "plot.%s.beats[%d]" % (section, k))

    # 世界观
    world = load_json(os.path.join(book, "world.json"), {})
    for k, r in enumerate(world.get("rules", []) or []):
        check_quote(r.get("quote"), r.get("chapter"), "world.rules[%d]" % k)
        if not r.get("cost"):
            warns.append("world.rules[%d] 没有代价" % k)

    # 文风
    style = load_json(os.path.join(book, "style.json"), {})
    for k, tech in enumerate(style.get("techniques", []) or []):
        for j, ex in enumerate(tech.get("examples", []) or []):
            check_quote(ex.get("quote"), ex.get("chapter"), "style.techniques[%d].examples[%d]" % (k, j))
        if not tech.get("imitable_action"):
            warns.append("style.techniques[%d] 缺可照抄动作" % k)

    # 卡片
    cards = load_jsonl(os.path.join(book, "cards.jsonl"))
    card_ids = set()
    for k, card in enumerate(cards):
        cid = card.get("id")
        if cid in card_ids:
            errs.append("卡片 id 重复: %s" % cid)
        card_ids.add(cid)
        if card.get("module") not in ("character", "relation", "plot", "foreshadow", "world", "style"):
            errs.append("卡片 %s 的 module 非法: %s" % (cid, card.get("module")))
        conf = card.get("confidence")
        if conf not in ("high", "medium", "low") and not (isinstance(conf, (int, float)) and 0 <= conf <= 1):
            errs.append("卡片 %s 的 confidence 非法: %r（high/medium/low 或 0-1）" % (cid, conf))
        if not card.get("evidence"):
            warns.append("卡片 %s 没有 evidence" % cid)
        for j, ev in enumerate(card.get("evidence", []) or []):
            check_quote(ev.get("quote"), ev.get("chapter"), "cards[%d].evidence[%d] (%s)" % (k, j, card.get("id")))

    # 章节覆盖：source 文件数 == chapters 行数，且每章有事件
    sdir = os.path.join(book, "source")
    if os.path.isdir(sdir):
        n_src = len([f for f in os.listdir(sdir) if f.endswith(".md")])
        if n_src != len(chapters):
            errs.append("章节覆盖不全: source %d 个文件 / chapters %d 行" % (n_src, len(chapters)))
    for c in chapters:
        if not c.get("events"):
            warns.append("%s 没有 events" % c["id"])

    # 可读文档是否已渲染
    docs_dir = os.path.join(book, "docs")
    expect = ["00-总览.md", "01-世界观.md", "02-人物志.md", "03-剧情线.md",
              "04-伏笔表.md", "05-写作手法.md", "06-卡片索引.md", "07-章节梗概.md"]
    missing = [f for f in expect if not os.path.exists(os.path.join(docs_dir, f))]
    if missing:
        warns.append("docs 未渲染或缺文件: %s（跑 render_docs.py）" % "、".join(missing))

    # 文档/报告过期检查：数据文件比 docs、report 新 → 提示重渲染
    ch_mtime = os.path.getmtime(os.path.join(book, "chapters.jsonl")) if chapters else 0
    for label, p in [("docs/00-总览.md", os.path.join(docs_dir, "00-总览.md")),
                     ("report.md", os.path.join(book, "report.md"))]:
        if os.path.exists(p) and ch_mtime and os.path.getmtime(p) < ch_mtime:
            warns.append("%s 比 chapters.jsonl 旧，可能已过期（重跑 render_docs.py / render_report.py）" % label)

    print("章: %d | 人物: %d | 关系: %d | 伏笔: %d | 卡片: %d"
          % (len(chapters), len(char_ids), len(rel.get("edges", []) or []),
             len(fore.get("foreshadows") or fore.get("items") or []), len(cards)))
    for w in warns:
        print("[WARN] " + w)
    if errs:
        for e in errs:
            print("[ERROR] " + e)
        print("结论: 不可交付（ERROR %d / WARN %d）" % (len(errs), len(warns)))
        sys.exit(1)
    print("结论: 通过（WARN %d）" % len(warns))


if __name__ == "__main__":
    main()
