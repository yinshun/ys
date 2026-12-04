# tools/rag — ys RAG aux 管线（GB10 定案脚本的本機歸檔）

GB10 執行位置 `/home/yap/rag13j/`（`ssh gb10-spark`；python=`/home/yap/venv/bin/python`，
`PYTHONPATH=/home/yap/mmdeps:/home/yap/hfdeps`）。本目錄是**同一份腳本的版控鏡像**——改腳本兩邊同步，以本倉為準。

## 一輪完整跑法（build.ps1 產出 ys-u-units.json 之後）

```text
1. 本機：把 build/ys-u-units.json 加 rag=index → scp 成 GB10 ys-u-units.rag.json
2. GB10：bash run_embed.sh          # 功耗治理跑 embed_cache.py（STOP≥88W/CONT≤68W，實測 peak 63W，5,490 塊 ~11 分鐘）
3. GB10：python extract_names.py    # DILA trie；三道閘：①ambiguous 黑名單 ②虛詞垃圾 ③2字零尊稱上下文=跨詞誤切 ④canon 黑名單 concept-blacklist.txt（作者評審裁決，40 條）
4. 本機：python tools/rag/expand-fgdict.py <fgdict xmls…> build/ys-linked.txt build/dict-expand.json
         （fgdict 需先 abx export；scp dict-expand.json 到 GB10）
5. GB10：python build_aux.py        # vecs.bin/meta、expand（DILA+fgdict，雙向登記）、concept（PPMI MINCO≥2＋lift≥4、items.s）
6. 本機：scp aux/*.json 回 out/ys-aux/ ＃ 必做——add-containers 吃的是本機副本
7. 本機：bun ts/tools/add-containers.ts <乾淨基底 ys.adb> out.adb "expand:data=expand.json" "concept:data=concept.json"
         # 注意：spec 用 : 分隔、Windows 盤符會截斷 → 相對路徑以輸入 adb 所在目錄為基準；
         #       已含同名容器的 adb 不能再注（會疊兩份）→ 一律從 build/ys.adb.bak-BC01FD3D 重注
8. 本機：bun ts/tools/aux-verify.ts <adb> [report.txt]   # reader 模組真實路徑驗收
```

## 定案參數（動它們前先想清楚，都有實測依據，見 docs/rag-plan.md §5）

| 項 | 值 | 依據 |
|---|---|---|
| related 算法 | 共現 PPMI（非質心餘弦） | 同域佛典質心無辨別力 |
| MINCO / LIFT_MIN | 2 / 4.0 | 噪音對 lift=3.07、好對 4.94–27.85 |
| related 索引 | 位置（items 下標），非 id | reader concept.ts 約定 |
| ③ 上下文閘 PRE | 只收雙字尊稱（單字「主」會救活「主張離蘊」） | 張離實案 |
| ③ 上下文閘 POST | 必須含 佛\|菩\|耶\|窟\|院\|寺（否則誤殺觀音/藥師） | 2026-12-04 實案 |
| expand 雙向 | fam 正反向都要登記（原 for a,c 寫法=重複正向，別名當不了鍵） | 羅雲→羅睺羅 實案 |
| ④ canon 黑名單 | concept-blacklist.txt（規則③之後的第二批人工裁決通道；只影響 byr/概念集，expand 族無 present 閘不受連坐） | 2026-12-04 第一批回填 |
| 功耗 | ≤100W；embed 用 run_embed.sh 治理 | 使用者明令 |

## 尚未版控的輸入（都在 GB10 /home/yap/rag13j/）
authority-surface2canon.tsv（源 D:\2026\fosizhi\out\authority.txt）、authority-expand.tsv、
authority-ambiguous.tsv（amb_filter.py 產）、ys-cache.npz（chunk 向量快取，**別刪**）、models/bge-m3。
