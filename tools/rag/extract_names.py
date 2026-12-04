# extract_names.py — 用 authority 規範詞典(137k surface) 掃 yinshun 抽 proper name
#   正向最長匹配(trie)。輸出:
#     names-in-ys.tsv    canon \t type \t 总次 \t 出现的surface集 \t 命中单元数
#     names-by-rag.json  {rag: [[surface,canon,type],…]}   （供标注/展开）
#   兩道確定性閘門（2026-12-03，作者點名「可能/本堅」假切割後定案）：
#     ① §0-6 泛義別稱黑名單 authority-ambiguous.tsv：(canon,surf) 命中即丟。
#     ② 2 字 self-canon 閘：canon 恰 2 字、本體形命中(surf==canon)，且該 canon 全庫
#        沒有任何異譯形命中(surf!=canon) → 判普通詞誤切（可能/本堅/戒香/梵行類，
#        實測 9 例全誤、真名全有異譯佐證）整詞丟棄；≥3 字與有佐證者不動。
#        被②丟的 canon 記到 names-weak.txt 留人工複核尾巴。
import json, sys, re, collections
TSV = '/home/yap/rag13j/authority-surface2canon.tsv'
UNITS = '/home/yap/rag13j/ys-u-units.rag.json'   # u 制 units（rag=位置索引）
AMB_FILE = '/home/yap/rag13j/authority-ambiguous.tsv'   # §0-6 泛義別稱黑名單
AMB = set()   # (canonical, generic_surface) → 命中時丟，不計入概念/標注
try:
    for _ln in open(AMB_FILE, encoding='utf8'):
        _p = _ln.rstrip('\n').split('\t')
        if len(_p) >= 2 and _p[0] != 'canonical': AMB.add((_p[0], _p[1]))
except FileNotFoundError:
    pass
BL_FILE = '/home/yap/rag13j/concept-blacklist.txt'   # 規則④：canon 級黑名單（2026-12-04 作者第一批評審裁決）
BL = set()
try:
    for _ln in open(BL_FILE, encoding='utf8'):
        _t = _ln.strip()
        if _t and not _t.startswith('#'): BL.add(_t)
except FileNotFoundError:
    pass
print('canon 黑名單(④)=', len(BL), flush=True)
print('ambiguous 黑名單 edges=', len(AMB), flush=True)
# 建 trie：node = dict char->node, 末节点带 '@'=(canon,type,surface)
root = {}
maxlen = 0
n = 0
for line in open(TSV, encoding='utf8'):
    p = line.rstrip('\n').split('\t')
    if len(p) < 3: continue
    surf, canon, typ = p
    if len(surf) < 2: continue
    node = root
    for ch in surf:
        node = node.setdefault(ch, {})
    node['@'] = (canon, typ, surf)
    maxlen = max(maxlen, len(surf)); n += 1
print('trie surfaces=', n, 'maxlen=', maxlen, flush=True)

units = json.load(open(UNITS, encoding='utf8'))
# ── pass 1：掃描收集（含①黑名單閘）──
scan = []          # (rag, [(surf,canon,typ),…])
skipped = 0
bl_hits = 0
total_hits = 0
for u in units:
    t = u['text']
    L = len(t); i = 0; found = []
    while i < L:
        node = root; last_at = -1; last_surf = None
        k = i
        while k < L and k - i < maxlen:
            node = node.get(t[k])
            if node is None: break
            if '@' in node:
                last_at = k; last_surf = node['@']
            k += 1
        if last_surf:
            canon, typ, surf = last_surf
            if canon in BL:
                bl_hits += 1                      # 規則④：作者裁決剔除的 canon（泛義/斷詞），整條丟
            elif (canon, surf) in AMB:
                skipped += 1
            else:
                found.append((surf, canon, typ)); total_hits += 1
            i = last_at + 1
        else:
            i += 1
    scan.append((u['rag'], found))
