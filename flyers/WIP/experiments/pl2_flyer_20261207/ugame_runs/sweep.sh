#!/bin/bash
# background sweep of tools/pl2_ugame.py (monotone u-calculus search), results in this folder
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
for L in 7 8 9 10 11 12; do
  python tools/pl2_ugame.py $L 13 --dim 3 --grid 4 --seed compact --out $OUT/compact_L$L > /dev/null 2>&1
  python tools/pl2_ugame.py $L 10 --dim 3 --grid 3 --seed Q --out $OUT/q_L$L > /dev/null 2>&1
  python tools/pl2_ugame.py $L 10 --dim 3 --grid 3 --seed P --out $OUT/p_L$L > /dev/null 2>&1
  echo "L=$L done $(date +%H:%M)" >> $OUT/progress.txt
done
