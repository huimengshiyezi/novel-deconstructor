#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""为 cards.jsonl 建 BM25 索引（index.json）。

用法: python build_index.py ../_拆解库/demo
"""
import json
import math
import os
import re
import sys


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


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python build_index.py <book_dir>")
    book = os.path.abspath(sys.argv[1])
    path = os.path.join(book, "cards.jsonl")
    if not os.path.exists(path):
        sys.exit("缺 cards.jsonl")

    docs, df = [], {}
    for line in open(path, encoding="utf-8"):
        if not line.strip():
            continue
        c = json.loads(line)
        text = " ".join([c.get("title", ""), c.get("text", ""), " ".join(c.get("tags", []) or [])])
        tf = {}
        # 标题/标签加权：同一个人名出现在标题或 tags 里，比正文提一次更强
        for field, weight in (("title", 3), ("tags", 2), ("text", 1)):
            val = c.get(field, "")
            s = " ".join(val) if isinstance(val, list) else (val or "")
            for t in tok(s):
                tf[t] = tf.get(t, 0) + weight
        dl = sum(tf.values())
        docs.append({
            "id": c.get("id"), "level": c.get("level"), "module": c.get("module"),
            "title": c.get("title"), "text": c.get("text"), "tags": c.get("tags", []),
            "evidence": c.get("evidence", []), "confidence": c.get("confidence"),
            "tf": tf, "dl": dl,
        })
        for t in tf:
            df[t] = df.get(t, 0) + 1

    if not docs:
        sys.exit("cards.jsonl 为空")
    N = len(docs)
    avgdl = sum(d["dl"] for d in docs) / N
    index = {"N": N, "avgdl": avgdl, "k1": 1.5, "b": 0.75, "df": df, "docs": docs}
    out = os.path.join(book, "index.json")
    with open(out, "w", encoding="utf-8") as f:
        json.dump(index, f, ensure_ascii=False)
    print("索引完成: %d 张卡 | 词表 %d | %.1f KB" % (N, len(df), os.path.getsize(out) / 1024))


if __name__ == "__main__":
    main()
