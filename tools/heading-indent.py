# -*- coding: utf-8 -*-
"""heading-indent.py — 依目次鏈位給天干科判標題加 `ind="N"` 縮排（2026-12-19 裕文 608）

法師原書（勝鬘經講記 p84 掃描）：戊二頂格、己一退一格、庚一再退一格——
**階梯從鏈位 6（`<一>`）起算**：鏈 `部,章,節,項,干,一,數,Ａ…` 的前五層
（部／章／節／項／干）是書的骨架、頂格；從 `<一>`（戊）起是科判階梯，
每深一鏈位退一格。

`ind` 是閱讀器既有的逐列縮排開關（12p87 慣例）：**只動 padding-left、
不動字級與顏色**——色彩維持 2026-12-19 exe 版（c80b6966a621）的天干分色，
不受影響。每格 0.9em，最多 12 格（與閱讀器上限一致）。

用法：python tools/heading-indent.py build/ys-linked.txt
"""
import re
import sys

sys.stdout.reconfigure(encoding='utf-8')

CHAIN = ['部', '章', '節', '項', '干', '一', '數',
         'Ａ', 'Ｂ', 'Ｃ', 'Ｄ', 'Ｅ', 'Ｆ', 'Ｇ', 'Ｈ', 'Ｉ', 'Ｊ', 'Ｋ']
IDX = {t: i + 1 for i, t in enumerate(CHAIN)}
STAIR_BASE = 6                     # 鏈位 6（<一>）＝階梯第一層、頂格
MAX_STEP = 12                      # 閱讀器 ind 上限
HEAD_RE = re.compile(r'<(' + '|'.join(CHAIN) + r')((?:\s[^<>]*)?)>')


def main(path):
    lines = open(path, encoding='utf-8').read().split('\n')
    changed = 0
    for i, ln in enumerate(lines):
        m = HEAD_RE.search(ln)
        if not m:
            continue
        tag, attrs = m.group(1), m.group(2) or ''
        idx = IDX[tag]
        step = idx - STAIR_BASE
        if step <= 0:
            continue
        if 'ind="' in attrs:
            continue                      # 已有逐列覆寫的不動
        if step > MAX_STEP:
            step = MAX_STEP
        new_tag = '<%s ind="%d"%s>' % (tag, step, attrs)
        lines[i] = ln[:m.start()] + new_tag + ln[m.end():]
        changed += 1
    open(path, 'w', encoding='utf-8', newline='\n').write('\n'.join(lines))
    print('縮排標題 %d 條（ind=1..%d）' % (changed, MAX_STEP))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1] if len(sys.argv) > 1 else r'D:\2026\ys\build\ys-linked.txt'))
