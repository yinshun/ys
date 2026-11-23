# -*- coding: utf-8 -*-
"""to-svg.py — 把正文 <圖 n="png|gif/..."> 換成對應向量 SVG（只做「唯一對應」的安全換）。
  規則：png|gif/YNN/yNN-XXX.ext  →  svg/YNN/YNNpXXXX_NN.svg
   · 該頁只有 1 個 SVG 候選 → 換（unambiguous）
   · 多個 _NN 候選 → 不換（需人工認圖，列入 ambiguous）
   · 找不到 SVG → 不換（列入 missing）
  用法：python tools/to-svg.py            # dry-run，只報統計
        python tools/to-svg.py --write    # 就地改 build/ys-linked.txt
"""
import io, re, os, sys, collections
sys.stdout.reconfigure(encoding='utf-8')
IMG = r'D:\2026\xml-p5\Y-images'
TEXT = r'D:\2026\ys\build\ys-linked.txt'
write = '--write' in sys.argv

t = io.open(TEXT, encoding='utf-8').read()
ref_re = re.compile(r'(<圖[^>]*?\bn\s*=\s*")((?:png|gif)/Y(\d+)/y\d+-(\d+)\.(?:png|gif))(")')

stats = collections.Counter()
ambiguous, missing = [], []

def repl(m):
    pre, rel, vol, num, post = m.group(1), m.group(2), m.group(3), m.group(4), m.group(5)
    vol2 = vol.zfill(2)
    d = os.path.join(IMG, 'svg', 'Y' + vol2)
    cands = []
    if os.path.isdir(d):
        cands = sorted(f for f in os.listdir(d) if f.startswith('Y%sp%s_' % (vol2, num.zfill(4))))
    if len(cands) == 1:
        stats['switched'] += 1
        return pre + 'svg/Y%s/%s' % (vol2, cands[0]) + post
    if len(cands) == 0:
        stats['missing'] += 1; missing.append(rel)
    else:
        stats['ambiguous'] += 1; ambiguous.append((rel, cands))
    return m.group(0)  # 不換

new = ref_re.sub(repl, t)

# svg/*.gif → svg/*.svg（同目錄同名有向量檔就換；沒有列入 missing）
gif_re = re.compile(r'(<圖[^>]*?\bn\s*=\s*")(svg/Y\d+/[^"]+?)\.gif(")')
def repl_gif(m):
    pre, base, post = m.group(1), m.group(2), m.group(3)
    if os.path.exists(os.path.join(IMG, (base + '.svg').replace('/', os.sep))):
        stats['gif_switched'] += 1
        return pre + base + '.svg' + post
    stats['gif_missing'] += 1; missing.append(base + '.gif')
    return m.group(0)
new = gif_re.sub(repl_gif, new)

print('switched=%d  gif_switched=%d  ambiguous(多圖頁,未換)=%d  missing(無SVG,未換)=%d  gif_missing=%d' % (
    stats['switched'], stats['gif_switched'], stats['ambiguous'], stats['missing'], stats['gif_missing']))
if ambiguous:
    print('--- ambiguous 例（前 15）---')
    for rel, c in ambiguous[:15]:
        print('  ', rel, '→', c)
if missing:
    print('--- missing 數=%d（見 build/缺SVG清單.txt）---' % len(missing))
if write and new != t:
    io.open(TEXT, 'w', encoding='utf-8', newline='\n').write(new)
    print('已寫回 build/ys-linked.txt（switched %d 張改指 SVG）' % stats['switched'])
elif not write:
    print('（dry-run，未寫入）')
