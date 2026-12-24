#!/usr/bin/env bash
# E26c (24E §6): judge service per chunk size on the laptop GPU (E16 opt, E13g WEB inputs from the 320-row B0 trace),
# the GEX45 projection, and per-parent queue tables at depths 160, 224 and 320 (FIFO fan-out and serial).
set -euo pipefail
cd "$(dirname "$0")/../python"
PY="$HOME/venvs/se/bin/python -B"; S=$HOME/se-runs/e26/svc; mkdir -p $S/bench
nvidia-smi --query-gpu=name,clocks.sm,temperature.gpu --format=csv,noheader | tee $S/gpu.txt
for c in c160a c160b c32 c64 c96; do
  [ -s $S/bench/bench-$c.json ] || $PY e16.py bench $S/chunks/$c.jsonl $S/bench/bench-$c.json 20 980 3 "vec+pad=len8+b=160+compile" 2>&1 | grep -v -i warn | tail -1
done
$PY e26_service.py project $S/bench $S/service.json
$PY e26_service.py validate $S/web320.jsonl 100 2>&1 | grep -v -i warn | tail -1 | tee $S/validate.json   # whole (b=160) vs two children; b=32 control
for d in 160 224 320; do
  $PY e26_queue.py table $S/service.json ../runs/phase20-e20/run/seq-capped.jsonl $S/parent-$d.json $d 24 4
done
