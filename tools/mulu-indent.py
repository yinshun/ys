# -*- coding: utf-8 -*-
"""mulu-indent.py — 《妙雲集》序目「全書的目次」照紙本縮排。

由來：陳裕文 2026-12-27 07:15（UID 647）「《妙雲集》序目中的全書的目次請縮排」＋紙本截圖
      （位置 `ys 1pa8a L135-146`、`ys 1pa25a L356-364`）。紙本是三層：
      **編（上 編／中 編／下 編）頂格；部（一 般若經講記…）縮一格；篇（01 金剛般若…）縮兩格。**
      作者 2026-12-27 夜裁「可以做 647，做完就發版」。

做法：走**後置管線**（同 pin-as-chapter／restore-caesura），只換行首標記、不刪行，
      所以行號不動、`<聯>`／`q`／`j` 的大正對照不受影響。
      縮排用閱讀器既有的 `<縮 n="N"/>`（render_accelon3.ts：行首 sawText=false 不會多插換行，
      且 paint.ts／mark-dom.ts 跳過這個 span ⇒ 塗紅與複製的字序不受影響）。
      本庫已有 455 條 `<縮 n="4"/>`（12-27 裕文 649／652 案）＝標籤可用且已在用。

範圍鎖死（實測依據 fuyan/build/_u647.txt、_cls647.txt）：
      「全書的目次如下」全庫只出現一次（L136），該段到下一個 `<卷 ` 之前（L366）為止。
      段內 L137-L365 分類結果必須是 編 3／部 24／篇 184／其他 0，不符就整批不寫。

用法： python tools/mulu-indent.py build/ys-linked.txt --dry    # 只看報告
       python tools/mulu-indent.py build/ys-linked.txt          # 寫檔（先備份）
冪等：改過再跑＝目標行都已有 `<縮` ⇒ 命中 0、不寫檔。
"""
import argparse
import io
import re
import sys
import time
import unicodedata

sys.stdout.reconfigure(encoding='utf-8')

MARK = '全書的目次如下'
BIAN = re.compile(r'^[上中下] 編$')
BU = re.compile(r'^[一二三四五六七八九十]{1,3} \S')
PIAN = re.compile(r'^[0-9０-９]{1,3} \S')
EXPECT = {'編': 3, '部': 24, '篇': 184, '其他': 0}
IND = {'部': '<縮 n="1"/>', '篇': '<縮 n="2"/>'}


def view(s):
    """1:1 NFKC 視圖（源檔有 CJK 相容碼位，正規化後長度不變才能直接比）。"""
    return ''.join(unicodedata.normalize('NFKC', c)[0] for c in s)


def strip_tags(s):
    return re.sub(r'<[^>]*>', '', s).strip()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path', nargs='?', default=r'D:\2026\ys\build\ys-linked.txt')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--force', action='store_true')
    a = ap.parse_args()

    raw = io.open(a.path, encoding='utf-8').read()
    arr = raw.split('\n')

    starts = [i for i, x in enumerate(arr) if MARK in view(x)]
    if len(starts) != 1:
        print('⚠ 「%s」出現 %d 次（要恰好 1 次）⇒ 不寫檔' % (MARK, len(starts)))
        return 2
    s0 = starts[0]
    ends = [i for i in range(s0 + 1, len(arr)) if view(arr[i]).startswith('<卷 ')]
    if not ends:
        print('⚠ 找不到段落終點（下一個 <卷 ）⇒ 不寫檔')
        return 2
    e0 = ends[0]
    print('目次段：L%d（%s）～ L%d（下一個 <卷 在 L%d）' % (s0 + 1, MARK, e0, e0 + 1))

    cnt = {'編': 0, '部': 0, '篇': 0, '其他': 0}
    todo, done = [], []
    for i in range(s0 + 1, e0):
        v = view(arr[i])
        had = v.startswith('<縮')
        t = strip_tags(v)
        if not t:
            continue
        kind = None
        if BIAN.match(t):
            kind = '編'
        elif BU.match(t):
            kind = '部'
        elif PIAN.match(t):
            kind = '篇'
        else:
            kind = '其他'
            print('  ⚠ 不認識的行 L%d：%r' % (i + 1, t[:40]))
        cnt[kind] += 1                      # 已縮排的行也要計數，重跑才不會被誤判成「不符」
        if had:
            done.append(i + 1)
            continue
        if kind in ('部', '篇'):
            todo.append((i, kind, t[:20]))

    print('分類：%r（預期 %r）' % (cnt, EXPECT))
    print('已縮排（跳過）：%d 行' % len(done))
    if cnt != EXPECT and not a.force:
        print('⇒ 與預期不符，不寫檔（要硬改加 --force）')
        return 2
    if not todo:
        print('⇒ 208 行都已有縮排標記（本步驟已做過，冪等，不寫檔）')
        return 0

    for i, kind, t in todo[:3]:
        print('  例 L%-5d %s → %s%s' % (i + 1, kind, IND[kind], t))
    print('  …共 %d 行要加縮排（部 %d／篇 %d）' % (
        len(todo), sum(1 for _, k, _ in todo if k == '部'), sum(1 for _, k, _ in todo if k == '篇')))

    if a.dry:
        print('\n[dry] 未寫檔')
        return 0

    bak = a.path + '.bak-' + time.strftime('%Y%m%d-%H%M') + '-mulu'
    io.open(bak, 'w', encoding='utf-8', newline='').write(raw)
    for i, kind, _ in todo:
        arr[i] = IND[kind] + arr[i]
    new = '\n'.join(arr)
    assert new.count('\n') == raw.count('\n'), '行數變了，停止'
    io.open(a.path, 'w', encoding='utf-8', newline='').write(new)
    print('\n寫入 %s\n備份 %s\n行數不變：%d' % (a.path, bak, new.count('\n') + 1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
