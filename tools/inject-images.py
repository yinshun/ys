# -*- coding: utf-8 -*-
"""inject-images.py — 把 Y-images 裡沒被正文引用的圖版補進正文

2026-12-14 大改（裕文 573「請將之前 SVG 檔的位置放正確、圖的文字請依講義的作法處理」
＋ 574 四張截圖逐點指認）：

  1. **框線圖配對**：頁內有用 ┌├└│┬┴┼ 等框線字元排出的圖（科判、表解），而且
     Y-images 有該頁的 SVG 時——<圖> 插在框線圖**正上方**（福嚴講義作法），
     框線圖原文**整行**包進 <隱>…</隱> 藏進圖後（<術>/<聯> 等行內標籤一起進隱，
     與福嚴講義同款；<頁 id> 留在隱外）：畫面顯示 SVG、文字不顯示，搜尋命中
     會畫在圖上（閱讀器 paint.ts 既有功能）。
     舊做法按檔名頁碼插在頁首／頁尾，會跟框線圖兩份並列、或插進序目
     （2026-11-14、2026-12-14 裕文兩度回報）；改以「框線圖的位置」為準。
  2. **圖文字黏行**：<圖 …/> 同一行「之後」黏著的轉寫文字（CBETA <graphic> 的
     圖文字）也整段包 <隱> 藏進圖後；圖**之前**的文字（引導句）保留顯示。
  3. **頁尾兜底**：頁內沒有框線圖可配對的 SVG（照片、地圖、掃描頁）維持
     12-14 的做法——插在該頁內容末尾（下一個 <頁> 標記之前）、自成一行，不切句。
  4. **防重複**：正文已有 <圖> 引用的頁（y2adb 依 CBETA <graphic> 直接給 svg 路徑，
     或附錄自帶）整頁不再注入；配對也排除已被引用的 SVG 檔——同一張圖只出現一次。
  5. 序目（pa）頁一律不承接圖版；<表> 文字表格頁、全角「｜」欄位分隔頁不插。
  6. 圖塊行內含節點標籤（書/部/章/節/項…）的不配對（藏掉會丟目錄節點），原文保留。

用法：python tools/inject-images.py [path] [--dry-run] [--report build/inject-report.txt]
"""
import glob
import os
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

IMG_DIR = r'D:\2026\xml-p5\Y-images\svg'
TEXT = r'D:\2026\ys\build\ys-linked.txt'

FIG_TAG_RE = re.compile(r'(<圖\s[^>]*?/>)')           # 有捕獲組：split 時標籤保留
FIG_PATH_RE = re.compile(r'<圖\s[^>]*\bn\s*=\s*"([^"]+)"')
HEADING_TAG_RE = re.compile(r'<(書|部|章|節|項|干|Ａ)[\s>]')
KEEP_OUT_RE = re.compile(r'<頁 id="[^"]+"/>|<段/>')
PAGE_MARK_RE = re.compile(r'<頁 id="(\d+)p([a-z]?)(\d{1,4})[a-z]"/>')
TAG_SPLIT_RE = re.compile(r'(<[^<>]+>)')
# 開塊字元：框線的結構字元，散文不會出現
STRUCT_CHARS = set('┌├└┬┴┼╭╮╰╯┤')
# 延續字元：框線圖裡的斜線／直線（只延行，不開新塊；全角｜是文字表欄位分隔，不算）
CONT_CHARS = set('＼／│')
# 圖式行（2026-12-19 裕文 610：勝鬘經講記 3p14a「菩薩乘（因）──大乘／佛乘（果）──一乘」
# 這種以 ── 連接的兩行式圖，原被當一般文字、SVG 走頁尾兜底，圖與文字版並列出現）。
# ── 在正文也會出現（776 行），不能整字元開塊；用「（因）／（果）／（中）＋──」收窄，
# 全庫只命中 3p14a 這一組。
DASH_FIG_RE = re.compile(r'（因）──|（果）──|（中）──')
# 黏行例外：這一行的「圖文字」其實是標籤清單＋正文混排（Y11p0131「理事二諦」圖），
# 整行保持顯示，不藏（藏了會把「古代的二諦論，都」這句正文一起丟掉）。
GLUE_NEVER = {'Y11p0131_01.svg'}
# 黏行門檻：SVG 內文字與被藏文字的漢字覆蓋率（2026-12-19 裕文 609/611：
# 「如『山』圖，我們指右邊的二線…」「。荷澤宗的宗密…」這些是作者正文，
# SVG 本身沒有文字層（山圖、圓相、照片匾額），不能因為接在 <圖> 後面就整段藏掉；
# 只有 SVG 真的畫著這些標籤（覆蓋率 ≥0.5）時才依講義作法藏進圖後。）
GLUE_COVER = 0.5


