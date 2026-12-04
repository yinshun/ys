# 工作區規則（D:\2026\ys）

## 1. 只管 ys.adb 與 tx.adb

這個工作區只處理 `ys.adb`（印順法師佛學著作集）與 `tx.adb`（太虛大師全集）。
其他 adb（taisho、wxzj、goryeo、swjzz…）或通用 adb 工具，屬於隔壁
`D:\2026\adb-converter`，不要在這裡改。

## 2. 本機可以部署，官網不能

- **可以**直接覆寫 `D:\accelon3\ys.adb`（本機測試位置），不必先問。
- **不可以**發布到官網／鏡像（`shutonggui.cn`、`nissaya.cn`）：`ys.adb`、`ys.html`
  上傳都算發布，要等使用者說「發布新 adb」。
- **發布交給 adb-converter（作者 2026-11-06 定案）**：本工作區只負責**產出 adb**
  （`build.ps1` → `D:\accelon3\ys.adb`）並更新 `deploy/adb-notes.json` 的改版說明；
  **不要自己上傳**。部署由 `D:\2026\adb-converter` 統一處理（程序＋需要更新的 adb
  一起上，`deploy.ts` 會重生 index／manifest）。`publish.ps1` 已停用，只留著當緊急紀錄。
- `build.ps1` 最後一步（`pack.ts`）就是寫 `D:\accelon3\ys.adb`，那是允許的。

## 3. 修 accelon26（2026-12-03 作者裁決：本工作區＝ys 母區，可直接動手）

**舊規則**：本工作區看到「修 accelon26」→ 不動手、回 `d:\2026\adb-converter` 處理。
**現況（作者 2026-12-03「你就是 ys 母區」）**：本 session 同時負責 `D:\2026\adb-converter`
（accelon26 reader：`wails/` Go 宿主 ＋ `ts/`）→ Phase D 等 reader 改動**自己做**，不再當外部交接阻塞。
仍守的红线：①**重構／重建／部署 exe 前不覆蓋正在運行的那份**（先 build 到測試產物、驗證再上；本機有並發 adbprobe/eval 行程會吃 accelon3 下的 adb）；②發布官網仍只在使用者說「發佈」時、交 `adb-converter` 統一處理；③含 CJK 一律走一次性 `.py`/`.ts`，不用 PowerShell inline。

## 4. 文件跟著改

產物數字、流程或輸出路徑有變動時，**直接**同步更新 `README.md` 與
`docs/ys-steps.md`，不必先問。

## 現況（2026-12-03 21:30）

- `D:\accelon3\ys.adb` ＝最新建置（2026-12-03 **Phase B 資料層**：Phase A `stamp-u` `BC01FD3D` ＋ 注 `expand`（**8,009 頭詞**（反向登記修復後；羅雲→羅睺羅 別名均可反查）；DILA 別名族＋佛光異譯族 509 組，比丘↔苾芻；虛詞垃圾/跨詞誤切已剔）；`concept`（**2,214**，共現 PPMI＋lift≥4；items 帶 `s` surface 族；閘①ambiguous②虛詞③零上下文跨詞④canon黑名單40條〔2026-12-04 第一批裁決：大乘/比丘/可能/義諦/薩迦…〕見 `tools/rag/concept-blacklist.txt`）；reader UI 串接源碼已寫、`accelon26.html`／exe 待重 build），**本機新版 `9E9607DBC100` 未上架（官網現 cef43da034ed＝規則④前）**（發布交母區 `adb-converter`；見 version-log 12-04 列）：31,822,819 bytes、
  SHA256 `9E9607DBC100…`、`linecount 328,770`（正文 `u="文"` 錨 6,681；**檢索 doc units 5,481**＝手工 5,075＋auto `a="1"` 406，連續目錄節點 collapse；退役 `rag`；vecs 5,490 塊已在 GB10 產好、**未注入**，待 `meta.ids/va` §5-6）、`<聯>` 23,679（含 `place="inline"` 的行內大正／南傳對照）、`j` 9,214、`<引>` 49,103、`<註>` 11,125（`<釋>` 10,730；356：區 0 已歸零——43 條行內括注改留內文、不立注號）。`<聯>` 改成引文開頭一個「大正」晶片；`<釋>` 在每一區之末（2026-11-17 裕文 298 細化：注號「區.註」一換區就落筆，區含章／節／項；11-18 裕文 310 再修：換區 flush 插到**該區標題行之前**（區界），不再落在引用點——首引在正文中間時注文不劈開本文，區界合理 98.6%）；新增 `xrev` 反鏈快查表（23,679 筆＝taisho `<聯>` 數）與 `<术 sk|pi|tb="…">` 術語標記（8,951 條：梵 8,480／巴 466／藏 5；`glossary` 詞彙表 4,080 筆（每列含 line／page／off／hanline，閱讀器用行號＋行內漢字精準跳）；CB 缺字 gaiji=484 missing=0；插圖資源 359 張（正文 `<圖>` 標籤另計，t="圖版" 見 build/）＋文字表格 <表> 259 張；見 build/term-table.tsv、佛光辭典對照 build/fgdict-terms.tsv）。
