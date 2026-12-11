#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""检索一本书的拆解卡片（BM25）。

用法:
  python query.py --book demo "沈砚为什么恨秦九"
  python query.py --book demo --module foreshadow "钥匙"
  python query.py --book demo --character 沈砚 --top 5 --json
  python query.py --book demo --chapter CH0004 "铜钥匙"
"""
import argparse
import glob
import json
import math
import os
import re
import sys

BASE = os.path.dirname(os.path.abspath(__file__))


def tok(s):
    toks = [m.group(0).lower() for m in re.finditer(r"[A-Za-z0-9]+", s or "")]
    cjk = "".join(re.findall(r"[一-鿿]", s or ""))
    for i, ch in enumerate(cjk):
        toks.append(ch)
        if i + 1 < len(cjk):
            toks.append(cjk[i:i + 2])
        if i + 2 < len(cjk):
            toks.append(cjk[i:i + 3])
    return toks


def tw(t):
    """单字权重降噪：中文单字匹配歧义大，只给 0.25；双字词/英文词正常。"""
    return 1.0 if len(t) >= 2 else 0.25


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--book", required=True, help="书库下的 slug 或目录路径")
    ap.add_argument("--books-root", default=os.path.join(os.path.dirname(BASE), "..", "_拆解库"))
    ap.add_argument("--module", default=None,
                    choices=["character", "relation", "plot", "foreshadow", "world", "style"])
    ap.add_argument("--character", default=None)
    ap.add_argument("--chapter", default=None)
    ap.add_argument("--top", type=int, default=5)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    book = args.book if os.path.isdir(args.book) else os.path.join(args.books_root, args.book)
    idx_path = os.path.join(book, "index.json")
    if not os.path.exists(idx_path):
        sys.exit("缺 index.json，先跑 build_index.py")
    idx = json.load(open(idx_path, encoding="utf-8"))
    k1, b, avgdl = idx["k1"], idx["b"], idx["avgdl"]
    N, df = idx["N"], idx["df"]

    q = {}
    for t in tok(args.query):
        q[t] = q.get(t, 0) + 1

    # 别名扩展：问句里出现某人正名/别名时，把同组其他称呼也加进查询词
    char_dir = os.path.join(book, "characters")
    alias_groups = []
    registry = {}
    reg_path = os.path.join(char_dir, "_registry.json")
    if os.path.exists(reg_path):
        registry = json.load(open(reg_path, encoding="utf-8")).get("aliases", {}) or {}
    if os.path.isdir(char_dir):
        for p in glob.glob(os.path.join(char_dir, "*.json")):
            if os.path.basename(p).startswith("_"):
                continue
            c = json.load(open(p, encoding="utf-8"))
            group = {c.get("name", "")} | set(c.get("aliases", []) or [])
            group.discard("")
            if group:
                alias_groups.append(group)
    # registry 里已确认的别名并进对应组（空值=未定，忽略）
    if registry:
        by_id = {}
        for alias, cid in registry.items():
            if cid:
                by_id.setdefault(cid, set()).add(alias)
        if by_id:
            for p in glob.glob(os.path.join(char_dir, "*.json")):
                if os.path.basename(p).startswith("_"):
                    continue
                c = json.load(open(p, encoding="utf-8"))
                if c.get("id") in by_id:
                    name = c.get("name", "")
                    for g in alias_groups:
                        if name in g:
                            g.update(by_id[c["id"]])
    for group in alias_groups:
        if any(n in args.query for n in group):
            for n in group:
                if n not in args.query:
                    for t in tok(n):
                        # 别名扩展只做温和加权，避免同人不同称呼的章节挤掉真正讨论该问题的章节
                        q[t] = q.get(t, 0) + 0.3

    char_names = {args.character} if args.character else set()
    if args.character:
        reg_path = os.path.join(char_dir, "_registry.json")
        if os.path.exists(reg_path):
            for cand in json.load(open(reg_path, encoding="utf-8")).get("aliases", {}):
                char_names.add(cand)
        for p in glob.glob(os.path.join(char_dir, "*.json")):
            if os.path.basename(p).startswith("_"):
                continue
            c = json.load(open(p, encoding="utf-8"))
            if args.character in (c.get("id"), c.get("name")):
                char_names.update([c.get("id", ""), c.get("name", "")])
                char_names.update(c.get("aliases", []) or [])
        char_names.discard("")

    scored = []
    for d in idx["docs"]:
        if args.module and d.get("module") != args.module:
            continue
        if args.chapter and args.chapter not in [e.get("chapter") for e in d.get("evidence", [])]:
            continue
        if args.character:
            blob = (d.get("text", "") + " " + " ".join(d.get("tags", []) or []) + " " + (d.get("title") or ""))
            if not any(n in blob for n in char_names):
                continue
        s = 0.0
        for t, qtf in q.items():
            f = d["tf"].get(t)
            if not f:
                continue
            n = df.get(t, 0)
            idf = math.log((N - n + 0.5) / (n + 0.5) + 1)
            s += tw(t) * idf * qtf * f * (k1 + 1) / (f + k1 * (1 - b + b * d["dl"] / avgdl))
        if s > 0:
            scored.append((s, d))
    scored.sort(key=lambda x: -x[0])

    if args.json:
        out = []
        for s, d in scored[: args.top]:
            card = {k: v for k, v in d.items() if k not in ("tf", "dl")}
            out.append({"score": round(s, 3), "card": card})
        print(json.dumps(out, ensure_ascii=False, indent=2))
        return

    if not scored:
        print("没有命中。换关键词，或先补 cards.jsonl。")
        return
    for i, (s, d) in enumerate(scored[: args.top], 1):
        print("\n【%d】%s  (%s · %s, score=%.2f)" % (i, d.get("title"), d.get("module"), d.get("id"), s))
        print(d.get("text", ""))
        for e in d.get("evidence", []) or []:
            print('  出处: %s "%s"' % (e.get("chapter"), e.get("quote", "")[:60]))


if __name__ == "__main__":
    main()