def non_tag_text(s):
    return ''.join(p for p in TAG_SPLIT_RE.split(s) if p and not p.startswith('<'))


def line_kind(line):
    """'struct' 開塊／'cont' 延續／None 一般行——只看非標籤文字。"""
    txt = non_tag_text(line)
    if any(c in STRUCT_CHARS for c in txt):
        return 'struct'
    if DASH_FIG_RE.search(txt):
        return 'struct'
    if any(c in CONT_CHARS for c in txt):
        return 'cont'
    return None


def svg_han_set(path):
    """抽 SVG 裡 <text>/<desc> 的漢字集合（不含 <title> 的「工作表」雜訊）。"""
    try:
        t = open(path, encoding='utf-8', errors='ignore').read()
    except OSError:
        return set()
    seg = ' '.join(re.findall(r'<(?:text|desc)[^>]*>(.*?)</(?:text|desc)>', t, re.S))
    seg = re.sub(r'<[^>]+>', '', seg)
    return set(re.findall(r'[\u4e00-\u9fff]', seg))


def hide_whole_line(line):
    """福嚴講義作法：整行包進一個 <隱>…</隱>。

    行首連續標籤（<段/> 等）與行尾的 <頁 id> 留在隱外；
    行內其他標籤（<術>/<聯>…）隨文字一起進隱。內容全空就原樣返回。
    """
    m = re.match(r'((?:<[^<>]+>)*)(.*)$', line)
    lead, body = m.group(1), m.group(2)
    keeps = []
    tm = re.search(r'(?:<頁 id="[^"]+"/>)+\s*$', body)
    if tm:
        keeps = re.findall(r'<頁 id="[^"]+"/>', tm.group(0))
        body = body[:tm.start()]
    if not body.strip():
        return line, False
    return lead + '<隱>' + body + '</隱>' + ''.join(keeps), True


def glue_should_hide(svg_ref, seg_text):
    """黏行該不該藏：SVG 有文字層、且被藏文字被 SVG 涵蓋 ≥GLUE_COVER 才藏。

    svg_ref 是 <圖 n="svg/YNN/….svg"> 的 n 值；seg_text 是圖後那段文字。
    SVG 沒有 <text>/<desc>（山圖、圓相、照片）→ 一律不藏（那是正文）。
    """
    m = re.match(r'svg/(Y\d+)/([^/"]+)$', svg_ref or '')
    if not m:
        return False
    if m.group(2) in GLUE_NEVER:
        return False
    sh = svg_han_set(os.path.join(IMG_DIR, m.group(1), m.group(2)))
    if not sh:
        return False
    th = set(re.findall(r'[\u4e00-\u9fff]', non_tag_text(seg_text)))
    if not th:
        return False
    return len(sh & th) / len(sh) >= GLUE_COVER


