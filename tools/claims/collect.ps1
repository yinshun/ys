# collect.ps1 — 從 GB10 拉回最新抽取結果，按妙雲集/華雨集/專書/其他分檔刷新到 d:\2026\ys\（並鏡像到輸出區）
$ErrorActionPreference = 'Stop'
$here   = 'D:\2026\ys\tools\claims'
$cache  = Join-Path $here 'zz-full.jsonl'
$tmp    = Join-Path $here 'zz-full.jsonl.tmp'
$remote = 'gb10-spark:/home/yap/rag13j/zz-full.jsonl'
$dstDir = 'D:\2026\ys'
$dstOut = 'D:\2026\offtext'

scp $remote $tmp
if ($LASTEXITCODE -ne 0) { Write-Output 'scp-failed: keeping previous claims'; exit 1 }
if (-not (Test-Path $tmp) -or (Get-Item $tmp).Length -lt 1) { Write-Output 'empty-download: keeping previous'; exit 1 }
Move-Item -Force $tmp $cache

python (Join-Path $here 'build_review.py') $cache $dstDir
# 鏡像所有 claims*.md 到輸出區
Get-ChildItem -LiteralPath $dstDir -Filter 'claims*.md' | ForEach-Object {
    Copy-Item -LiteralPath $_.FullName -Destination (Join-Path $dstOut $_.Name) -Force
}
Write-Output ("collected -> " + $dstDir + "\claims*.md (+ mirror offtext)")
