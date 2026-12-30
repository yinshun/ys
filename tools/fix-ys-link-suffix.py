# -*- coding: utf-8 -*-
"""fix-ys-link-suffix.py — 補回書內互跳聯結（<聯 i="ys?<冊>p<頁>">）缺的頁尾字母。

由來：陳裕文 2026-12-29 15:59（UID 672）附圖「本庫 找不到頁碼 35p636」——《雜阿含經論會編》
      冊 30 的注裡那些「拙作《原始佛教聖典之集成》（六三六——六六四）」一類的聯結，
      目標寫 `ys?35p636`（只有數字），但本庫每一頁的頁 id 末尾都帶一個字母（實際 `35p636a`）。
      少了字母，閱讀器按整串對頁對不上，點下去跳不過去。作者 2026-12-30 裁「更新 ys、放」。

做法：全檔掃 `<頁 id="<冊>p<頁><字母>">`，建「`<冊>p<頁>` → 唯一字母」對照；
      把 `<聯 i="ys?<冊>p<頁>">`（純數字、無字母者）補成 `i="ys?<冊>p<頁><字母>"`。
      只補「恰有一個字母頁」的目標；多個字母（模糊）或找不到任何字母頁的（該頁沒進庫）
      一律不碰、列出來給人工定夺——不擅自拿相近頁頂替。
      只改屬性值、不動字元數以外的結構 ⇒ 行數不變，`q`／`j`／`<聯>` 數量不受影響。

範圍：本區另有 `taisho?` 錨由 calibrate.ts 產生，一律帶 a/b/c（L129），與本工具無關，不動。

用法： python tools\\fix-ys-link-suffix.py build\\ys-linked.txt --dry     # 只看計畫
       python tools\\fix-ys-link-suffix.py build\\ys-linked.txt           # 寫檔（先備份）
冪等：補過再跑＝命中 0（目標已帶字母、不再符合純數字形），不寫檔。
"""
import argparse
import io
import re
import sys
import time

sys.stdout.reconfigure(encoding='utf-8')

# 聯結目標：冊號 p 頁號，結尾「無字母」（純數字）才需要補
LINK = re.compile(r'i="ys\?(\d+p\d+)"')
# 頁 id：<冊>p<頁><單一字母>
PAGE = re.compile(r'<頁 id="(\d+)p(\d+)([a-z])"')


def build_letter_map(txt):
    """base='<冊>p<頁>' → 該 base 出現過的字母集合（去重）。"""
    m = {}
    for vol, num, letter in PAGE.findall(txt):
        m.setdefault(vol + 'p' + num, set()).add(letter)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('path', nargs='?', default=r'D:\2026\ys\build\ys-linked.txt')
    ap.add_argument('--dry', action='store_true')
    ap.add_argument('--force', action='store_true', help='即使有模糊目標也照改唯一的那批')
    a = ap.parse_args()

    raw = io.open(a.path, encoding='utf-8', newline='').read()
    letters = build_letter_map(raw)

    uniq = sorted(set(LINK.findall(raw)))
    fillable, ambiguous, missing = [], [], []
    for base in uniq:
        got = sorted(letters.get(base, []))
        if len(got) == 1:
            fillable.append((base, got[0]))
        elif len(got) > 1:
            ambiguous.append((base, got))
        else:
            missing.append(base)

    print('檔案：%s' % a.path)
    print('缺尾碼的聯結目標（去重）：%d 個，聯結實例：%d 條'
          % (len(uniq), len(LINK.findall(raw))))
    print('  可補（唯一字母）：%d' % len(fillable))
    print('  模糊（多字母，不改）：%d' % len(ambiguous))
    print('  無任何字母頁（該頁未進庫，不改）：%d' % len(missing))
    for b, ls in ambiguous[:20]:
        print('   AMBIG %s -> %s' % (b, ls))
    for b in missing:
        print('   MISS  %s（補了也找不到，留人工）' % b)

    if not fillable:
        print('=> 沒有可補的目標（可能已做過＝冪等，不寫檔）')
        return 0
    if ambiguous and not a.force:
        print('=> 有 %d 個模糊目標；本次只補唯一的那批需要 --force 才繼續'
              % len(ambiguous))
        print('   （本輪預設：模糊一律不碰）')
        return 2

    # 只改唯一可補者；模糊/缺頁保持原樣
    fixmap = dict(fillable)

    def repl(m):
        base = m.group(1)
        if base in fixmap:
            return 'i="ys?%s%s"' % (base, fixmap[base])
        return m.group(0)

    new = LINK.sub(repl, raw)
    assert new.count('\n') == raw.count('\n'), '行數變了，停止'
    changed = sum(new.count('i="ys?%s%s"' % (b, l)) - raw.count('i="ys?%s%s"' % (b, l))
                  for b, l in fillable)

    if a.dry:
        print('\n[dry] 計畫補 %d 個目標、%d 條聯結；未寫檔' % (len(fillable), changed))
        return 0

    bak = a.path + '.bak-' + time.strftime('%Y%m%d-%H%M') + '-linksuffix'
    io.open(bak, 'w', encoding='utf-8', newline='').write(raw)
    io.open(a.path, 'w', encoding='utf-8', newline='').write(new)
    print('\n寫入 %s\n備份 %s\n補了 %d 個目標、%d 條聯結；行數不變：%d'
          % (a.path, bak, len(fillable), changed, new.count('\n') + 1))
    return 0


if __name__ == '__main__':
    sys.exit(main())
