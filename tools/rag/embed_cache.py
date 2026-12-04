# embed_cache.py — 內容尋址增量 embedding（通用）
#   輸入  units.json  [{rag, h, text}]      （h=单元正文哈希，本腳本另按 chunk 哈希建快取）
#   快取  cache.npz   {chash(str)→int8 向量 + scale}，跨 rebuild 保留
#   輸出  vecs.npz    按 rag 排序：rag, offsets, q(int8), scale, dim, model
#   關鍵：只有 chunk 哈希不在快取時才跑模型；rebuild 時文字没改 → embedded 0。
import json, os, sys, time, hashlib, re
import numpy as np, torch
from transformers import AutoModel, AutoTokenizer

UNITS = sys.argv[1] if len(sys.argv) > 1 else '/home/yap/rag13j/ys-units.json'
CACHE = sys.argv[2] if len(sys.argv) > 2 else '/home/yap/rag13j/ys-cache.npz'
OUT   = sys.argv[3] if len(sys.argv) > 3 else '/home/yap/rag13j/ys-vecs32.npz'
MAXC = 6000

def chunks(text):
    if len(text) <= MAXC: return [text]
    out, cur = [], ''
    for p in re.split(r'(?<=[。；！？])', text):
        if len(cur) + len(p) > MAXC and cur: out.append(cur); cur = ''
        cur += p
    if cur: out.append(cur)
    return out
chash = lambda t: hashlib.sha1(t.encode('utf8')).hexdigest()

units = json.load(open(UNITS, encoding='utf8'))
# 載舊快取
cache = {}
if os.path.exists(CACHE):
    z = np.load(CACHE, allow_pickle=True)
    for h, v, s in zip(z['chash'], z['cq'], z['cscale']):
        cache[str(h)] = (v.astype(np.int8), float(s))
print(f'cache loaded: {len(cache)} 個 chunk 向量', flush=True)

# 收集需要的 chunk（去重）
need = {}
plan = []   # per unit: list of chunk hashes
for u in units:
    hs = []
    for c in chunks(u['text']):
        k = chash(c)
        hs.append(k)
        if k not in cache and k not in need: need[k] = c
    plan.append(hs)
todo = list(need.items())
print(f'units={len(units)} 需 chunk={sum(len(p) for p in plan)} 快取命中={sum(len(p) for p in plan)-len(todo)} 待 embedding={len(todo)}', flush=True)

if todo:
    tok = AutoTokenizer.from_pretrained('/home/yap/models/bge-m3')
    model = AutoModel.from_pretrained('/home/yap/models/bge-m3', dtype=torch.float16).cuda().eval()
    t0 = time.time()
    for i in range(0, len(todo), 16):
        batch = todo[i:i+16]
        e = tok([c for _, c in batch], padding=True, truncation=True, max_length=8192, return_tensors='pt').to('cuda')
        with torch.no_grad():
            v = model(**e).last_hidden_state[:, 0]
            v = torch.nn.functional.normalize(v, dim=-1).float().cpu().numpy()
        for (k, _), vec in zip(batch, v):
            s = float(np.max(np.abs(vec))) or 1.0
            cache[k] = (np.round(vec / s * 127).astype(np.int8), s)
        print(f'embedded {min(i+16,len(todo))}/{len(todo)}  {time.time()-t0:.0f}s', flush=True)

# 按 rag 排序組裝
rags, off = [], []
ptr = 0
for u, hs in zip(units, plan):
    rags.append(u['rag']); off.append([ptr, ptr + len(hs)]); ptr += len(hs)
qs, scs = [], []
for hs in plan:
    for k in hs:
        v, s = cache[k]; qs.append(v); scs.append(s)
np.savez(OUT, rag=np.array(rags, dtype='int32'), offsets=np.array(off, dtype='int32'),
         q=np.stack(qs), scale=np.array(scs, dtype='float32'), dim=1024, model='bge-m3')
np.savez(CACHE, chash=np.array(list(cache.keys())),
         cq=np.stack([cache[k][0] for k in cache]), cscale=np.array([cache[k][1] for k in cache], dtype='float32'))
print(f'DONE vecs={OUT} blocks={len(qs)} | cache={CACHE} total_chunks={len(cache)}', flush=True)
