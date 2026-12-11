#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""合并 _state/chapters-*.jsonl 到 chapters.jsonl（按 id 覆盖，保留顺序）。

用法: python merge_chapters.py ../_拆解库/demo
"""
import glob
import json
import os
import shutil
import sys
import time


def main():
    if len(sys.argv) < 2:
        sys.exit("用法: python merge_chapters.py <book_dir> [--keep]")
    book = os.path.abspath(sys.argv[1])
    keep = "--keep" in sys.argv[2:]
    base_path = os.path.join(book, "chapters.jsonl")
    base = [json.loads(x) for x in open(base_path, encoding="utf-8") if x.strip()]
    by_id = {r["id"]: r for r in base}
    order = [r["id"] for r in base]

    files = sorted(glob.glob(os.path.join(book, "_state", "chapters-*.jsonl")))
    merged = 0
    for fp in files:
        for line in open(fp, encoding="utf-8"):
            if not line.strip():
                continue
            row = json.loads(line)
            cid = row.get("id")
            if not cid:
                continue
            if cid not in by_id:
                order.append(cid)
            old = by_id.get(cid, {})
            old.update(row)
            by_id[cid] = old
            merged += 1

    with open(base_path, "w", encoding="utf-8") as f:
        for cid in order:
            f.write(json.dumps(by_id[cid], ensure_ascii=False) + "\n")

    if files and not keep:
        arc = os.path.join(book, "_state", "merged-%s" % time.strftime("%Y%m%d-%H%M%S"))
        os.makedirs(arc, exist_ok=True)
        for fp in files:
            shutil.move(fp, os.path.join(arc, os.path.basename(fp)))
            stem = os.path.splitext(os.path.basename(fp))[0]
            num = stem.rsplit("-", 1)[-1]
            with open(os.path.join(book, "_state", "batch-%s.done" % num), "w", encoding="utf-8") as f:
                f.write("%s %s\n" % (os.path.basename(fp), time.strftime("%Y-%m-%d %H:%M:%S")))
        print("批次文件已归档到 %s（想保留在原处加 --keep）" % arc)

    done = sum(1 for r in by_id.values() if r.get("events"))
    print("合并 %d 条（来自 %d 个批次文件）；事实层完成 %d/%d 章"
          % (merged, len(files), done, len(order)))


if __name__ == "__main__":
    main()
