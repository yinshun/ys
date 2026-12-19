# -*- coding: utf-8 -*-
"""notes-to-page.py — 注文搬到錨點頁尾＋依 2017 原書分行（2026-12-19 裕文 608 交辦）

法師裁定（yinshun.org.tw 版式）：**注文跟注號走、放在對應頁的正文後面**；
並「注文的長度，依原本的長度斷行」。

做法：
  1. 掃 `<註 n="區.註@冊"/>` 錨點，記每個注號第一次出現的**頁**（頁標記行尾制）。
  2. 掃 `<釋 n="…">…</釋>` 區末注塊，整塊搬到錨點頁的最後一行之後（頁界行尾）。
     沒有錨點的注塊原位保留（書末兜底）。
  3. 斷行：2017 yinshun.adb 的同一條注文保留原書分行
     （build/note-lines-2017.json，tools/extract-note-lines-2017.ts 抽取）。
     照它的累積字數把我們的注文切成同樣的行；文字出入太大的（順延注）
     保持單行不硬切。

用法：python tools/notes-to-page.py build/ys-linked.txt
"""
import json
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

LINE_SRC = r'D:\2026\ys\build\note-lines-2017.json'
MARK_RE = re.compile(r'<頁 id="([0-9]+p[0-9]+[ab])"/>')
ZHU_RE = re.compile(r'<註 n="([^"]+)"/>')
SHI_RE = re.compile(r'(?:<段/>)?(<釋 n="([^"]+)">)(.*?)(</釋>)', re.S)
TAG_RE = re.compile(r'<[^<>]+>')
# 記帳用的可見字：漢字＋拉丁＋數字＋標點（標籤不計）
VIS_RE = re.compile(r'[\u4e00-\u9fff\u3400-\u4dbf\u3040-\u30ff\uac00-\ud7af'
                    r'A-Za-z0-9āīūṛṭḍṅṇṃśṣṭḥĀĪŪṚṬḌṄṆṂŚṢṬḤ'
                    r'，。、；：？！「」『』（）《》〈〉〔〕・‧\u00b7'
                    r'\u2018\u2019\u201c\u201d—–\-\u2026\u3007'
                    r'…‥．丶　＄％＋×÷＝］］］]')


def visible_len(s):
    return len(VIS_RE.findall(TAG_RE.sub('', s)))


def wrap_like(src_lines, inner):
    """照 2017 行的累積字數把 inner 切行；標籤不計字、不切開。"""
    cuts = []
    acc = 0
    for ln in src_lines[:-1]:
        acc += visible_len(ln)
        cuts.append(acc)
    total = acc + visible_len(src_lines[-1])
    if total <= 0:
        return None
    ours = visible_len(TAG_RE.sub('', inner))
    if abs(ours - total) > max(4, total * 0.12):
        return None                        # 文字出入太大，不硬切
    parts, buf, v, ci = [], [], 0, 0
    pos = 0
    n = len(inner)
    while pos < n:
        if inner[pos] == '<':
            e = inner.find('>', pos)
            if e < 0:
                buf.append(inner[pos:])
                break
            buf.append(inner[pos:e + 1])
            pos = e + 1
            continue
        buf.append(inner[pos])
        if VIS_RE.match(inner[pos]):
            v += 1
            while ci < len(cuts) and v >= cuts[ci]:
                parts.append(''.join(buf))
                buf = []
                ci += 1
        pos += 1
    tail = ''.join(buf)
    if tail:
        parts.append(tail)
    return parts if len(parts) > 1 else None


