import json, io, sys, time, collections, os
# build_review.py — GB10 zz-full.jsonl -> 主張評審清單，按 妙雲集/華雨集/專書/其他 分檔。
# usage: python build_review.py <jsonl> <out_dir>
src = sys.argv[1] if len(sys.argv) > 1 else r'D:\2026\ys\tools\claims\zz-full.jsonl'
outdir = sys.argv[2] if len(sys.argv) > 2 else r'D:\2026\ys'

# —— 妙雲集：依印順《妙雲集》序目，上編→中編→下編 ——
MIAOYUN = [
    # 上編（經論解說 7）
    '般若經講記', '寶積經講記', '勝鬘經講記', '藥師經講記',
    '中觀論頌講記', '攝大乘論講記', '大乘起信論講記',
    # 中編（專著 6）
    '佛法概論', '中觀今論', '唯識學探源', '性空學探源', '成佛之道', '太虛大師年譜',
    # 下編（短篇 11）
    '佛在人間', '學佛三要', '以佛法研究佛法', '淨土與禪', '青年的佛教', '我之宗教觀',
    '無諍之辯', '教制教典與教學', '佛教史地考論', '華雨香雲', '佛法是救世之光',
]
# 成佛之道（增注本）歸妙雲集中編
MIAOYUN_EXTRA = {'成佛之道（增注本）'}
# 華雨集：書名以 華雨集 起頭者（一~五冊）
# 專書：每部各一檔（妙雲/華雨/雜阿含之外的大部頭專書）
ZHUANSHU = [
    '初期大乘佛教之起源與開展', '說一切有部為主的論書與論師之研究', '原始佛教聖典之集成',
    '中國禪宗史', '印度之佛教', '印度佛教思想史', '空之探究', '如來藏之研究',
]
# 其他（邊界書：自傳/永光集/附錄/後記 + 未映射者）
OTHERS = {'平凡的一生（重訂本）', '永光集', '附錄（舊版卷首資料）', '2026年AI版後記'}

def is_miaoyun(b):
    return b in MIAOYUN or b in MIAOYUN_EXTRA

def category(b):
    if b.startswith('雜阿含'):
        return None            # 剔除
    if is_miaoyun(b):
        return '妙雲集'
    if b.startswith('華雨集'):
        return '華雨集'
    if b in ZHUANSHU:
        return b
    return '其他'

recs = []
for ln in open(src, encoding='utf8'):
    ln = ln.strip()
    if ln:
        try: recs.append(json.loads(ln))
        except Exception: pass
recs = [r for r in recs if category(r.get('book', '')) is not None]
recs.sort(key=lambda r: r.get('rag', 0))

def nclaims(r):
    return r.get('output', '').count('【主張】')

groups = collections.defaultdict(list)   # category -> recs
unmapped = set()
for r in recs:
    c = category(r.get('book', ''))
    groups[c].append(r)
    if c == '其他' and r.get('book') not in OTHERS:
        unmapped.add(r.get('book'))

TOTAL_ACTION = 5481 - 1599  # 雜阿含(上810/中488/下301)剔除

