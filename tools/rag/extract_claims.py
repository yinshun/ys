# extract_claims.py v2 — 抽印順法義主張（嚴格錨）
#   錨：第一人稱立場語 16 條。抽取含錨整句（句界 。！？；…），cap 260 字。
#   修飾：句首殘留標點修剪；引號內轉引偵測（錨前有未閉合 『 或 「→ quote=true，
#         如《太虛大師年譜》引太虛語——仍是主張紀錄、標明非印順本人）。
import json, re, collections
units = json.load(open('/home/yap/rag13j/ys-u-units.rag.json', encoding='utf8'))
ANCHORS = ['我以為','我認為','我覺得','我主張','我敢說','我的看法','我的意見','我的見解',
           '我確信','我深信','依我看來','個人認為','我的理解','我的態度','在我看來','我的論斷']
PUNCT = '。！？；…\n'
items = []
per_anchor = collections.Counter()
per_book = collections.Counter()
quoted = 0
for u in units:
    t = u['text']
    for a in ANCHORS:
        start = 0
        while True:
            i = t.find(a, start)
            if i < 0: break
            s = 0
            for p in PUNCT:
                j = t.rfind(p, 0, i)
                if j > s: s = j + 1
            e = len(t)
            for p in '。！？':
                j = t.find(p, i)
                if 0 <= j < e: e = j + 1
            sent = t[s:e].strip().replace('\n', ' ')
            while sent and sent[0] in '。！？；，、：': sent = sent[1:]
            isq = ('『' in t[s:i] and ('』' not in t[s:i] or t[s:i].count('『') > t[s:i].count('』')))
            if isq: quoted += 1
            if len(sent) > 260: sent = sent[:260] + '…'
            items.append({'rag': u['rag'], 'book': u['book'], 'anchor': a,
                          'quote': isq, 'text': sent})
            per_anchor[a] += 1; per_book[u['book']] += 1
            start = i + len(a)
json.dump({'v': 2, 'anchors': ANCHORS, 'items': items},
          open('/home/yap/rag13j/claims.json', 'w', encoding='utf8'), ensure_ascii=False)
out = [f'units={len(units)} 主張句={len(items)} 轉引(引號內)={quoted} 本人={len(items)-quoted}']
out.append('== 按錨 ==')
for a, n in per_anchor.most_common(): out.append(f'  {a}\t{n}')
out.append('== 按書 top10 ==')
for b, n in per_book.most_common(10): out.append(f'  {b}\t{n}')
out.append('== 本人主張樣本 10 ==')
mine = [it for it in items if not it['quote']]
import random
random.seed(11)
for it in random.sample(mine, min(10, len(mine))):
    out.append(f"  [{it['book'][:10]}] {it['text'][:90]}")
out.append('== 轉引樣本 3 ==')
q = [it for it in items if it['quote']]
for it in q[:3]:
    out.append(f"  [{it['book'][:10]}] {it['text'][:90]}")
open('/home/yap/rag13j/claims.out', 'w', encoding='utf8').write('\n'.join(out))
print('claims=', len(items), 'quoted=', quoted)
