# -*- coding: utf-8 -*-
"""restore-caesura.py — 還原 CBETA 偈頌的句停空格（裕文 649／652，2026-12-27）

CBETA 在每一句偈頌中間標 `<caesura/>`（Y 部 44 冊實測：**1,322 個，全在
`Y05n0005.xml`＝《中觀論頌講記》**）。y2adb 沒有 `case "caesura"`，所以這些停頓
在轉檔時整批失落 → 畫面上偈頌變成一長串、句與句之間不空（裕文：「偈頌中的空格…刪光光」）。

本腳本把每個 `<caesura/>` 還原成**四個全形空格**（裕文指定「請加 4 個全型空格的距離」），
做法是「依 CBETA 的 `<l>` 行內容，在 `ys-linked.txt` 找到同一行，按內容字元位移插入」。

**為什麼是後置步驟、而不是改 y2adb 輸出**：`<聯>`／`q`／`j` 的大正對照是
`calibrate.ts`＋`addj.ts` 在 y2adb **之後**拿純文字去配的；太早插空格會弄壞配對。
本步驟放在 `build.ps1` 最後（`pack.ts` 之前），對齊全部算完才動版面字元。

性質：冪等（已有全形空格的行跳過）、只動「整行內容與 CBETA 某一 `<l>` 完全相同」的行、
行內標籤（`<引>`／`<联>`／`<术>`／`<頁/>`）一律保留在原位。

用法：
    python tools/restore-caesura.py [ys-linked.txt] [--dry] [--n N]
"""
import io
import os
import re
import sys
import glob
import json

Y_DIR = os.environ.get("YS_XML", r"D:\2026\xml-p5\Y")
DEFAULT_TXT = r"D:\2026\ys\build\ys-linked.txt"
SP = "　"  # 一個全形空格
TAG_RE = re.compile(r"<[^>]+>")
L_RE = re.compile(r"<l\b[^>]*>(.*?)</l>", re.S)
CAES_RE = re.compile(r"<caesura\s*/>")
# 這些元素在我們的輸出裡不帶內容字（<聯>的「大正」是晶片文字，比對時要整段拿掉）
LINK_RE = re.compile(r"<聯\b[^>]*>.*?</聯>", re.S)


def load_keys():
    """回傳 {純內容字串: [句停在內容字元的位移, ...]}。"""
    keys = {}
    for xf in sorted(glob.glob(os.path.join(Y_DIR, "Y*", "*.xml"))):
        s = io.open(xf, "r", encoding="utf-8", errors="replace").read()
        if "<caesura" not in s:
            continue
        for m in L_RE.finditer(s):
            body = m.group(1)
            if not CAES_RE.search(body):
                continue
            # 先照 <caesura/> 切段，再逐段去掉標籤（<lb>／<note> 等），只留內容字元
            parts = [re.sub(r"<[^>]+>", "", p) for p in CAES_RE.split(body)]
            plain = "".join(parts)
            if not plain.strip():
                continue
            offs, n = [], 0
            for p in parts[:-1]:
                n += len(p)
                offs.append(n)
            keys.setdefault(plain, offs)
    return keys


def plain_of(line):
    """ys-linked.txt 一行 → 可比對的內容字串（拿掉標籤與 <聯> 晶片文字）。"""
    return TAG_RE.sub("", LINK_RE.sub("", line))


def insert_at(line, offs, n):
    """在「內容字元」位移 offs 處各插入 n 個全形空格；標籤原封不動。"""
    out = []
    seen = 0
    i = 0
    k = 0
    offs = set(offs)
    L = len(line)
    while i < L:
        c = line[i]
        if c == "<":                      # 標籤整段原樣帶過
            j = line.find(">", i)
            if j < 0:
                out.append(line[i:])
                break
            out.append(line[i:j + 1])
            i = j + 1
            continue
        if seen in offs and not out[-1].endswith(SP):
            out.append(SP * n)
            offs.discard(seen)
            k += 1
        out.append(c)
        seen += 1
        i += 1
    return "".join(out), k


def main():
    args = [a for a in sys.argv[1:]]
    dry = "--dry" in args
    n = 4
    if "--n" in args:
        n = int(args[args.index("--n") + 1])
    indent = 4
    if "--indent" in args:
        indent = int(args[args.index("--indent") + 1])
    path = next((a for a in args if not a.startswith("--") and a != str(n) and a != str(indent)), DEFAULT_TXT)

    keys = load_keys()
    lines = io.open(path, "r", encoding="utf-8").read().split("\n")
    changed = 0
    ins = 0
    indented = 0
    for i, ln in enumerate(lines):
        # 比對前先當「我們還沒動過」：上一輪插進去的全形空格不參與比對
        p = plain_of(ln).replace(SP, "")
        offs = keys.get(p)
        if offs is None:
            continue
        # 先退回「沒有我們加的東西」的狀態再重排 ⇒ 冪等（重跑不會越加越多）
        base = ln.replace(SP * n, SP).replace(SP, "")
        new, k = insert_at(base, offs, n)
        if indent > 0:
            # 整段往內縮：用閱讀器現成的 `<縮 n="4"/>`（標籤不進全文索引，
            # 也不會像字面空格那樣把「不生亦不滅不常亦不斷」這種整句搜尋切斷）。
            # 放在行首第一個標籤（例 `<引>`）之後；行首 sawText=false，不會多插一個換行。
            if "<縮" not in new:
                m = re.match(r"\s*(<[^>]+>)", new)
                at = m.end() if m else 0
                new = new[:at] + ('<縮 n="%d"/>' % indent) + new[at:]
                indented += 1
        if new != ln:
            lines[i] = new
            changed += 1
            ins += k
    report = {"源鍵數": len(keys), "改動行數": changed, "句停插入處數": ins,
              "縮排插入數": indented, "句停每行": n, "縮排": indent, "dry": dry}
    if not dry:
        io.open(path, "w", encoding="utf-8", newline="\n").write("\n".join(lines))
    print(json.dumps(report, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
