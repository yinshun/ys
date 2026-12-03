# ys RAG 資料層方案（vecs ／ expand ／ concept ／ names ／ `<連>`）

> 2026-12-03。本檔是**已驗證決策＋執行規格**，供本工作區直接動手；原則性討論在
> `D:\2026\agent-norms\shutonggui.md`（書同軌），原型證據在 `D:\2026\adb-converter`（本檔附路徑）。
> reader（accelon26）側已於 2026-12-03 重建上線（`<連>`＋反鏈吃 聯/連），**本檔不含 accelon26 改動**。

---

## 0. 已定案（不再翻燒餅）

1. **doc 命名空間＝`u="文"`，退役 `rag="n"`。**
   理由：adb 建置後 u="文" 實例集凍結＝天然穩定 id；讀窗有「自動載入更多」，尺寸非硬限制；
   `u="文"` 可手工加也可腳本加，與 `<聯 j>` 同套路子。rag 的 dense 全局號正是書同軌 §2.1 的壞味道。
2. **auto 邊界＝`u="文" a="1"`**（渲染層 2026-10-31 既有語義：`a="1"`＝非原書手工；`連` 的 `a` 在 术 分支、結構標籤上無衝突）。
   規則：既有手工 u="文" **全部保留不併**；相鄰 u="文" 間正文 >3,500 字時，在內部 `<段>` 注 `u="文" a="1"`。
   實測（328,770 行）：正文 `u="文"` 錨點 **6,681**（手工 6,275＋auto 406），**檢索 doc 集**經「連續目錄節點只切最上層」collapse ＝ **units 5,481**（手工 5,075＋auto 406；1,138 個「有標題無內文」嵌套節點併入頂層，≤8 字微 doc 765→12）；字數 p10=101、p50=609、p90=3,087；
   已知殘留：3 個 >4,500 字單元是**表格/無段區塊**（依 §5-1 不兜底切）。
3. **插樁點＝`build.ps1` 裡 `pack.ts` 之前**，就地改 `build\ys-linked.txt`。
   `build/` 整目錄已 gitignore → **版控文本零增量**（只多一支腳本）。注屬性不改 `<聯>/q/j` 計數，
   `check-links.py` 閘道不會誤報。
4. **vecs＝內容尋址增量**：chunk 的 sha1 → int8 向量快取（GB10 `ys-cache.npz`）。
   只改標籤 → `embedded 0`、秒過（實測快取命中 4283/4283）；改字 → 只重嵌變動塊（實測命中 4282、待嵌 1、0s）；
   改結構 → 重裝配（純算術、秒級）＋僅變動塊重嵌。快取 ~5 MB 要保留，是「免全量」的依據。
5. **體積（打进 ys.adb 副本實測，基準 31.3 MB）**：
   | 變體 | 最終 | 增幅 |
   |---|---|---|
   | 全 raw | 37.7 MB | +20.7% |
   | **vecs raw＋aux gzip（建議）** | 36.2 MB | **+15.6%** |
   | 全 gzip | 35.1 MB | +12.1% |
   vecs 佔大頭（int8 4,283 塊×1024 ＝ 4.39 MB，gzip 僅省 25%→ 建議 raw 存、免解壓可 mmap）。
6. **expand（關鍵詞展開）兩檔制**：authority 別名圖∩語料，`surface 語料頻次 ≥300 → 判泛義丟`
   （抓到 86 條：如來7481/解脫5051/涅槃5288/大師3985/功德3463/無明1851…）→ **4,127 條可信邊**
   （印度→天竺/閻浮提…、世親→天親/婆藪槃豆、極樂世界→安養/須摩提…）。
   **別稱與「相關概念」必須分兩欄**；近代人物（太虛）不在 DILA → 語料共現法兜底
   （實測 太虛→太虛大師/虛大師/太虛法師；印順→印順法師/導師/老法師，PMI·IDF＋共享長名加成）。
7. **concept＝build 期預計算**：每概念（專名）取「提及它的所有 u 单元向量」均值歸一為質心，
   兩兩餘弦 top-8 存表（3,578 概念，0.39 MB raw／0.06 gz）→ 運行期查表，網頁版零模型。
   已知失真：同書文體帶偏（修法＝質心減去所屬書均值再比）、多義詞單質心糊（先按義分簇）、
   共現≠相關（師徒名黏在一起）。現雲偏實體人名/地名 → 抽象法義概念從 glossary（4,097 筆）補。
8. **names＋`<連>` 一條龍**：authority trie（surface2canon 137,494 surface）掃語料 →
   423,331 命中／9,691 正名／標注 4,194/4,210 单元；經频次黑名單過濾後 →
   在正文人名/地名注 `<連 i="authority?{key}" q="…">`（同 fosizhi 已上線的形態）。
   `連` 是 zero-VA skip tag：**包著的姓名仍是真實文本**（可檢索、可塗紅、位址不位移）；
   ragText/u 正文抽取**不剔 `連`**（只去標籤留文字），`<聯>` 才在剔除名單。
