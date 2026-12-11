#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""用「金问题」对检索做回归评测：问题 → 期望命中的章节 → 看 Top-K 是否命中。

用法:
  python eval.py <book_dir>                          # 读 _review/golden-questions.jsonl
  python eval.py <book_dir> --make-golden 20         # 从卡片自动生成 20 条（基线，可再人工改）
  python eval.py <book_dir> --write-template         # 生成 20 条空模板，等人工填写
  python eval.py <book_dir> --topk 3 --threshold 0.8 --json

金问题格式（JSONL，一行一条）:
  {"query": "沈砚为什么恨秦九", "chapters": ["CH0004"], "note": "可选"}
评分：Top-K 文档里只要有一条证据章节落在期望集合内即命中；同时给出章节级 MRR。
退出码：命中率低于 --threshold 时返回 1（做 CI/回归门禁用）。
"""
import argparse
import json
import math
import os
import sys

from query import tok, tw

BASE = os.path.dirname(os.path.abspath(__file__))


def load_jsonl(path):
    return [json.loads(x) for x in open(path, encoding="utf-8") if x.strip()]


def build_alias_groups(book):
    """与 query.py 同源：人物档正名/别名 + _registry 已确认别名。"""
    import glob
    char_dir = os.path.join(book, "characters")
    groups, id2name = [], {}
    if not os.path.isdir(char_dir):
        return groups
    for p in glob.glob(os.path.join(char_dir, "*.json")):
        if os.path.basename(p).startswith("_"):
            continue
        c = json.load(open(p, encoding="utf-8"))
        g = {c.get("name", "")} | set(c.get("aliases", []) or [])
        g.discard("")
        if g:
            groups.append(g)
            id2name[c.get("id")] = c.get("name", "")
    reg_path = os.path.join(char_dir, "_registry.json")
    if os.path.exists(reg_path):
        reg = json.load(open(reg_path, encoding="utf-8")).get("aliases", {}) or {}
        for alias, cid in reg.items():
            name = id2name.get(cid)
            if name:
                for g in groups:
                    if name in g:
                        g.add(alias)
    return groups


def expand(q, groups):
    q = dict(q)
    for g in groups:
        if any(n in args_query for n in g):
            for n in g:
                if n in args_query:
                    continue
                for t in tok(n):
                    q[t] = q.get(t, 0) + 0.3
    return q


def score_docs(idx, q, topk):
    k1, b, avgdl = idx["k1"], idx["b"], idx["avgdl"]
    N, df = idx["N"], idx["df"]
    scored = []
    for d in idx["docs"]:
        s, dl = 0.0, d.get("dl", 0.0)
        for t, qf in q.items():
            f = d["tf"].get(t, 0)
            if not f:
                continue
            idf = math.log(1 + (N - df.get(t, 0) + 0.5) / (df.get(t, 0) + 0.5))
            s += tw(t) * idf * (qf * f * (k1 + 1)) / (f + k1 * (1 - b + b * dl / avgdl))
        if s > 0:
            scored.append((s, d))
    scored.sort(key=lambda x: -x[0])
    return scored[:topk], scored


def main():
    global args_query
    ap = argparse.ArgumentParser()
    ap.add_argument("book")
    ap.add_argument("--file", default=None)
    ap.add_argument("--topk", type=int, default=3)
    ap.add_argument("--threshold", type=float, default=0.8)
    ap.add_argument("--make-golden", type=int, default=0, metavar="N")
    ap.add_argument("--write-template", action="store_true")
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()

    book = os.path.abspath(args.book)
    meta = {}
    bp = os.path.join(book, "book.json")
    if os.path.exists(bp):
        meta = json.load(open(bp, encoding="utf-8"))
    idx_path = os.path.join(book, "index.json")
    if not os.path.exists(idx_path):
        sys.exit("缺 index.json，先跑 build_index.py")
    idx = json.load(open(idx_path, encoding="utf-8"))
    gf = args.file or os.path.join(book, "_review", "golden-questions.jsonl")
    os.makedirs(os.path.dirname(gf), exist_ok=True)

    if args.write_template:
        if os.path.exists(gf) and not args.force:
            sys.exit("已存在 %s；覆盖加 --force" % gf)
        with open(gf, "w", encoding="utf-8") as f:
            for i in range(1, 21):
                f.write(json.dumps({"query": "问题 %d（改我）" % i, "chapters": [], "note": ""},
                                   ensure_ascii=False) + "\n")
        print("写出空模板 %s（20 条），填好 chapters 再跑 eval" % gf)
        return

    if args.make_golden:
        if os.path.exists(gf) and not args.force:
            sys.exit("已存在 %s；覆盖加 --force" % gf)
        rows = []
        for d in idx["docs"]:
            ev = d.get("evidence") or []
            chs = []
            for e in ev:
                c = e.get("chapter")
                if c and c not in chs:
                    chs.append(c)
            if not chs:
                continue
            q = "《%s》里「%s」是怎么回事？" % (meta.get("title", os.path.basename(book)),
                                              d.get("title") or d.get("summary", "")[:16])
            rows.append({"query": q, "chapters": chs, "note": "自动生成基线"})
            if len(rows) >= args.make_golden:
                break
        with open(gf, "w", encoding="utf-8") as f:
            for r in rows:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print("写出 %d 条金问题 %s（自动基线，建议人工改写问句、去掉答案词）" % (len(rows), gf))
        return

    if not os.path.exists(gf):
        sys.exit("缺金问题文件 %s；先 --write-template 或 --make-golden N" % gf)
    rows = [r for r in load_jsonl(gf) if r.get("query") and r.get("chapters")]
    if not rows:
        sys.exit("金问题文件为空：%s" % gf)
    groups = build_alias_groups(book)
    hit, mrr, detail = 0, 0.0, []
    for i, r in enumerate(rows, 1):
        args_query = r["query"]
        q = {}
        for t in tok(args_query):
            q[t] = q.get(t, 0) + 1
        q = expand(q, groups)
        top, allscored = score_docs(idx, q, args.topk)
        want = set(r["chapters"])
        top_chs = []
        for _, d in top:
            for e in d.get("evidence") or []:
                if e.get("chapter") and e["chapter"] not in top_chs:
                    top_chs.append(e["chapter"])
        ok = any(c in want for c in top_chs)
        hit += 1 if ok else 0
        rank = 0
        for k, (_, d) in enumerate(allscored, 1):
            if any(e.get("chapter") in want for e in (d.get("evidence") or [])):
                rank = k
                break
        mrr += 1.0 / rank if rank else 0.0
        detail.append({"q": r["query"], "want": r["chapters"], "got": top_chs[:args.topk], "hit": ok})
    rate = hit / len(rows)
    out = {"book": os.path.basename(book), "n": len(rows), "topk": args.topk,
           "hit": hit, "hit_rate": round(rate, 4), "mrr": round(mrr / len(rows), 4),
           "threshold": args.threshold, "pass": rate >= args.threshold, "detail": detail}
    if args.json:
        print(json.dumps(out, ensure_ascii=False, indent=2))
    else:
        for i, d in enumerate(detail, 1):
            print("%s %2d. %s | 期望 %s | Top%d %s" % (
                "✓" if d["hit"] else "✗", i, d["q"][:28], ",".join(d["want"]), args.topk,
                ",".join(d["got"]) or "（无）"))
        print("\n命中 %d/%d = %.1f%%，MRR %.3f，%s（阈值 %.0f%%）" % (
            hit, len(rows), rate * 100, mrr / len(rows), "PASS" if rate >= args.threshold else "FAIL",
            args.threshold * 100))
    sys.exit(0 if rate >= args.threshold else 1)


if __name__ == "__main__":
    main()
