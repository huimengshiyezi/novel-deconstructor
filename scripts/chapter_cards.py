#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""从章节事实层补“每章一张摘要卡”，让检索能落到每一章。

用法: python chapter_cards.py <book_dir> [--force]
- 每章生成 1 张 atomic 卡（id `X-CHxxxx`），text=该章 summary，tags=出场人物，
  evidence=该章第一条事件的引文；已有同 id 卡则更新。
- 只补“章”级事实，不替代六模块的主题卡；主题卡仍由质检员写。
"""
import json
import os
import sys


def load_jsonl(path):
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python chapter_cards.py <book_dir>")
    book = os.path.abspath(sys.argv[1])
    chapters = load_jsonl(os.path.join(book, "chapters.jsonl"))
    path = os.path.join(book, "cards.jsonl")
    cards = load_jsonl(path) if os.path.exists(path) else []
    by_id = {c.get("id"): c for c in cards}
    added = 0
    for ch in chapters:
        cid = "X-%s" % ch["id"]
        ev = ch.get("events") or []
        quote = next((e.get("quote") for e in ev if e.get("quote")), "")
        if not quote:
            continue
        card = {
            "id": cid, "level": "atomic", "module": "plot",
            "title": ch.get("title") or ch["id"],
            "text": " ".join([ch.get("summary") or ""] + [e.get("text", "") for e in ev]),
            "tags": ch.get("characters") or [], "evidence": [{"chapter": ch["id"], "quote": quote}],
            "confidence": "high",
        }
        if cid in by_id:
            by_id[cid].update(card)
        else:
            cards.append(card)
            by_id[cid] = card
            added += 1
    with open(path, "w", encoding="utf-8") as f:
        for c in cards:
            f.write(json.dumps(c, ensure_ascii=False) + "\n")
    print("chapter cards：新增 %d，总数 %d" % (added, len(cards)))


if __name__ == "__main__":
    main()
