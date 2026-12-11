#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""把一本书切成章节骨架，生成 book.json / source/ / chapters.jsonl。

用法:
  python ingest.py --input book.txt --out ../_拆解库/demo --title "书名"
  python ingest.py --input book.txt --out ../_拆解库/demo --pattern "^第[0-9]+章.*$"
  python ingest.py --input book.txt --out ../_拆解库/demo --chunk 3000 --force

切章优先级: --pattern > 「第N章/回/节/卷」标题行 > Markdown 标题 > 按字数分块。
"""
import argparse
import datetime
import hashlib
import json
import os
import re
import sys

ENCODINGS = ["utf-8-sig", "utf-8", "gb18030", "gbk", "big5"]
CHAPTER_RE = re.compile(
    r"(?m)^\s*((?:第|Chapter\s*)[0-9零一二三四五六七八九十百千万两]{1,10}\s*[章回节卷][^\n]{0,40})\s*$"
)
MD_RE = re.compile(r"(?m)^#{1,3}\s+(.+?)\s*$")
DIGIT_RE = re.compile(r"(?m)^\s*(\d{1,2})\s*$")


def read_text(path):
    raw = open(path, "rb").read()
    for enc in ENCODINGS:
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            continue
    return raw.decode("utf-8", errors="replace"), "utf-8(replace)"


def by_matches(text, matches, use_group=True, next_matches=None, include_head=True):
    if next_matches is None:
        next_matches = matches
    out = []
    for i, m in enumerate(matches):
        title = m.group(1).strip() if use_group and m.groups() else m.group(0).strip()
        start = m.end()
        end = next_matches[i + 1].start() if i + 1 < len(next_matches) else len(text)
        body = text[start:end].strip()
        if body:
            out.append((title, body))
    # 第一个标题之前的内容并入首章
    if include_head and matches and matches[0].start() > 0:
        head = text[: matches[0].start()].strip()
        if head:
            if out:
                out[0] = (out[0][0], head + "\n\n" + out[0][1])
            else:
                out.append(("开篇", head))
    return out


def strip_tomato_header(text):
    """番茄下载的短篇常带「书名/作者/简介/====」头，切章前先剥掉。"""
    head = text[:3000]
    if "书名：" in head and "简介：" in head:
        m = re.search(r"(?m)^=+\s*$", head)
        if m:
            return text[m.end():].lstrip("\r\n")
    return text


def chunk_split(text, chunk):
    paras = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    out, buf, n = [], "", 1
    for p in paras:
        if buf and len(buf) + len(p) > chunk:
            out.append(("片段 %d" % n, buf))
            buf, n = "", n + 1
        buf = (buf + "\n\n" + p).strip()
    if buf:
        out.append(("片段 %d" % n, buf))
    return out


def split_chapters(text, pattern=None, chunk=3000, max_chapters=0, drop_head=False,
                   start_chapter=0, end_chapter=0, skip_toc=True):
    def take(ms, how):
        chapters = by_matches(text, ms, next_matches=ms, include_head=not drop_head)
        # 目录页：书头连续多个超短“章”通常是目录行，跳过（不算正文）
        if skip_toc and len(chapters) >= 5:
            drop = 0
            for _, body in chapters[:30]:
                if len(body.strip()) < 200:
                    drop += 1
                else:
                    break
            if drop >= 5:
                print("检测到书头目录：跳过前 %d 个超短条目" % drop)
                chapters = chapters[drop:]
        # 区间：1-based，闭区间；start=0 表示从第 1 章
        s = max(start_chapter, 1) - 1
        e = end_chapter if end_chapter else None
        if s or e:
            chapters = chapters[s:e]
        if max_chapters:
            chapters = chapters[:max_chapters]
        return chapters, how

    if pattern:
        ms = list(re.compile(pattern, re.M).finditer(text))
        if len(ms) >= 2:
            return take(ms, "custom")
    ms = list(CHAPTER_RE.finditer(text))
    if len(ms) >= 2:
        return take(ms, "chapter-regex")
    ms = list(MD_RE.finditer(text))
    if len(ms) >= 2:
        return take(ms, "markdown")
    ms = list(DIGIT_RE.finditer(text))
    if len(ms) >= 5:
        return take(ms, "digit-section")
    return chunk_split(text, chunk), "chunk"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--input", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--title", default="")
    ap.add_argument("--author", default="")
    ap.add_argument("--genre", default="")
    ap.add_argument("--platform", default="")
    ap.add_argument("--pattern", default=None)
    ap.add_argument("--chunk", type=int, default=3000)
    ap.add_argument("--max-chapters", type=int, default=0,
                    help="只取前 N 章（试拆长篇用，如 --max-chapters 100；与 --start/--end 同用取区间内前 N）")
    ap.add_argument("--start-chapter", type=int, default=0,
                    help="从输入文件的第几章开始（1-based；续拆 101-200 章用 --start-chapter 101 --end-chapter 200）")
    ap.add_argument("--end-chapter", type=int, default=0,
                    help="到第几章结束（1-based，含）")
    ap.add_argument("--no-skip-toc", action="store_true",
                    help="不自动跳过书头目录页（书头连续 5 个以上 <200 字的“章”会被判为目录）")
    ap.add_argument("--drop-head", action="store_true",
                    help="丢掉第一章之前的书名/作者/简介头部，不并入首章")
    ap.add_argument("--slug", default=None)
    ap.add_argument("--force", action="store_true")
    ap.add_argument("--append", action="store_true",
                    help="在已有书上追加新章节（编号接续，不覆盖已拆内容）")
    args = ap.parse_args()

    src = os.path.abspath(args.input)
    out = os.path.abspath(args.out)
    exists = os.path.exists(os.path.join(out, "book.json"))
    if exists and not args.force and not args.append:
        sys.exit("目标已存在 book.json；重切全书加 --force（会覆盖），只追加新章加 --append")

    text, enc = read_text(src)
    text = strip_tomato_header(text)
    chapters, how = split_chapters(text, args.pattern, args.chunk,
                                   args.max_chapters, args.drop_head,
                                   args.start_chapter, args.end_chapter,
                                   not args.no_skip_toc)
    if not chapters:
        sys.exit("切章失败：没有得到任何章节")

    if args.append and exists:
        old_lines = [json.loads(x) for x in open(os.path.join(out, "chapters.jsonl"), encoding="utf-8") if x.strip()]
        book = json.load(open(os.path.join(out, "book.json"), encoding="utf-8"))
        n0 = len(old_lines)
        src_dir = os.path.join(out, "source")
        new_lines = []
        for j, (title, body) in enumerate(chapters, 1):
            i = n0 + j
            cid = "CH%04d" % i
            fn = "%04d.md" % i
            with open(os.path.join(src_dir, fn), "w", encoding="utf-8") as f:
                f.write(body)
            new_lines.append({
                "id": cid, "index": i, "title": title, "file": "source/" + fn,
                "chars": len(body), "summary": "", "events": [],
                "characters": [], "locations": [], "pov": "", "hook_type": "", "time_note": "",
            })
        with open(os.path.join(out, "chapters.jsonl"), "a", encoding="utf-8") as f:
            for row in new_lines:
                f.write(json.dumps(row, ensure_ascii=False) + "\n")
        book["total_chapters"] = n0 + len(new_lines)
        book["total_chars"] = book.get("total_chars", 0) + sum(len(b) for _, b in chapters)
        book["scope"] = "append"
        book["updated_at"] = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
        json.dump(book, open(os.path.join(out, "book.json"), "w", encoding="utf-8"),
                  ensure_ascii=False, indent=2)
        print("追加 %d 章（原 %d → 现 %d）| 切章方式: %s" % (len(new_lines), n0, book["total_chapters"], how))
        print("下一步: 只对不同步生成 _state/chapters-NN.jsonl，再跑 merge_chapters.py")
        return

    text, enc = read_text(src)
    text = strip_tomato_header(text)
    chapters, how = split_chapters(text, args.pattern, args.chunk,
                                   args.max_chapters, args.drop_head,
                                   args.start_chapter, args.end_chapter,
                                   not args.no_skip_toc)
    if not chapters:
        sys.exit("切章失败：没有得到任何章节")

    os.makedirs(out, exist_ok=True)
    src_dir = os.path.join(out, "source")
    os.makedirs(src_dir, exist_ok=True)
    os.makedirs(os.path.join(out, "_state"), exist_ok=True)

    lines = []
    for i, (title, body) in enumerate(chapters, 1):
        cid = "CH%04d" % i
        fn = "%04d.md" % i
        with open(os.path.join(src_dir, fn), "w", encoding="utf-8") as f:
            f.write(body)
        lines.append({
            "id": cid, "index": i, "title": title, "file": "source/" + fn,
            "chars": len(body), "summary": "", "events": [],
            "characters": [], "locations": [], "pov": "", "hook_type": "", "time_note": "",
        })

    with open(os.path.join(out, "chapters.jsonl"), "w", encoding="utf-8") as f:
        for row in lines:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")

    digest = hashlib.sha256(open(src, "rb").read()).hexdigest()
    now = datetime.datetime.now().strftime("%Y-%m-%dT%H:%M:%S")
    book = {
        "slug": args.slug or os.path.basename(out),
        "title": args.title or os.path.splitext(os.path.basename(src))[0],
        "author": args.author, "genre": args.genre, "platform": args.platform,
        "source_file": os.path.basename(src), "source_sha256": digest, "encoding": enc,
        "split_method": how, "total_chapters": len(lines),
        "total_chars": sum(len(b) for _, b in chapters),
        "mode": "standard", "scope": ("first_%d" % args.max_chapters) if args.max_chapters else "all", "status": "ingested",
        "created_at": now, "updated_at": now,
    }
    with open(os.path.join(out, "book.json"), "w", encoding="utf-8") as f:
        json.dump(book, f, ensure_ascii=False, indent=2)

    print("切章方式: %s | 编码: %s" % (how, enc))
    print("章节: %d | 字数: %d" % (book["total_chapters"], book["total_chars"]))
    print("输出: %s" % out)
    print("下一步: 派通读员批量生成 _state/chapters-NN.jsonl，再跑 merge_chapters.py")


if __name__ == "__main__":
    main()
