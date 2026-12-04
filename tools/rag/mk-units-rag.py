# mk-units-rag.py — 給 embed_cache.py 準備輸入：ys-u-units.json 加 rag=index
# 用法: python mk-units-rag.py <ys-u-units.json> <out.json>；完事 scp 到 GB10
import json, sys
src, dst = sys.argv[1], sys.argv[2]
u = json.load(open(src, encoding='utf8'))
for i, x in enumerate(u):
    x['rag'] = i            # embed_cache 以 u['rag'] 作单元序；u 制下＝位置索引
json.dump(u, open(dst, 'w', encoding='utf8'), ensure_ascii=False)
print('units=', len(u), '→', dst)