def main(path):
    lines = open(path, encoding='utf-8').read().split('\n')

    # ---- 逐行記頁（行屬於「行首當下」的頁；行尾頁標記把當前頁收尾） ----
    line_page = []
    cur = None
    for ln in lines:
        line_page.append(cur)
        ms = MARK_RE.findall(ln)
        if ms:
            cur = ms[-1]

    # ---- 錨點 → 頁（第一次出現為準） ----
    zhu_page = {}
    for i, ln in enumerate(lines):
        pg = line_page[i]
        for m in ZHU_RE.finditer(ln):
            zhu_page.setdefault(m.group(1), pg)

    # ---- 收注塊（一行可能多塊；跨行的整併處理） ----
    items = {}      # n -> 內文
    order = []      # 錨點出現順序的注號
    drop = set()    # 待刪行號
    patch = {}      # 行號 -> 新行（抽掉注塊後的殘餘）
    i = 0
    nlines = len(lines)
    while i < nlines:
        ln = lines[i]
        if '<釋' not in ln:
            i += 1
            continue
        seg = ln
        start_line = i
        while '<釋' in seg and '</釋>' not in seg:
            i += 1
            if i >= nlines:
                break
            seg += '\n' + lines[i]
        if '</釋>' not in seg:
            i += 1
            continue
        blocks = [(m.group(2), m.group(3)) for m in SHI_RE.finditer(seg)]
        movable = [(n_, inner) for n_, inner in blocks if zhu_page.get(n_) is not None]
        keep = [(n_, inner) for n_, inner in blocks if zhu_page.get(n_) is None]
        for n_, inner in movable:
            if n_ not in items:
                items[n_] = inner
                order.append(n_)
        if keep:
            # 有無錨點的塊混在同行：保留原樣，不動這些行
            i += 1
            continue
        residue = SHI_RE.sub('', seg)
        residue_lines = residue.split('\n')
        if any(x.strip() for x in residue_lines):
            patch[start_line] = '\n'.join(residue_lines).strip('\n')
            for k in range(start_line + 1, i + 1):
                drop.add(k)
        else:
            for k in range(start_line, i + 1):
                drop.add(k)
        i += 1

    # ---- 每頁的注塊（依錨點順序） ----
    by_page = {}
    for n_ in order:
        pg = zhu_page.get(n_)
        if pg is not None:
            by_page.setdefault(pg, []).append(n_)

    # ---- 每頁的插點：該頁**最後一個存活行**之後（書末頁沒有下一個頁標記也能落） ----
    last_line = {}
    for i, pg in enumerate(line_page):
        if pg is not None and i not in drop:
            last_line[pg] = i            # 由前往後掃，留下最後一個非刪除行
    attach = {}
    for pg, ns in by_page.items():
        i = last_line.get(pg)
        while i is not None and (i in drop):
            i -= 1                        # 極端：頁尾正是被刪的注塊行，往回找存活行
        if i is not None:
            attach[i] = attach.get(i, []) + ns

    # ---- 產生新行陣列 ----
    out = []
    stats_moved = stats_wrapped = stats_plain = 0
    emitted = set()
    for i, ln in enumerate(lines):
        if i in drop:
            continue
        out.append(patch[i] if i in patch else ln)
        for n_ in attach.get(i, []):
            if n_ in emitted:
                continue
            emitted.add(n_)
            inner = items[n_]
            book = n_.split('@')[-1]
            key = n_.split('@')[0]
            src = (LINE2017.get(book) or {}).get(key)
            parts = None
            if src and len(src) > 1:
                parts = wrap_like(src, inner)
            if parts:
                stats_wrapped += 1
            else:
                parts = [inner]
                stats_plain += 1
            out.append('<段/><釋 n="%s">%s' % (n_, parts[0]))
            for p in parts[1:]:
                out.append(p)
            out.append('</釋>')
            stats_moved += 1

    lost = [n_ for n_ in items if n_ not in emitted]
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    print('注塊搬到頁尾 %d 條（照 2017 原書分行 %d、單行保留 %d、無錨點留原位 %d）'
          % (stats_moved, stats_wrapped, stats_plain, len(lost)))
    return 0 if not lost else 3


LINE2017 = {}


def _load():
    global LINE2017
    try:
        LINE2017 = json.load(open(LINE_SRC, encoding='utf-8'))
    except OSError:
        sys.stderr.write('找不到 %s，注文不斷行\n' % LINE_SRC)


if __name__ == '__main__':
    _load()
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else r'D:\2026\ys\build\ys-linked.txt'))
