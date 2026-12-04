#!/usr/bin/env bash
# run_embed.sh — 功耗治理的 embedding 跑批（GB10 SoC 无 sudo，改以 STOP/CONT 把 power.draw 压在 ≤100W）
# 幂等：embed_cache 用 chunk-hash 快取；中断重跑只嵌變動塊。
set -u
cd /home/yap/rag13j || exit 1
export PYTHONPATH=/home/yap/mmdeps:/home/yap/hfdeps
export PYTHONUNBUFFERED=1
PY=/home/yap/venv/bin/python
UNITS=ys-u-units.rag.json
CACHE=ys-cache.npz
OUT=ys-vecs-u.npz
LOG=embed-u.out
STOP=88; CONT=68            # 停在 88W、回到 68W 再續（留輪詢間隙的安全邊，實際 <100W）

pw(){ local v; v=$(nvidia-smi --query-gpu=power.draw --format=csv,noheader,nounits 2>/dev/null | tr -dc '0-9.'); echo "${v:-0}"; }

echo "governor start $(date +%T) pw=$(pw)W units=$UNITS"
nice -n 10 "$PY" embed_cache.py "$UNITS" "$CACHE" "$OUT" >"$LOG" 2>&1 &
PID=$!
echo "embed pid=$PID"
while kill -0 "$PID" 2>/dev/null; do
  p=$(pw)
  if [ "$p" -ge "$STOP" ]; then
    kill -STOP "$PID" 2>/dev/null; echo "$(date +%T) STOP pw=${p}W"
    while kill -0 "$PID" 2>/dev/null; do sleep 1; p2=$(pw); [ "$p2" -le "$CONT" ] && break; done
    kill -CONT "$PID" 2>/dev/null && echo "$(date +%T) CONT pw=${p2:-$p}W"
  fi
  sleep 1
done
echo "governor done $(date +%T)"; tail -3 "$LOG"
