# amb_filter.py — 從 by_rag 統計 surface 頻率，標出 authority 別名圖裡的「泛義歧義邊」與「可信展開」
import json, collections
by = json.load(open('/home/yap/rag13j/names-by-rag.json', encoding='utf8'))
surf = collections.Counter(); cofs = collections.defaultdict(collections.Counter)
for rag, fs in by.items():
    for s, c, t in fs:
        surf[s] += 1; cofs[c][s] += 1
amb = []; good = []
for c, ss in cofs.items():
    main_by_name = c  # authority 正名形＝canon 字面本身
    for s, n in ss.items():
        if s == c: continue
        if n >= 300: amb.append((c, s, n))            # 高频 surface＝泛义词，判误并
        else: good.append((c, s, n))
print('可信别名边(surface<300)=', len(good), ' 疑似泛义歧义边(surface>=300)=', len(amb))
print('--- 歧义样例(应丢弃/降级为“相关”) ---')
for x in sorted(amb, key=lambda z: -z[2])[:14]: print('  ', x)
g = collections.defaultdict(list)
for m, s, n in good: g[m].append((s, n))
print('--- 可信展开(正名→别名) ---')
for m in ['印度', '中國', '極樂世界', '釋迦牟尼佛', '彌勒', '龍樹', '無著', '世親', '王舍城', '舍衛', '釋尊']:
    if m in g:
        print('  ', m, '→', ', '.join(s for s, _ in sorted(g[m], key=lambda z: -z[1])[:8]))
# 导出成品：可信展开表 + 歧义表
with open('/home/yap/rag13j/authority-expand.tsv', 'w', encoding='utf8') as f:
    f.write('canonical\talias\tcorpus_count\n')
    for m, s, n in sorted(good, key=lambda z: (z[0], -z[2])):
        f.write(f'{m}\t{s}\t{n}\n')
with open('/home/yap/rag13j/authority-ambiguous.tsv', 'w', encoding='utf8') as f:
    f.write('canonical\tgeneric_surface\tcount\n')
    for c, s, n in sorted(amb, key=lambda z: -z[2]):
        f.write(f'{c}\t{s}\t{n}\n')
print('導出 authority-expand.tsv / authority-ambiguous.tsv')
