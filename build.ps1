# ys.adb 建置流程（印順法師佛學著作集）
#
# 需要：Go、Bun，以及旁邊的 adb-converter 工作區（通用的 adb 打包工具，第一步要一起存在）
# 資料：CBETA Y 的 sparse clone（預設 D:\2026\xml-p5\Y）＋圖檔 Y-images ＋大正藏對照表（repo 內 alignments\）
#
# 路徑集中在 paths.ts；要換位置就設環境變數（YS_XML／YS_IMAGES／YS_CORPUS_XML／YS_ALIGN／YS_DEPLOY）
$ErrorActionPreference = 'Stop'
Set-Location $PSScriptRoot

if (-not $env:YS_XML) { $env:YS_XML = 'D:\2026\xml-p5\Y' }
if (-not $env:YS_IMAGES) { $env:YS_IMAGES = 'D:\2026\xml-p5\Y-images' }
New-Item -ItemType Directory -Force build | Out-Null

go run ./cmd/y2adb -src $env:YS_XML -out 'build\ys-text.txt' -lbs 'build\ys.lbs.tsv' -img $env:YS_IMAGES -gaiji 'build\ys-missing-gaiji.tsv'
bun run prep.ts        # 附錄（data/appendix.txt）＋後記（data/ys-epilog26.txt）
bun run calibrate.ts   # 依對照表插入 <聯>
bun run addj.ts        # 補字元級 j（把 q 對回大正頁面）

# 補圖版：CBETA <graphic> 只有 75 個，Y-images 有 377 個；依頁碼把沒引用的插在 <頁> 後
python tools\inject-images.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '補圖失敗（tools/inject-images.py）' }

# 從 yinshun.adb 抽頁圖 PNG，補 Y-images 沒有的頁（只補還沒有 <圖> 的頁）
bun run tools\import-yinshun-images.ts
if ($LASTEXITCODE -ne 0) { throw '補 yinshun 頁圖失敗（tools/import-yinshun-images.ts）' }

# 術語斷詞修正：用 adb-converter 的共用詞表與 CLI（只修 <术>，不動 <聯>/q/j）
# canonical：D:\2026\adb-converter\data\terms.tsv、data\term-fixes.tsv
bun run ..\adb-converter\ts\tools\terms.ts fix --text build\ys-linked.txt --write
if ($LASTEXITCODE -ne 0) { throw '術語斷詞修正失敗（tools/terms.ts）' }

# 鏈結健檢：<术> 插入若動到 <聯>/q/j 的數量，就在打包前中止（不寫 deployment）
python tools\check-links.py
if ($LASTEXITCODE -ne 0) { throw '鏈結健檢失敗（tools/check-links.py）：不打包、不寫 deployment。' }

# doc 邊界盖章（rag-plan Phase A）：只在正文新增 u="文"（含 auto a="1"）屬性，
# 不動 <聯>/q/j、不改行數、不立 rag 號。就地覆寫 build\ys-linked.txt，先留 .pre-u 對照
# （沿用本區 .before-* 慣例）。units/ledger 給 Phase B 推 GB10 重嵌。
Copy-Item build\ys-linked.txt build\ys-linked.pre-u.txt -Force
bun run tools\stamp-u.ts build\ys-linked.txt build\ys-linked.txt build\ys-u-units.json build\ys-u-ledger.tsv
if ($LASTEXITCODE -ne 0) { throw 'stamp-u 盖章失敗（tools/stamp-u.ts）：不打包、不寫 deployment。' }

# 全向量版（裕文 372）：把「有唯一對應 SVG」的點陣圖 <圖 n="png|gif/…"> 改指 SVG。
# 多圖頁（_01/_02…）與缺 SVG 者不動（列 report），避免換錯圖。
python tools\to-svg.py --write
if ($LASTEXITCODE -ne 0) { throw '點陣轉向量失敗（tools/to-svg.py）' }

# ── 以下三步 12-26 之前都只在 version-log 裡、不在本腳本（作者重跑 build.ps1 會靜默丟掉）──
# 12-27 正式寫進來（作者裁「可以動架構」；裕文 649/652 案）。順序照 12-26 的實際配方。

# 科判縮排：依目次鏈給天干標題補 ind="N"（12-19 裕文 608；12-26 實測 987 條）
python tools\heading-indent.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '科判縮排失敗（tools/heading-indent.py）' }

# 區末注塊照 2017 原書分行（12-26 裕文 636 裁區末後要的一步；12-26 實測切 1,321 條）
python tools\notes-wrap-2017.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '注塊分行失敗（tools/notes-wrap-2017.py）' }

# 偈頌句停空格（2026-12-27 裕文 649／652）：CBETA 的 <caesura/> 一個不少地還原成四個全形空格。
# 必須排在 calibrate／addj／terms 之後——那些對照是拿純文字去配的，太早插空格會弄壞 <聯>／q／j。
python tools\restore-caesura.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '偈頌句停空格失敗（tools/restore-caesura.py）' }

# 品名升為標題（2026-12-27 裕文 656；作者裁「可以啟動 ys 鏈修正」）：
# 《中觀論頌講記》冊5 那 27 條「<引> ＋ <段/>觀○○品第N</引>」改成 <章 u="文">…</章>，
# 與同冊懸論章題同款（實測同色 rgb(139,212,125)、同 18px）。同形的 191 條經文短句一律不碰；
# 只換標籤不刪行 ⇒ <聯>／q／j 的位移不受影響（check-links 複核 23,264／418／9,766／9,217 不變）。
python tools\pin-as-chapter.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '品名升標題失敗（tools/pin-as-chapter.py）' }

# 《妙雲集》序目縮排（2026-12-27 裕文 647；作者裁「可以做 647，做完就發版」）：
# 序目「全書的目次如下」那一段照紙本分三層——編（上／中／下 編）頂格不動、
# 部（一 般若經講記…）加 <縮 n="1"/>、篇（01 金剛般若…）加 <縮 n="2"/>，共 208 行。
# 段落用「全書的目次如下」（全庫唯一）到下一個 <卷 之間界定；斷言 編3／部24／篇184／其他0 才寫，
# 冪等（208 行都已有 <縮 時回 0、不寫檔）。
python tools\mulu-indent.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '序目縮排失敗（tools/mulu-indent.py）' }

# 書內互跳聯結補頁尾字母（2026-12-30 裕文 672；作者裁「更新 ys、放」）：
# 語料來源預燒的 `<聯 i="ys?<冊>p<頁>">` 少了頁 id 末尾的 a/b/c（實際頁 id 是 `35p636a`），
# 閱讀器按整串對頁對不上→「找不到頁碼 35p636」跳不過去。依現存 `<頁 id>` 補回唯一字母，
# 只改屬性值、不動行數與 <聯>/q/j 數量。只補「恰一個字母頁」者（實測 338 目標／404 條）；
# 模糊(0)與該頁未進庫者(12，如 10p207、37p928)一律不碰、留人工。
python tools\fix-ys-link-suffix.py build\ys-linked.txt
if ($LASTEXITCODE -ne 0) { throw '聯結補字母失敗（tools/fix-ys-link-suffix.py）' }

bun run pack.ts        # 打包 ys.adb（含 logo 與正文插圖；圖檔先查 images-override\，見 paths.ts）
Write-Host 'ys.adb rebuilt'