- 目次層級改成 18 層鏈（`<書 t="部,章,節,項,干,一,數,Ａ…">`）：`<cb:mulu level>`
  1→部、2→章、3→節、4→項、5→干、6→一、7→數、8 以後→ＡＢＣ…，與 `yinshun.adb` 的目錄一致；第一個 `<head>` 等於書名時不開節點；引文不跨標題行（`calibrate` 的 `headingSkip`）。
- **術語斷詞（2026-11-01）**：用 `D:\2026\adb-converter` 的共用機制——`bun run ..\adb-converter\ts\tools\terms.ts fix --text build\ys-linked.txt --write`（詞表 `data/terms.tsv` 3,302 條、修正表 `data/term-fixes.tsv`）；只修 `<术>`，不動 `<聯>`/q/j；可重複執行（第二輪 0、0）。本 repo 不再自帶詞表／修補程式。
- **紙本註號（2026-11-21 裕文 356 改基準）**：`tools/build-note-map-2017.ts` 以 Accelon2017 成品庫 `D:\2026\adb-converter\yinshun.adb` 為準——逐冊（冊 id 1..43 == 2017 `<書 id>`）讀 2017 的 `<段/><釋 n="區.註">`，與 CBETA `Y01..44` 的 `yinshun-notes` 注文字做「純漢字全等 LCS＋首 20 字單調帶模糊」配對，產 `data/note-numbers.tsv`（`冊\tCBETA n\t冊.區.註`）。取代舊 `build-note-map.py`（從舊 corpus `<ptr>` 位置推，位置一錯整冊位移）。y2adb 用 `-notes` 讀它，`<註 n>`／`<釋 n>` 顯示「區.註@冊」（顯示只看 `@` 前）。文字真有出入、對不上的 CBETA 注（約 277 條）**沿用前一條已對上注的紙本區＋順延新序號**，絕不退回區 0。**區 0 已絕跡**：正文裡非 `place="inline"` 的行內 `<note>`（年譜「（記者附識）」「（世親）」、冊30「新訂」等 43 條括注）由 main.go `case "note"` 改留內文括注、不立注號（照 2017：這些是內文括注不是編號腳註）；經題這種 CBETA 沒標標題的區界，靠注號自帶的正確紙本區號觸發 310 換區 flush 落在下一區標題行前。
- `pack.ts` 只寫部署位置，工作區不留 `ys.adb`。
- **發布亮點（下次發布要提）**：漢梵對照是 ys.adb 的特色，CBETA 沒提供——`<术>` 8,966 條＋`build/term-table.tsv` 詞表，可給使用者斷詞與術語查詢；`ys.html`／公告要寫這段（見 README「特色：漢梵對照」）。
- `D:\accelon3\tx.adb` 目前與 `D:\2026\adb-converter\build\tx.adb` 一致；
  本 repo 尚無 tx 的建置流程。

---

## 語義分句與軌號（canonical）

指導性原則見 `D:\2026\agent-norms\shutonggui.md`（書同軌）：句級地址、最小切分、
軌號（`track_id`）與 crosswalk。本區只放實作與資料，不另存一份原則再改。
