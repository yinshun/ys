# build_aux.py — 产出要塞进 ys.adb 的全部 aux 载荷（紧凑）+ 体积报告
# 目錄 /home/yap/rag13j/aux/：vecs.bin vecs.meta.json expand.json concept.json names.bin names.idx.json
import json, os, gzip, collections
import numpy as np

D = '/home/yap/rag13j'; A = D + '/aux'; os.makedirs(A, exist_ok=True)
z = np.load(D + '/ys-vecs-u.npz', allow_pickle=True)          # u 制重嵌產物
units = json.load(open(D + '/ys-u-units.rag.json', encoding='utf8'))
q, off, scale = z['q'].astype(np.int8), z['offsets'], z['scale'].astype(np.float32)
nunit = len(units); nblock = q.shape[0]; dim = int(q.shape[1])

# ── 1. vecs ──
vecsb = q.reshape(-1).tobytes(order='C')           # nblock*dim int8
meta = {"v": 1, "dtype": "int8", "dim": dim, "model": "bge-m3", "distance": "cosine",
        "quant": "absmax/127", "units": nunit, "blocks": nblock,
        "rag": units and [u['rag'] for u in units] or [],
        "offsets": off.tolist(), "scale": scale.tolist()}
json.dump(meta, open(A + '/vecs.meta.json', 'w'), ensure_ascii=False)
open(A + '/vecs.bin', 'wb').write(vecsb)

# ── 专名 by-rag（压缩）→ id 表 ──
byr = json.load(open(D + '/names-by-rag.json', encoding='utf8'))
nameinfo = {}                                        # (canon,type) -> id
surf_stat = collections.defaultdict(collections.Counter)   # (canon,type) -> surface 計數（點選檢索要帶別稱族）
rag_names = {}
for rag, fs in byr.items():
    ids = set()
    for s, c, t in fs:
        key = (c, t)
        surf_stat[key][s] += 1
        if key not in nameinfo: nameinfo[key] = len(nameinfo)
        ids.add(nameinfo[key])
    if ids: rag_names[rag] = sorted(ids)
names_idx = [{"canon": c, "type": t} for (c, t), _ in sorted(nameinfo.items(), key=lambda kv: kv[1])]
# names.rag.json: {rag:[nameId,..]}；names.idx.json: [{canon,type},..]
json.dump(rag_names, open(A + '/names.rag.json', 'w'), ensure_ascii=False)
json.dump(names_idx, open(A + '/names.idx.json', 'w'), ensure_ascii=False)

# 每个专名的出现频次/单元
canon_rags = collections.defaultdict(set)
for rag, ids in rag_names.items():
    for i in ids: canon_rags[i].add(int(rag))

# ── 2. expand：authority 边 ∩ ys 出现的名 ──
present = set(names_idx[i]['canon'] for i in canon_rags)
al = collections.defaultdict(set)
exp_rows = []
for line in open(D + '/authority-expand.tsv', encoding='utf8'):
    p = line.rstrip('\n').split('\t')
    if len(p) < 2 or p[0] == 'canonical': continue
    c, alias = p[0], p[1]
    if c in present or alias in present:
        exp_rows.append((c, alias))
# 建 surface→[{to,tier}]（tier0=别称）。双向登记，方便输入任一变体都得到族
expand = collections.defaultdict(list)
fam = collections.defaultdict(set)
for c, a in exp_rows: fam[c].add(a); fam[c].add(c)
for c, a in exp_rows: fam[a].add(c); fam[a].add(a)   # 反向登記修復：原寫 for a,c 係位置重复，別名從未能當鍵（羅雲→羅睺羅 實測缺失）
# 佛光大辭典「又作/音譯」異譯族（2026-12-03，作者指定：比丘→苾芻）——fgdict*.adb 全文嚴格錨挖掘（dictexp v4），
# dict-expand.json: {頭詞(語料最高頻成員): [其餘成員]}；族內至少兩詞在 ys 語料出現。
dexp = json.load(open(D + '/dict-expand.json', encoding='utf8'))
for head, others in dexp.items():
    mem = set(others) | {head}
    fam[head] |= mem
    for o in others: fam[o] |= mem
