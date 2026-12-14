# -*- coding: utf-8 -*-
"""inject-images.py — 把 Y-images 裡沒被 CBETA <graphic> 引用的圖版補進正文

CBETA 的 TEI 只標了 75 個 `<graphic>`，但 `D:\\2026\\xml-p5\\Y-images\\svg\\YNN\\`
有 377 個 `YNNpPPPP_SS.svg`（圖版、表格 facs）。這支依檔名的頁碼
（Y38p0111_01.svg → 頁 id `38p0111a`）把還沒出現過的圖插在該頁標記之後：

    <頁 id="38p0111a"/><圖 n="svg/Y38/Y38p0111_01.svg" t="圖版"/>

只插在既有的 `<頁 id="…"/>` 後面，不新增/刪除換行（行號不變）；檔名已在正文裡
（例如 y2adb 已放的表格圖）就跳過。
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

IMG_DIR = r'D:\2026\xml-p5\Y-images\svg'
TEXT = r'D:\2026\ys\build\ys-linked.txt'


def main(path=TEXT):
    text = open(path, encoding='utf-8').read()
    files = sorted(glob.glob(os.path.join(IMG_DIR, 'Y*', '*.svg')))
    # 頁碼 → 第一個頁標記（用 (vol, page) 當 key，頁 id 例：38p0111a）
    # `pa` 是序目（目錄）：圖檔名給的是**正文**頁碼，而序目排在全書最前面，
    # 同一個號碼會先命中序目 —— 2026-11-14 陳裕文回報「圖檔亂放」，
    # 《妙雲集》序目 1pa18a 冒出正文第 18 頁的五菩提科判圖（Y01p0018_01.svg）。
    # 所以序目一律不承接圖版；`pb`（附錄）自分頁，頁碼屬於哪一套要對原書，暫不動。
    page_re = re.compile(r'<頁 id="(\d+)p([a-z]?)(\d{1,4})[a-z]"/>')
    marks = list(page_re.finditer(text))
    first_at = {}
    for idx, m in enumerate(marks):
        if m.group(2) == 'a':
            continue
        key = (str(int(m.group(1))), str(int(m.group(3))))
        first_at.setdefault(key, (m.end(), idx))
    # 這一頁有沒有文字表：有的話就不用再插同一頁的表格 facs（會與文字表重複）。
    # 2026-11-14（陳裕文回報「圖檔位置」）：ys 的科判表在 CBETA 文字裡多半不是
    # `<表>`，而是用 ┌ ├ └ ─ 這些框線字元排出來的（例：p18 的五菩提表
    # `<段/>┌─發心菩提＼…`）。只看 `<表>` 會把同一張表的圖版再插一次——
    # 那一頁於是「頁碼後面一張圖 + 下面一段文字表」兩份，而且圖是插在頁碼
    # 後面（常常落在句子中間，把一句話切成兩半）。框線字元也算「這一頁已經
    # 有表」，共 173 頁 175 張，略過不插。
    # `｜`（全角垂直線）也是文字表的欄位分隔：Y36p0051「試列表對照於下」那張表
    # 在 CBETA 裡是 `<段/>Mahāvedalla｜１｜２｜…` 這樣排的，不是 `<表>` 也不用
    # 框線字元；2026-11-15 清圖時就發現同一張表被插了兩份圖（陳裕文回報
    # 「有些本已不用的圖檔，為什麼還出現」）。
    BOX_CHARS = set('┌├└│┬┴┼╭╮╰╯＼／─｜')

    def page_has_table(idx: int) -> bool:
        start = marks[idx].end()
        end = marks[idx + 1].start() if idx + 1 < len(marks) else len(text)
        seg = text[start:end]
        return '<表>' in seg or any(c in BOX_CHARS for c in seg)

    # <表> 區塊裡不要插圖：頁碼列必須是單獨一行（一列一行）
    table_ranges = [(m.start(), m.end()) for m in re.finditer(r'<表>.*?</表>', text, re.S)]

    def in_table(pos: int) -> bool:
        return any(a <= pos < b for a, b in table_ranges)

    inserts = {}
    skipped_dup = skipped_nopage = skipped_table = 0
    for f in files:
        base = os.path.basename(f)
        m = re.match(r'Y(\d+)p(\d{1,4})_\d+\.svg$', base)
        if not m:
            skipped_nopage += 1
            continue
        if base in text:
            skipped_dup += 1
            continue
        key = (str(int(m.group(1))), str(int(m.group(2))))
        hit = first_at.get(key)
        if hit is None:
            skipped_nopage += 1
            continue
        at, idx = hit
        if in_table(at) or page_has_table(idx):
            skipped_nopage += 1
            continue
        # 裕文 2026-12-14（573）「請將之前 SVG 檔的位置放正確」：舊做法把 <圖> 緊接在
        # <頁 id> 之後，頁碼常落在句子中間 → 圖把一句話切成兩半。改成插到**該頁內容
        # 末尾**（下一個 <頁 id> 標記之前）、**自成一行**，絕不切句。stamp-u 在本步之後
        # 按當前文字重新蓋 u= 錨點，加換行不會打壞行號依賴（ys.lbs.tsv 下游無人讀）。
        ins = marks[idx + 1].start() if idx + 1 < len(marks) else len(text)
        inserts.setdefault(ins, []).append(base)

    out = []
    last = 0
    added = 0
    for at in sorted(inserts):
        out.append(text[last:at])
        for base in inserts[at]:
            vol = re.match(r'Y(\d+)p', base).group(1)
            out.append('\n<圖 n="svg/Y%s/%s" t="圖版"/>' % (vol, base))
            added += 1
        last = at
    out.append(text[last:])
    new = ''.join(out)
    open(path, 'w', encoding='utf-8', newline='\n').write(new)
    print('補圖 %d 張（頁尾 own-line；已存在 %d、無對應頁／在表格內 %d）' % (added, skipped_dup, skipped_nopage))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else TEXT))
