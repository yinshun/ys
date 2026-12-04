# expand-fgdict.py — 從佛光大辭典抓「又作/音譯」異譯族 → dict-expand.json（併入 build_aux 的 expand）
# 定案（2026-12-03/04）：fgdict.adb 無主詞條（只有複合詞條），走全文嚴格錨。
#   輸入 = abx export 的 fgdict XML（fgdict.adb 與 fgdict.legacy.adb 兩版都掃）+ ys-linked.txt。
#   規則：W（梵…），又作/又名/亦作/舊譯/音譯…LIST 內聯錨 ＋ 詞條頭(<詞>)錨；
#         放寬錨（詞緊鄰即算）會把「(一)比丘」枚舉誤成族 → 禁用。
#   族=union-find；頭詞=族內 ys 語料最高頻；僅保留 ≥2 成員在語料出現的族。
# 用法（本機 bun/python 皆可，路徑按實際改）：
#   python expand-fgdict.py <fgdict-vol1.xml> <legacy1.xml> <legacy2.xml> ... <ys-linked.txt> <out.json>
import re, sys, json, collections
ARGS = sys.argv[1:]
if len(ARGS) < 3:
    print(__doc__)
    sys.exit(2)
XMLS, CORPUS, OUT = ARGS[:-2], ARGS[-2], ARGS[-1]
HAN = r'[\u3400-\u9fff][\u3400-\u9fff·]{0,7}'
KW = r'(?:又作|又名|又稱|亦作|也作|或作|亦名|一作|舊作|音譯|舊譯|古譯|異譯|也譯|或譯)'
corpus = open(CORPUS, encoding='utf8').read()
pairs = set()
for fp in XMLS:
    t = open(fp, encoding='utf8').read()
    ents = re.split(r'<詞>((?:[^<]|<(?!/詞>))*)</詞>', t)
    strip = lambda x: re.sub(r'<[^>]*>', '', x)
    for i in range(1, len(ents) - 1, 2):
        W = ents[i].strip(); body = strip(ents[i + 1])
        if not W or len(W) > 12: continue
        for mm in re.finditer(KW + r'((?:' + HAN + r'|[^、，；。]{1,8}(?=[、，])){1,8})', body):
            vs = [v.strip() for v in re.split(r'[、，]', mm.group(1))]
            vs = [v for v in vs if re.fullmatch(HAN, v) and v != W]
            pre = body[max(0, mm.start() - 210):mm.start()]
            im = re.search('(' + HAN + r')（[^（）]{0,200}）[，,]?$', pre)
            w2 = im.group(1) if im else (W if (pre.strip().endswith(W) or len(pre.strip()) < len(W) + 4) else None)
            if w2:
                for v in vs:
                    if v != w2: pairs.add((w2, v))
    plain = strip(t)
    for mm in re.finditer('(' + HAN + r')（[^（）]{0,200}）[，,]?\s*(?:' + KW + r')((?:' + HAN + r'|[^、，；。]{1,8}(?=[、，])){1,8})', plain):
        w2 = mm.group(1)
        for v in re.split(r'[、，]', mm.group(2)):
            v = v.strip()
            if v and re.fullmatch(HAN, v) and v != w2: pairs.add((w2, v))
parent = {}
def find(x):
    parent.setdefault(x, x)
    while parent[x] != x: parent[x] = parent[parent[x]]; x = parent[x]
    return x
for a, b in pairs:
    ra, rb = find(a), find(b)
    if ra != rb: parent[ra] = rb
fam = collections.defaultdict(set)
for a, b in pairs: fam[find(a)].add(a); fam[find(b)].add(b)
out = {}
for members in (sorted(v) for v in fam.values() if len(v) >= 2):
    hits = [(m, corpus.count(m)) for m in members]
    hits = [h for h in hits if h[1] > 0]
    if len(hits) < 2: continue
    hits.sort(key=lambda x: -x[1])
    out[hits[0][0]] = sorted(set(m for m, _ in hits[1:]) - {hits[0][0]})
json.dump(out, open(OUT, 'w', encoding='utf8'), ensure_ascii=False)
print('pairs=', len(pairs), 'families kept=', len(out))