print('dict-expand 合併族=', len(dexp), flush=True)
for surf, members in fam.items():
    if surf not in present and not any(surf in (m,) for m in present): pass
    others = [m for m in members if m != surf]
    if others: expand[surf] = sorted(set(others))[:12]
json.dump({"v": 1, "map": expand}, open(A + '/expand.json', 'w'), ensure_ascii=False)

# ── 3. concept 云：以专名为概念（count>=6）；相关＝同一 unit **共现 PPMI** top-K。
#    （2026-12-03）質心餘弦實測在同域佛典上辨別力不足（去書均值＋泛義黑名單後 related 仍是噪音：
#    hub 概念質心≈全局平均、全庫互似）→ 改共現 PPMI（rag-plan §5-3 修法②）。
import math
rag2idx = {u['rag']: i for i, u in enumerate(units)}
concepts = [(i, len(rgs)) for i, rgs in canon_rags.items() if len(rgs) >= 6]
concepts.sort(key=lambda x: -x[1])
concepts = concepts[:4000]
K = 8
MINCO = 2                       # 至少同现 2 个 unit 才计（压噪）
N = float(max(nunit, 1))
cnt = {ci: max(len(canon_rags[ci]), 1) for ci, _ in concepts}
by_unit = collections.defaultdict(list)
for ci, _ in concepts:
    for r in canon_rags[ci]:
        by_unit[r].append(ci)
pair = collections.Counter()
for r, cs in by_unit.items():
    cs = sorted(set(cs))
    if len(cs) < 2: continue
    for a in range(len(cs)):
        for b in range(a + 1, len(cs)):
            pair[(cs[a], cs[b])] += 1
sc = {ci: {} for ci, _ in concepts}
LIFT_MIN = 4.0    # 作者實測（2026-12-03）：noise 對（比丘×阿須/本堅）lift=3.07、good 對（世親×師子覺…）lift=4.94–27.85 → ≥4 切得乾淨
for (a, b), c12 in pair.items():
    if c12 < MINCO or a not in sc or b not in sc: continue
    lift = (c12 * N) / (cnt[a] * cnt[b])
    if lift >= LIFT_MIN:
        pmi = math.log(lift)
        sc[a][b] = pmi; sc[b][a] = pmi
pos_of = {ci: k for k, (ci, _) in enumerate(concepts)}   # related 與 items 同序＝位置索引
rel = []
for ci, _ in concepts:
    rel.append([pos_of[cj] for cj, _ in sorted(sc[ci].items(), key=lambda x: -x[1])[:K]])
concept = {
  "v": 1,
  "items": [{"id": ci, "canon": names_idx[ci]['canon'], "type": names_idx[ci]['type'], "w": cnt,
             "s": [s for s, _ in surf_stat[(names_idx[ci]['canon'], names_idx[ci]['type'])].most_common(6)]} for ci, cnt in concepts],
  "related": rel,   # 每项 -> top-K 概念索引
  "weights_max": concepts[0][1] if concepts else 0,
}
json.dump(concept, open(A + '/concept.json', 'w'), ensure_ascii=False)

# ── 体积报告 ──
def sz(p):
    b = open(p, 'rb').read()
    return len(b), len(gzip.compress(b, 9))
print(f"{'文件':<20}{'raw':>12}{'gzip':>12}")
tot_r = tot_g = 0
for f in ['vecs.bin', 'vecs.meta.json', 'expand.json', 'concept.json', 'names.rag.json', 'names.idx.json']:
    r, g = sz(A + '/' + f); tot_r += r; tot_g += g
    print(f"{f:<20}{r:>12,}{g:>12,}")
print(f"{'合计':<20}{tot_r:>12,}{tot_g:>12,}")
print('概念数=', len(concepts), ' 专名总数=', len(names_idx), ' expand词条=', len(expand), ' vecs块=', nblock)
