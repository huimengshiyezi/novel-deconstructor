#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""汇总章节事实层里出现过的候选名，生成 _review/aliases.md 供人工确认。

用法:
  python collect_aliases.py <book_dir>                 # 出 Markdown
  python collect_aliases.py <book_dir> --write-registry # 同时出初版 characters/_registry.json

_registry.json 格式：
  {"aliases": {"别名或候选名": "C-xxx"}, "unresolved": ["未定名", ...]}
  已能确定（正名、精确别名、候选名是某正名的子串）的自动填 id；
  其余填 "" 并列入 unresolved，等人工补。空值不会被 query 使用。
"""
import argparse
import json
import os
from collections import Counter


def load_jsonl(path):
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def suggest(cand, chars):
    """给未归并候选一个建议 id：子串互相包含才算，避免过度联想。"""
    for cid, name, aliases in chars:
        pool = [name] + aliases
        for p in pool:
            if not p:
                continue
            if cand in p or p in cand:
                return cid, p
    return "", ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--write-registry", action="store_true")
    args = ap.parse_args()
    book = os.path.abspath(args.book)

    counter = Counter()
    first_ch = {}
    for row in load_jsonl(os.path.join(book, "chapters.jsonl")):
        for name in row.get("characters", []) or []:
            name = (name or "").strip()
            if not name:
                continue
            counter[name] += 1
            first_ch.setdefault(name, row["id"])

    chars = []  # (id, name, aliases)
    name_to_id = {}
    cdir = os.path.join(book, "characters")
    if os.path.isdir(cdir):
        for fn in sorted(os.listdir(cdir)):
            if not fn.endswith(".json") or fn.startswith("_"):
                continue
            ch = json.load(open(os.path.join(cdir, fn), encoding="utf-8"))
            cid = ch.get("id")
            name = ch.get("name", cid)
            aliases = [a for a in (ch.get("aliases") or []) if a]
            chars.append((cid, name, aliases))
            for p in [name] + aliases:
                name_to_id[p] = cid

    rows = []
    registry = {}
    unresolved = []
    for name, n in counter.most_common():
        target = name_to_id.get(name, "")
        note = ""
        if not target:
            target, matched = suggest(name, chars)
            if target:
                note = "建议归并到「%s」" % matched
        if not target:
            unresolved.append(name)
        registry[name] = target
        rows.append((name, n, first_ch[name], target or "（未归并）", note))

    out_dir = os.path.join(book, "_review")
    os.makedirs(out_dir, exist_ok=True)
    out = os.path.join(out_dir, "aliases.md")
    lines = ["# 别名归并待确认", "",
             "候选名来自 chapters.jsonl 的 `characters` 字段；出现次数按“章”计。",
             "确认后把 `aliases.md` 的结论写进 `characters/_registry.json`（别名 → 人物 id），"
             "**不要自动合并人物档**；空值表示未定，query 不会使用。", "",
             "| 候选名 | 出现章数 | 首现章 | 当前归并到 | 备注 |",
             "|---|---|---|---|---|"]
    for name, n, ch, target, note in rows:
        lines.append("| %s | %d | %s | %s | %s |" % (name, n, ch, target, note))
    lines += ["", "## 未归并候选", ""]
    todo = [r for r in rows if r[3] == "（未归并）"]
    if todo:
        for name, n, ch, _, note in todo:
            lines.append("- `%s`（%d 章，首现 %s）%s" % (name, n, ch, ("；" + note) if note else ""))
    else:
        lines.append("- 无：所有候选名都已出现在人物档的正名或别名里。")
    with open(out, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")
    print("写出 %s（候选 %d 个，未归并 %d 个）" % (out, len(rows), len(todo)))

    if args.write_registry:
        reg_path = os.path.join(cdir, "_registry.json")
        payload = {
            "_note": "别名 → 人物 id；空串=未定，query 忽略。格式见 SKILL.md 阶段 1。",
            "aliases": registry,
            "unresolved": unresolved,
        }
        with open(reg_path, "w", encoding="utf-8") as f:
            json.dump(payload, f, ensure_ascii=False, indent=2)
        print("写出 %s（已填 %d / 未定 %d）" % (
            reg_path, sum(1 for v in registry.values() if v), len(unresolved)))


if __name__ == "__main__":
    main()
