# -*- coding: utf-8 -*-
"""pin-as-chapter.py — 《中觀論頌講記》（冊 5）廿七品的品名升為標題。

由來：陳裕文 2026-12-27 12:53（UID 656）附紙本掃描，圈出「觀因緣品第一」在紙本是
      **標題**（加框、獨立一行），但我們資料庫裡這 27 條被包在 `<引>` 裡＝楷體引文，
      所以畫面看不出是標題。原話「加標題樣示」「族繁不及備載，也有 27 品吧」。
      作者 2026-12-27 裁「可以啟動 ys 鏈修正」。

做法：`<引>` ＋ 下一行 `<段/>觀○○品第N</引>` 這一形，改成同冊懸論章題用的
      `<章 u="文">觀○○品第N</章>`（`<書 l="目次" t="部,章,節,…">` 認 章，
      `<樹 s="*u=文">` 也認 `u="文"` ⇒ 會進目錄樹）。
      原本那行單獨的 `<引>` 留成空行——**不刪行**，行號不動，
      `i`／`q`／`j` 那幾萬條大正對照連結的位移不受影響。

範圍鎖死（實測依據，見 fuyan/build/_pinscope.txt）：
      全檔「`<引>` ＋ `<段/>短標</引>`」共 218 條，其中只有 27 條的標題含「品第」，
      其餘 191 條是經文短句（如「無眼耳鼻舌身意…」）**必須保持引文**，一律不碰。

用法： python tools\\pin-as-chapter.py build\\ys-linked.txt --dry    # 只看計畫
       python tools\\pin-as-chapter.py build\\ys-linked.txt          # 寫檔（先備份）
冪等：改過再跑＝命中 0 條、不寫檔（除非 --force）。
"""
import argparse
import io
import re
import sys
import time
import unicodedata

sys.stdout.reconfigure(encoding='utf-8')

TITLE = re.compile(r'^觀[^<>]{1,12}品第[一二三四五六七八九十百廿卅]+$')
LINE = re.compile(r'^<段/>([^<>]+)</引>$')
EXPECT = 27


def view(s):
    """1:1 NFKC 視圖（源檔有 CJK 相容碼位，正規化後長度不變才能直接比）。"""
    return ''.join(unicodedata.normalize('NFKC', c)[0] for c in s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path', nargs='?', default=r'D:\2026\ys\build\ys-linked.txt')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--force', action='store_true', help='命中數不符也照改（預設拒絕）')
    ap.add_argument('--expect', type=int, default=EXPECT)
    a = ap.parse_args()

    raw = io.open(a.path, encoding='utf-8').read()
    arr = raw.split('\n')
    plan = []
    for i in range(1, len(arr)):
        if view(arr[i - 1]) != '<引>':
            continue
        m = LINE.match(view(arr[i]))
        if m and TITLE.match(m.group(1)):
            plan.append((i, m.group(1)))

    print('檔案：%s（%d 行）' % (a.path, len(arr)))
    print('命中「<引> + <段/>觀○○品第N</引>」：%d 條' % len(plan))

    if not plan:
        # 已經改過？查一下現存標題數
        done = sum(1 for x in arr if view(x).startswith('<章 u="文">觀') and view(x).endswith('品第') or
                   (view(x).startswith('<章 u="文">觀') and '品第' in view(x) and view(x).endswith('</章>')))
        print('已是標題形的品名：%d 條 ⇒ %s' % (done, '本步驟已做過（冪等，不寫檔）' if done else '找不到目標，請先核對源檔'))
        return 0

    titles = [t for _, t in plan]
    if len(set(titles)) != len(titles):
        print('⚠ 標題有重複，先人工核對再改')
        return 2
    if len(plan) != a.expect and not a.force:
        print('⚠ 命中 %d 條 ≠ 預期 %d 條 ⇒ 不寫檔（要硬改加 --force）' % (len(plan), a.expect))
        return 2

    for i, t in plan:
        print('  L%-7d %s' % (i + 1, t))

    if a.dry:
        print('\n[dry] 未寫檔')
        return 0

    bak = a.path + '.bak-' + time.strftime('%Y%m%d-%H%M') + '-pin'
    io.open(bak, 'w', encoding='utf-8', newline='').write(raw)
    for i, t in plan:
        arr[i - 1] = ''                              # 原本單獨一行的 <引> ⇒ 空行（不刪行）
        arr[i] = '<章 u="文">%s</章>' % t
    new = '\n'.join(arr)
    assert new.count('\n') == raw.count('\n'), '行數變了，停止'
    io.open(a.path, 'w', encoding='utf-8', newline='').write(new)
    print('\n寫入 %s\n備份 %s\n行數不變：%d' % (a.path, bak, new.count('\n') + 1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
