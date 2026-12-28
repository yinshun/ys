"""建置後的鏈結健檢：確認 <术> 的插入沒有動到 <聯 i="taisho?…"> 的數量與 j 覆蓋。

用法：python tools/check-links.py
離開碼 1 表示數字與基準不符（可能座標被改動）。
"""

import re
import sys

SRC = r'D:\2026\ys\build\ys-linked.txt'
# 2026-12-26 裕文 638（小騰）：參閱拙作的頁碼 ref（XML type="yinshun"）誤聯大正——
# y2adb 改 type-aware（yinshun→ys?），418 條注內連結由 taisho? 移到 ys?（聯總數不變）。
# 基準 23682→23264（taisho?），另加 ys?=418 關卡；q／j 不受影響（都在 calibrate 聯上）。
BASE = {'links': 23264, 'with_q': 9766, 'with_j': 9217, 'ys': 418}  # 2026-12-19 裕文 608 縮排案：y2adb mulu level 多位數解析修正（10/11/12 層不再塌成 <部>）後，3 條原被頂層誤判擋掉的引文對照恢復配對（taisho?12p220b、30p31b、32p576b，全在正文、緊跟 Ｃ/Ｄ/Ｋ 層標題），聯 23679→23682、q 9763→9766、j 9214→9217，無減損。  # 2026-11-21 裕文 356：注文位置照 Accelon2017 重建。區 0（43 條 place 行內括注）改回內文 → <註>/<釋> 各 −43、<釋 n="0."> 歸零；行內括注裡的少數 taisho <聯> 由 <釋> 移到正文、calibrate 依新行版重配，taisho 鏈 23683→23679、q 9764→9763、j 9215→9214（非腳註丟失：釋僅少 43＝那 43 條括注，全部錨點注仍配到 2017 紙本區.註，見 out/_356*）。  # 2026-11-17 裕文 298：甲案 flush 細到分區末，注文搬家後 calibrate 新配到 6 條 taisho 鏈（+6、q+3、j+2）  # 2026-11-06：表格改 <表> 文字表，cell 內的 <聯> 回來了  # 2026-11-02：表格改放 <圖>（內容不再以文字重複）  # 2026-11-02：place="inline" 的 <note> 改回行內 <聯>（不再算腳註），<聯> +2,922  # j 依 taisho.adb 而變（作者 2026-11-01 重建 taisho 後 9167→9149）  # <聯> 全部 20,754，其中 20,752 條是 taisho 鏈結；j 基準 2026-10-31 19:xx（補回 CB 缺字後多 3 條鏈結，見 docs §6.1）

txt = open(SRC, encoding='utf-8').read()
links = re.findall(r'<聯 i="taisho\?[^"]+"[^>]*>', txt)
ys_links = re.findall(r'<聯 i="ys\?[^"]+"[^>]*>', txt)
with_q = [x for x in links if ' q="' in x]
with_j = [x for x in links if ' j="' in x]
print(f'<聯 taisho> {len(links)}（基準 {BASE["links"]}）')
print(f'<聯 ys> {len(ys_links)}（基準 {BASE["ys"]}）')
print(f'有 q {len(with_q)}（基準 {BASE["with_q"]}）')
print(f'有 j {len(with_j)}（基準 {BASE["with_j"]}）')

ok = True
for name, got, base in (('links', len(links), BASE['links']),
                        ('ys', len(ys_links), BASE['ys']),
                        ('with_q', len(with_q), BASE['with_q']),
                        ('with_j', len(with_j), BASE['with_j'])):
    if got != base:
        print(f'  差異：{name} {base} → {got}')
        ok = False
if not ok:
    print('FAIL：鏈結數與基準不同，請檢查 <术> 插入或 calibrate/addj 是否改了座標。')
    sys.exit(1)
print('OK：鏈結數與基準一致。')