# ── pass 2：② 純虛詞字面＝切詞垃圾（零誤殺）：2 字 self-canon 的任何一字落在封閉虛詞集──
#    （的成/正的/有了/存的/宗的/以之…不可能是人名；語料全為跨詞誤切）
#    「可能/歡喜」vs「彌勒/迦葉」這類真假同名詞不可由規則分辨→ 不做自動閘，交人工評審單。
FUNC = set('的了都很而就且被把甚亦或皆每最並寧）、「」／')
weak = set()
for rag, found in scan:
    for s, cn, t_ in found:
        if s == cn and len(cn) == 2 and any(ch in FUNC for ch in cn):
            weak.add(cn)
# ── pass 2b：③ 2字・無別譯佐證・全書零尊稱/言說上下文 ＝ 跨詞誤切 ──
#    （作者 2026-12-04 裁示「B 可刪」：古印度→古印、所以哲學→以哲、主張離蘊我→張離、
#     阿須彌→阿須、根本堅固→本堅 同類；真略稱如 提婆（曰）皆有尊稱上下文而倖免）
self_ct = collections.Counter(); alias_ct = collections.Counter()
for rag, found in scan:
    for s, cn, t_ in found:
        (self_ct if s == cn else alias_ct)[cn] += 1
PRE = re.compile(r'(尊者|法師|居士|菩薩|大王|三藏|沙門|長老|和尚|上人|禪師|國師|大師|法师|国王)$')
POST = re.compile(r'^(曰|言|問|謂|云|師|公|傳|撰|譯|著|造|王|尊|尼|薩|僧|子|卿|佛|菩|耶|窟|院|寺)')
alltext = '\n'.join(u['text'] for u in units)
zero_ctx = 0
for cn, k in self_ct.items():
    if len(cn) != 2 or alias_ct.get(cn, 0) > 0 or cn in weak:
        continue
    ok = False
    e = re.escape(cn)
    for m in re.finditer(e, alltext):
        if PRE.search(alltext[max(0, m.start()-3):m.start()]) or POST.match(alltext[m.end():m.end()+2]):
            ok = True; break
    if not ok:
        weak.add(cn); zero_ctx += 1
print('③ 零上下文刪 canon=', zero_ctx, flush=True)
canon_stat = collections.defaultdict(lambda: {'type': '', 'count': 0, 'surfaces': collections.Counter(), 'docs': set()})
by_rag = {}
weak_hits = 0
for rag, found in scan:
    keep = []
    for s, cn, t_ in found:
        if cn in weak:
            weak_hits += 1
            continue
        keep.append([s, cn, t_])
        cs = canon_stat[cn]
        cs['type'] = t_; cs['count'] += 1; cs['surfaces'][s] += 1; cs['docs'].add(rag)
    if keep: by_rag[str(rag)] = keep
print('总命中=', total_hits, ' 黑名單丟=', skipped+bl_hits, ' 虛詞垃圾丟=', weak_hits,
      ' weak canon=', len(weak), ' 不同正名=', len(canon_stat), ' 标注单元=', len(by_rag), '/', len(units), flush=True)

with open('/home/yap/rag13j/names-in-ys.tsv', 'w', encoding='utf8') as f:
    for canon, cs in sorted(canon_stat.items(), key=lambda x: -x[1]['count']):
        f.write(f"{canon}\t{cs['type']}\t{cs['count']}\t{'|'.join(cs['surfaces'])}\t{len(cs['docs'])}\n")
json.dump(by_rag, open('/home/yap/rag13j/names-by-rag.json', 'w', encoding='utf8'), ensure_ascii=False)
with open('/home/yap/rag13j/names-weak.txt', 'w', encoding='utf8') as f:
    f.write('\n'.join(sorted(weak)) + '\n')

# 展示：在 yinshun 里「一名多形(别名家族真实出现)」的权威条目 = 可直接做关键词展开
multi = [(c, cs) for c, cs in canon_stat.items() if len(cs['surfaces']) >= 2]
multi.sort(key=lambda x: -x[1]['count'])
print('\n=== yinshun 中「一名多形」的权威专名(可做展开) top ===')
for c, cs in multi[:15]:
    print(f"  {c}({cs['type']}) 出现形式: {dict(cs['surfaces'])}")
