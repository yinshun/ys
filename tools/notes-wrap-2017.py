# -*- coding: utf-8 -*-
"""notes-wrap-2017.py — 只把「區末注塊」照 2017 原書分行，不搬位置。

背景：2026-12-19 的 `tools/notes-to-page.py` 一次做了兩件事——搬頁尾＋照原書分行。
要回到 2017 的**區末**落點（prompt-356／310／387 標準）時，y2adb 原生輸出就是區末，
但分行會跟著一起不見。這一支補上分行，讓「區末版」與現行「頁尾版」只差一個位置變因。

用法：python tools/notes-wrap-2017.py build/ys-linked.txt
      （就地覆寫；只動形如 `<段/><釋 n="…">…</釋>` 的單行注塊，已分行的跳過）
"""
import importlib.util
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
LINE_SRC = os.path.join(HERE, '..', 'build', 'note-lines-2017.json')

# 重用 notes-to-page.py 的 wrap_like（同一套切行規則，兩版才可比）
spec = importlib.util.spec_from_file_location('ntp', os.path.join(HERE, 'notes-to-page.py'))
ntp = importlib.util.module_from_spec(spec)
spec.loader.exec_module(ntp)
wrap_like = ntp.wrap_like

ONE = re.compile(r'^<段/><釋 n="([^"]+)">(.*)</釋>$')


def main(path):
    lines = open(path, encoding='utf-8').read().split('\n')
    line2017 = json.load(open(LINE_SRC, encoding='utf-8'))
    out, wrapped, kept, missing = [], 0, 0, 0
    for ln in lines:
        m = ONE.match(ln)
        if not m:
            out.append(ln)
            continue
        num, inner = m.group(1), m.group(2)
        book = num.split('@')[-1]
        key = num.split('@')[0]
        src = (line2017.get(book) or {}).get(key)
        parts = wrap_like(src, inner) if (src and len(src) > 1) else None
        if not parts:
            out.append(ln)
            kept += 1
            if not src:
                missing += 1
            continue
        wrapped += 1
        out.append('<段/><釋 n="%s">%s' % (num, parts[0]))
        out.extend(parts[1:])
        out.append('</釋>')
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    print('分行 %d 條、維持單行 %d 條（其中 2017 查無原行 %d 條）' % (wrapped, kept, missing))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, '..', 'build', 'ys-linked.txt')))