9. **評測紀律**（兩把尺的教訓，匯報告時要引用）：
   - 13j 三傳尺：詞面 0.483 ＞ 向量 0.260——**古籍逐字共引經文時詞面天然占優**，這是特例不是常態；
   - yinshun 尺：向量 top-10 有 **59.7%** 是詞面 top-10 完全抓不到的
     （《原始佛教聖典之集成》↔《雜阿含經論會編》vec 0.895／lex 0.157／詞面排名 73）；
   - **返回層去重必做**：增注本/重訂本是同書近重複（曾佔掉 0.914/0.913 兩個槽位），按「書 base＋內容哈希」去重；
   - 上線前先建 golden 集（50–100 組查詢對），禁止用聚合相似分數當效果宣稱。

---

## 1. 現有資產（都用得到，別重做）

| 資產 | 路徑 | 備註 |
|---|---|---|
| u 盖章器 | `D:\2026\adb-converter\build\stamp-u.ts` | 併入本區時搬 `tools/stamp-u.ts`（僅 node:fs/node:crypto，可直接搬） |
| u units＋帳本 | `..\adb-converter\out\ys-u-units.json`、`ys-u-ledger.tsv` | 帳本欄：line/auto/h/before_ctx/after_ctx（TEI 變動對帳用） |
| 增量嵌入器 | GB10 `/home/yap/rag13j/embed_cache.py` | argv: units cache out；模型 `/home/yap/models/bge-m3` |
| 向量快取 | GB10 `/home/yap/rag13j/ys-cache.npz` | ~5 MB，**留著**，免全量的本體 |
| 舊 rag 系向量 | `..\adb-converter\out\ys-aux\vecs.*` | **rag 鍵過期**，u 定案後需按 §2-B 重嵌重鍵 |
| aux 產生器 | GB10 `/home/yap/rag13j/build_aux.py`（vec/expand/concept/names 壓縮載荷） | 同目錄 `extract_names.py`、`amb_filter.py`、`authority-expand.tsv`、`authority-ambiguous.tsv` |
| 容器注入 | `..\adb-converter\ts\tools\add-containers.ts`、`vecs-verify.ts`、`recommend.ts` | `vecs:meta=…;raw=…` 多容器語法已驗證 |
| 權威別名表 | `..\adb-converter\out\authority-surface2canon.tsv`（源 `D:\2026\fosizhi\out\authority.txt`） | 109,178 正名／36,456 條帶別名 |
| u 分布依據 | 本檔 §0-2 實測數字 | u="文" 全在 head 標籤、`段` 從無 u（auto 補 406 全在段） |

GB10 環境：`ssh gb10-spark`；`PYTHONPATH=/home/yap/mmdeps:/home/yap/hfdeps /home/yap/venv/bin/python`；
HF 直連/xet 會卡死 → 用 hf-mirror＋多連線 Range（`/home/yap/pdl.py`、`dl-par.sh` 已留）；長跑 tmux＋冪等。
全量嵌入實測：13j 1,448 塊 77 s；ys 4,306 塊 GPU 空 3–5 分鐘、被佔用 9–13 分鐘。

---

## 2. 執行階段

### Phase A — stamp-u 併入建庫（最小步，先做這個）
1. 把 `stamp-u.ts` 搬到本區 `tools/stamp-u.ts`，SRC/OUT 改本區路徑。
2. `build.ps1` 在 `check-links.py` 之後、`to-svg.py`／`pack.ts` 之前插入：
   ```powershell
   Copy-Item build\ys-linked.txt build\ys-linked.pre-u.txt -Force
   bun run tools\stamp-u.ts build\ys-linked.txt build\ys-linked.txt build\ys-u-units.json build\ys-u-ledger.tsv
   ```
   （就地覆寫；`.pre-u` 沿用本區 `.before-*` 慣例。）
3. 驗收：units=6,619（手工 u 數随 TEI 版本會微動，以自洽為準）、`含 <> 殘留=0`、
   `聯/q/j` 計數與 stamp 前一致、`build.ps1` 全程綠、新 adb 用 accelon26.exe 開檔正常。

### Phase B — vecs 按 u 重嵌＋進 adb
1. 推 `build\ys-u-units.json` → GB10，跑 `embed_cache.py`（快取沿用 ys-cache.npz；
   邊界改了 expect 大部分塊重嵌，**一次全量 5–13 分鐘**，之後標籤級改動＝0）。
2. `build_aux.py` 以 u 鍵重產 vecs.bin/meta、expand、concept、names；
3. `add-containers.ts` 注進本區產的 adb（建議變體：**vecs raw＋aux gzip**）；
4. 驗收：`vecs-verify.ts` 讀回 OK、adb linecount 不變、`recommend.ts` 對照 2–3 個已知例子
   （增一↔相應部 vec≈0.895、庖人→內饔/膳夫系）與 GB10 numpy 一致。