def write_file(cat, recs_g, path, order_books=None):
    by_book = collections.defaultdict(list)
    for r in recs_g:
        by_book[r.get('book', '?')].append(r)
    if order_books:
        book_order = [b for b in order_books if b in by_book]
        book_order += [b for b in by_book if b not in book_order]
    else:
        book_order = sorted(by_book, key=lambda x: -sum(nclaims(y) for y in by_book[x]))
    tot = sum(nclaims(r) for r in recs_g)
    none = sum(1 for r in recs_g if r.get('output', '').strip() == '無')
    err = sum(1 for r in recs_g if r.get('error'))
    with io.open(path, 'w', encoding='utf8') as f:
        f.write('# 印順「主張」抽取 — 評審清單 · %s\n\n' % cat)
        f.write('- 方法：GB10 `hy-mt2`(Q8_0) few-shot、temperature=0、thinking off；逐 unit 抽「印順本人明確提出的主張/立場論斷」。\n')
        f.write('- 分組：**%s**（妙雲集 membership 依《妙雲集》序目；華雨集＝華雨集（一~五）；專書各自獨立檔；雜阿含經論會編已剔除）。\n' % cat)
        f.write('- 本檔 unit：**%d**；主張候選 **%d** 條；判「無」%d；錯誤 %d。（全 corpus 已處理非雜阿含 unit：見主檔案）\n'
                % (len(recs_g), tot, none, err))
        f.write('- 收集時間：%s\n' % time.strftime('%Y-%m-%d %H:%M'))
        f.write('- 評審動作：逐條 **保留 / 刪除 / 改寫**；重點查 ①主張↔原文 是否直接對應 ②是否混入他人見解/敘述 ③過度抽取。\n')
        f.write('- ⚠ 模型初抽結果，非定案；需人工裁決後才談入庫。背景抽取未完成時數字會持续增大。\n\n')
        f.write('---\n\n## 各書概況\n\n| 書 | unit | 主張候選 | 判無 |\n|---|--:|--:|--:|\n')
        for b in book_order:
            rs = by_book[b]
            f.write('| %s | %d | %d | %d |\n' % (b, len(rs), sum(nclaims(y) for y in rs),
                    sum(1 for y in rs if y.get('output', '').strip() == '無')))
        f.write('\n---\n\n')
        for b in book_order:
            f.write('# %s\n\n' % b)
            for r in by_book[b]:
                out = r.get('output', ('[ERR] ' + r.get('error', '')) if r.get('error') else '')
                f.write('### [ ] rag=%d · line=%d · %d 字\n' % (r.get('rag', 0), r.get('line', 0), r.get('chars', 0)))
                for ol in out.splitlines():
                    f.write('- %s\n' % ol.strip())
                f.write('\n')
    return path

def safe(name):
    return name.replace('/', '_').replace('\\', '_')

os.makedirs(outdir, exist_ok=True)
written = []
if '妙雲集' in groups:
    written.append(write_file('妙雲集', groups['妙雲集'], os.path.join(outdir, 'claims-妙雲集.md'), MIAOYUN + sorted(MIAOYUN_EXTRA)))
if '華雨集' in groups:
    written.append(write_file('華雨集', groups['華雨集'], os.path.join(outdir, 'claims-華雨集.md')))
if '其他' in groups:
    written.append(write_file('其他', groups['其他'], os.path.join(outdir, 'claims-其他.md')))
for b in ZHUANSHU:
    if b in groups:
        written.append(write_file(b, groups[b], os.path.join(outdir, ('claims-%s.md' % safe(b)))))

# 主索引 claims.md：全域進度 + 各分檔連結
tot_all = len(recs)
with io.open(os.path.join(outdir, 'claims.md'), 'w', encoding='utf8') as f:
    f.write('# 印順「主張」抽取 — 評審清單（索引）\n\n')
    f.write('- 全 corpus 已處理（不含雜阿含經論會編）：**%d / %d** unit；主張候選 **%d** 條。\n'
            % (tot_all, TOTAL_ACTION, sum(nclaims(r) for r in recs)))
    f.write('- 收集時間：%s；來源 GB10 `/home/yap/rag13j/zz-full.jsonl`（每 30 分鐘刷新）。\n' % time.strftime('%Y-%m-%d %H:%M'))
    f.write('- 分類：妙雲集（24 部）／華雨集（一~五）／各部專書獨立檔／其他／（雜阿含已剔除）。\n\n')
    f.write('| 分組 | unit | 主張 | 檔 |\n|---|--:|--:|---|\n')
    for cat in ['妙雲集', '華雨集'] + ZHUANSHU + ['其他']:
        if cat in groups:
            fn = 'claims-%s.md' % (safe(cat))
            f.write('| %s | %d | %d | %s |\n' % (cat, len(groups[cat]), sum(nclaims(r) for r in groups[cat]), fn))
    f.write('\n> 注：若出現未預期書名落到「其他」，代表映射需補：')
    f.write('（無）' if not unmapped else ('、'.join(sorted(unmapped))))
    f.write('\n')
print('index claims.md units=%d/%d claims=%d' % (tot_all, TOTAL_ACTION, sum(nclaims(r) for r in recs)))
print('unmapped->其他:', sorted(unmapped) if unmapped else 'none')
for w in written:
    print('file:', w)