def main(path=TEXT, dry=False, report_path=None):
    text = open(path, encoding='utf-8').read()
    lines = text.split('\n')

    files = sorted(glob.glob(os.path.join(IMG_DIR, 'Y*', '*.svg')))
    by_page = {}
    for f in files:
        m = re.match(r'Y(\d+)p(\d{1,4})_\d+\.svg$', os.path.basename(f))
        if not m:
            continue
        by_page.setdefault((str(int(m.group(1))), str(int(m.group(2)))), []).append(os.path.basename(f))

    # 正文已引用的 svg 檔名（y2adb 直接給 svg 路徑；防配對/注入重複）
    referenced = set()
    for m in FIG_PATH_RE.finditer(text):
        mm = re.match(r'svg/Y\d+/(.+)$', m.group(1))
        if mm:
            referenced.add(mm.group(1))

    # 逐行歸頁：一行屬於「行首當下」的頁
    line_page = []
    cur = None
    for ln in lines:
        line_page.append(cur)
        for m in PAGE_MARK_RE.finditer(ln):
            cur = (str(int(m.group(1))), str(int(m.group(3))), m.group(2))

    page_lines = {}
    for i, pg in enumerate(line_page):
        if pg is not None:
            page_lines.setdefault(pg, []).append(i)

    def page_has_fig(pg):
        return any(FIG_TAG_RE.search(lines[i]) for i in page_lines.get(pg, []))

    def page_has_table(pg):
        seg = '\n'.join(lines[i] for i in page_lines.get(pg, []))
        return '<表>' in seg or '｜' in seg

    rep = {'paired': [], 'glue': [], 'fallback': [], 'unpaired_art': [],
           'skip_fig_page': [], 'skip_table_page': [], 'multi_left': [],
           'heading_block': []}

    # ---- 第一階段（逐行改寫）：圖文字黏行 + 框線圖配對 ----
    replace = {}    # line_idx -> [新行…]（None = 已併進前一支）
    consumed = set()

    # 黏行：圖 tag「之後」的整段包隱（<頁 id>/<段/> 拆出）；圖之前的引導句保留。
    # 2026-12-19 收緊：只有 SVG 內真有這些字（覆蓋率 ≥0.5）才藏——
    # 否則像「如『山』圖，我們指右邊的二線…」這種正文會被整段藏掉（裕文 609/611）。
    for i, ln in enumerate(lines):
        pg = line_page[i]
        if pg is None or pg[2] == 'a':
            continue
        if HEADING_TAG_RE.search(ln):
            continue
        parts = FIG_TAG_RE.split(ln)
        if len(parts) < 2:
            continue
        out = [parts[0]]
        changed = False
        last_svg = None
        for seg in parts[1:]:
            if seg.startswith('<圖'):
                out.append(seg)
                fm = FIG_PATH_RE.search(seg)
                last_svg = fm.group(1) if fm else None
                continue
            keeps = re.findall(r'<頁 id="[^"]+"/>|<段/>', seg)
            inner = KEEP_OUT_RE.sub('', seg)
            if inner.strip() and glue_should_hide(last_svg, seg):
                out.append('\n<隱>%s</隱>' % inner.strip())
                changed = True
            out.extend(keeps)
        if changed:
            replace[i] = [''.join(out)]
            rep['glue'].append((pg, ln[:100]))

    # 框線圖配對：只處理「該頁有未被引用的 SVG、頁內無任何 <圖> 引用、非表格頁、非序目」
    for pg, idxs in sorted(page_lines.items()):
        vol, page, seq = pg
        if seq == 'a':
            continue
        avail = [s for s in by_page.get((vol, page), []) if s not in referenced]
        if not avail:
            continue
        if page_has_fig(pg):
            rep['skip_fig_page'].append((pg, avail))
            continue
        if page_has_table(pg):
            rep['skip_table_page'].append((pg, avail))
            continue
        blocks = []
        i = 0
        while i < len(idxs):
            kind = line_kind(lines[idxs[i]])
            if kind == 'struct':
                j = i + 1
                while j < len(idxs) and line_kind(lines[idxs[j]]) is not None:
                    j += 1
                blocks.append((i, j))
                i = j
            else:
                i += 1
        # 含節點標籤的圖塊整塊不動（藏掉會丟目錄節點）
        safe_blocks = []
        for bi, bj in blocks:
            if any(HEADING_TAG_RE.search(lines[idxs[x]]) for x in range(bi, bj)):
                rep['heading_block'].append((pg, lines[idxs[bi]][:40]))
            else:
                safe_blocks.append((bi, bj))
        if not safe_blocks:
            continue
        # 配對：單塊單圖直接配；多塊或多圖用「SVG 內文字 vs 圖塊文字」覆蓋率
        # （SVG 漢字被圖塊涵蓋的比例，門檻 0.3）貪婪 1:1 配對——避免張冠李戴。
        if len(safe_blocks) == 1 and len(avail) == 1:
            pairs = [(0, 0, 1.0)]
        else:
            svg_dir = os.path.join(IMG_DIR, 'Y%s' % vol.zfill(2))
            svg_sets = {k: svg_han_set(os.path.join(svg_dir, avail[k])) for k in range(len(avail))}
            block_sets = []
            for bi, bj in safe_blocks:
                txt = ''.join(non_tag_text(lines[idxs[x]]) for x in range(bi, bj))
                block_sets.append(set(re.findall(r'[\u4e00-\u9fff]', txt)))
            pairs = []
            used_b = set()
            for k in range(len(avail)):
                best, bs = None, 0.0
                for bi_idx, bset in enumerate(block_sets):
                    if bi_idx in used_b or not svg_sets[k]:
                        continue
                    cov = len(svg_sets[k] & bset) / len(svg_sets[k])
                    if cov > bs:
                        best, bs = bi_idx, cov
                if best is not None and bs >= 0.3:
                    pairs.append((k, best, bs))
                    used_b.add(best)
            for k in range(len(avail)):
                if k not in {pk for pk, _, _ in pairs}:
                    rep['multi_left'].append((pg, [avail[k]]))
            for bi_idx, (bi, bj) in enumerate(safe_blocks):
                if bi_idx not in {pb for _, pb, _ in pairs}:
                    rep['unpaired_art'].append((pg, [lines[idxs[x]][:40] for x in range(bi, min(bi + 2, bj))]))
            if not pairs:
                continue
        for k, bi_idx, score in pairs:
            bi, bj = safe_blocks[bi_idx]
            svg = avail[k]
            line_range = idxs[bi:bj]
            m2 = re.match(r'((?:<[^<>]+>)*)(.*)$', lines[line_range[0]])
            lead, art0 = m2.group(1), m2.group(2)
            new_lines = []
            if lead:
                new_lines.append(lead)
            new_lines.append('<圖 n="svg/Y%s/%s" t="圖版"/>' % (vol.zfill(2), svg))
            arts = [art0] + [lines[x] for x in line_range[1:]]
            for ln in arts:
                w, ch = hide_whole_line(ln)
                new_lines.append(w if ch else ln)
            for li in line_range:
                replace[li] = None
            replace[line_range[0]] = new_lines
            consumed.add((vol, page, svg))
            rep['paired'].append((pg, svg, len(line_range), '%.2f %s' % (score, lines[line_range[0]][:36])))

    out_lines = []
    for i, ln in enumerate(lines):
        if i in replace:
            nl = replace[i]
            if nl:
                out_lines.extend(nl)
        else:
            out_lines.append(ln)
    text2 = '\n'.join(out_lines)

    # ---- 第二階段（字元定位）：沒配對到的 SVG 插頁尾 ----
    marks = list(PAGE_MARK_RE.finditer(text2))
    first_at = {}
    for idx, m in enumerate(marks):
        if m.group(2) == 'a':
            continue
        key = (str(int(m.group(1))), str(int(m.group(3))))
        first_at.setdefault(key, (m.end(), idx))
    table_ranges = [(m.start(), m.end()) for m in re.finditer(r'<表>.*?</表>', text2, re.S)]

    def in_table(pos):
        return any(a <= pos < b for a, b in table_ranges)

    def page_has_table2(idx):
        start = marks[idx].end()
        end = marks[idx + 1].start() if idx + 1 < len(marks) else len(text2)
        seg = text2[start:end]
        return '<表>' in seg or '｜' in seg

    inserts = {}
    for f in files:
        base = os.path.basename(f)
        m = re.match(r'Y(\d+)p(\d{1,4})_\d+\.svg$', base)
        if not m:
            continue
        vol, page = str(int(m.group(1))), str(int(m.group(2)))
        if (vol, page, base) in consumed:
            continue
        if base in text2 or base in referenced:
            continue
        hit = first_at.get((vol, page))
        if hit is None:
            continue
        at, idx = hit
        if in_table(at) or page_has_table2(idx):
            continue
        ins = marks[idx + 1].start() if idx + 1 < len(marks) else len(text2)
        inserts.setdefault(ins, []).append(base)

    out = []
    last = 0
    for at in sorted(inserts):
        out.append(text2[last:at])
        for base in inserts[at]:
            vol = re.match(r'Y(\d+)p', base).group(1)
            out.append('\n<圖 n="svg/Y%s/%s" t="圖版"/>' % (vol.zfill(2), base))
            rep['fallback'].append((base,))
        last = at
    out.append(text2[last:])
    new = ''.join(out)

    # ---- 報告 ----
    summary = ('配對框線圖 %d 張（SVG 置圖上、原文整行 <隱> 藏圖後）；圖文字黏行 %d 行；'
               '頁尾兜底 %d 張；已有圖引用頁跳過 %d、表格頁跳過 %d、多餘 SVG 走頁尾 %d 頁、'
               '有圖無 SVG 配對 %d 處、含節點標籤圖塊 %d 處'
               % (len(rep['paired']), len(rep['glue']), len(rep['fallback']),
                  len(rep['skip_fig_page']), len(rep['skip_table_page']),
                  len(rep['multi_left']), len(rep['unpaired_art']), len(rep['heading_block'])))
    print(summary)
    if report_path:
        with open(report_path, 'w', encoding='utf-8') as rh:
            rh.write(summary + '\n\n== 配對明細（頁 id / SVG / 圖塊行數 / 首行）==\n')
            for pg, svg, n, prev in rep['paired']:
                rh.write('  %s/%s  %s  (%d 行)  %s\n' % (pg[0], pg[1], svg, n, prev))
            rh.write('\n== 圖文字黏行 ==\n')
            for pg, prev in rep['glue']:
                rh.write('  %s/%s  %s\n' % (pg[0], pg[1], prev))
            rh.write('\n== 頁尾兜底 ==\n')
            for (base,) in rep['fallback']:
                rh.write('  %s\n' % base)
            rh.write('\n== 已有圖引用頁（整頁不注入）==\n')
            for pg, svgs in rep['skip_fig_page']:
                rh.write('  %s/%s  %s\n' % (pg[0], pg[1], ','.join(svgs)))
            rh.write('\n== 表格頁（不注入）==\n')
            for pg, svgs in rep['skip_table_page']:
                rh.write('  %s/%s  %s\n' % (pg[0], pg[1], ','.join(svgs)))
            rh.write('\n== 同頁 SVG 多於圖塊（多餘的走頁尾）==\n')
            for pg, rest in rep['multi_left']:
                rh.write('  %s/%s  %s\n' % (pg[0], pg[1], ','.join(rest)))
            rh.write('\n== 含節點標籤圖塊（不動）==\n')
            for pg, prev in rep['heading_block']:
                rh.write('  %s/%s  %s\n' % (pg[0], pg[1], prev))
            rh.write('\n== 有框線圖但無 SVG 配對（原文保留顯示）==\n')
            for pg, prev in rep['unpaired_art']:
                rh.write('  %s/%s  %s\n' % (pg[0], pg[1], ' ⏎ '.join(prev)))
    if not dry:
        open(path, 'w', encoding='utf-8', newline='\n').write(new)
        print('已寫回 %s' % path)
    else:
        print('（dry-run，未寫入）')
    return 0


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    dry = '--dry-run' in sys.argv
    rp = None
    if '--report' in sys.argv:
        rp = sys.argv[sys.argv.index('--report') + 1]
    sys.exit(main(args[0] if args else TEXT, dry, rp))