### Phase C — `<連>` 人名/地名標注（数据侧新功能）
1. 以 `extract_names.py` 的 per-unit 標注＋黑名單（頻次≥300、`authority-ambiguous.tsv`）產候選；
2. 注記格式：`<連 i="authority?A001444" q="…">楊衒之</連>`（key 用 surface2canon 的 DILA key；`q` 可留空）；
   先只做**第一冊**（或 2 本書），出 20 例抽檢表（命中／上下文／判定）給作者核可，**再全量**；
3. 消歧規則按書同軌精神：高頻尊稱（如來/世尊/釋尊）列「需上下文」名冊，不硬標也不硬刪；
4. 驗收：`聯` 計數不變、`連` 是 skip tag → **VA/行錨零漂移**（diff 對照舊 adb 驗證）、
   accelon26.exe 實測底線顯示＋點擊跳 authority＋authority 側反鏈出現。

### Phase D — 交接 accelon26（另工作區，本區只出規格）
- `segments()` 把 **帶 `u="文"` 的實例**（per-instance 值篩，照 `read-window.linesOfAttr`）當 doc 邊界；
- `RecommendSections(uVA,k)`＝查 vecs 容器點積；返回層做 base+內容去重；
- 搜索框接 expand（聯集／替換）；側欄接 concept 雲。

---

## 3. 紅線（照舊）

- **不動 accelon26**；發現 reader 問題記錄回報，回 `d:\2026\adb-converter` 處理。
- **不發佈官網**；產物複製 `D:\accelon3\` 即可（發佈交 adb-converter）。
- 含 CJK 一律寫一次性 `.py`/`.ts` 用 `python`/`bun` 跑，**絕不用 PowerShell inline/`-c`**；
  後台加 timeout、收工清子行程。
- `docs/ys-steps.md`／`README.md`／`version-log.md` 隨實測數字同步（§4 文件跟著改）。

## 4. 回報格式（每 Phase 結束）

指令輸出關鍵計數（units/聯/q/j/xrev/連）、adb 大小＋sha 前 12、驗收清單逐項 ✓/✗、
與本檔基線的偏差及原因。**未決問題不要自己拍**，列出來帶回母區討論：

## 5. 未決（2026-12-03 作者裁決）

1. **表格不兜底切**（已定案）：stamp 只在 ≥3,500 字的 `<段>` 處補 auto 邊界，表格/無段區塊保持單一 u doc（按句切會碎）。實測最大 5 塊 auto=0、未被切 → 規則已達成。
2. **微型 u doc（已定案＝結構規則，非字数地板）**：≤8 字的 765 塊＝764 手工「容器型標題節點」（正釋/釋論/自序/乙 相…，集中講記類），非 bug。**採結構規則**：stamp-u 線性重導時，**連續「有標題無內文」的手工 `u="文"`（同一本書、非 auto）只在最上層那個切 doc**，其餘併入（錨點仍留正文供導覽，只是不各自成微 doc）。實測 units 6,619→**5,481**、≤8 字 765→12（殘留 12 為索引/詞條頭，非目錄鏈，可接受）、p10 8→101；無需另設字數地板。`聯/q/j`、linecount、VA 零變動。
3. **concept（已修，2026-12-03）**：兩段修——① **泛義黑名單**進 `extract_names.py`：命中 `(canon,surface)∈authority-ambiguous.tsv`（§0-6 既有的 87 條泛義別稱：如來/世尊/解脫/大師…）就丟（總命中 423,179→322,992，泛義丟 100,187、正名 9,686→9,657）；② **related 改「共現 PPMI」**（取代質心餘弦——質心法在同域佛典辨別力不足，hub 質心≈全局平均，去書均值也救不了）。實測：釋迦牟尼佛→淨飯王/悉達/尼連禪河/毘琉璃王、世親→師子覺/師子賢/月官/寂護、舍利弗→優波底沙/摩訶俱稀羅、極樂世界→法藏比丘/彌陀/曇鸞——皆真語義近鄰。**已注入測試 adb 並經 reader（`concept.ts`）驗證**。殘留：概念集仍有少量 gazetteer 假正名（如「可能」）在 87 條黑名單之外，後續可再擴黑名單。
6. **vecs→UI 欄位缺口**：`recommend.ts` 需 `vecs.meta.ids`/`va`（每单元的 section id ＋ VA），但 `build_aux.py` 目前只吐 `rag`（位置）。Phase D 完整「相關節推薦」前要在 build_aux（或 add-vecs）依 reader 单元→VA 對映補 `ids`/`va`。
4. **舊 rag 系資產已清除**：`out/ys-rag.txt`、`ys-aux/ys-rag{,-gz,-mix}.adb`、`names.rag.json(.gz)` 移入資源回收筒（可復原）；`vecs.bin`/`concept`/`expand` 留待 Phase B 以 u 鍵覆寫。
5. 跨庫 `<連>` 的 key 穩定性依賴 DILA 版號（A…/PL…）——authority.txt 若換版，走帳本對帳流程。（未裁，維持流程）
