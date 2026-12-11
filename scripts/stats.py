#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""统计一本书的文体指标，写 style-stats.json。

用法: python stats.py ../_拆解库/demo
"""
import json
import os
import re
import statistics
import sys

SENT_END = re.compile(r"[。！？!?…]+")
DIALOG = re.compile(r"[「『“\"]")


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python stats.py <book_dir>")
    book = os.path.abspath(sys.argv[1])
    chapters = [json.loads(x) for x in open(os.path.join(book, "chapters.jsonl"), encoding="utf-8") if x.strip()]

    sent_lens, paras = [], 0
    dial_chars = total_chars = 0
    hooks = {}
    for c in chapters:
        p = os.path.join(book, c["file"])
        if not os.path.exists(p):
            continue
        txt = open(p, encoding="utf-8").read()
        total_chars += len(txt)
        for para in [x for x in re.split(r"\n\s*\n", txt) if x.strip()]:
            paras += 1
            if DIALOG.search(para):
                dial_chars += len(para)
        for s in SENT_END.split(txt):
            s = s.strip()
            if s:
                sent_lens.append(len(s))
        if c.get("hook_type"):
            hooks[c["hook_type"]] = hooks.get(c["hook_type"], 0) + 1

    sent_lens.sort()
    def pct(p):
        return sent_lens[int(len(sent_lens) * p)] if sent_lens else 0
    clens = [c.get("chars", 0) for c in chapters]
    out = {
        "chapters": len(chapters),
        "total_chars": total_chars,
        "sentence_avg": round(sum(sent_lens) / len(sent_lens), 1) if sent_lens else 0,
        "sentence_median": pct(0.5),
        "sentence_p90": pct(0.9),
        "long_sentence_ratio": round(sum(1 for x in sent_lens if x > 40) / len(sent_lens), 3) if sent_lens else 0,
        "short_sentence_ratio": round(sum(1 for x in sent_lens if x <= 10) / len(sent_lens), 3) if sent_lens else 0,
        "dialogue_ratio": round(dial_chars / total_chars, 3) if total_chars else 0,
        "paragraph_avg_chars": round(total_chars / paras, 1) if paras else 0,
        "chapter_chars": {"min": min(clens) if clens else 0, "max": max(clens) if clens else 0,
                          "avg": round(sum(clens) / len(clens), 1) if clens else 0},
        "hook_distribution": hooks,
    }
    with open(os.path.join(book, "style-stats.json"), "w", encoding="utf-8") as f:
        json.dump(out, f, ensure_ascii=False, indent=2)
    print(json.dumps(out, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
