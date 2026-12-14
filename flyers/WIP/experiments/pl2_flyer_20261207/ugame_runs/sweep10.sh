#!/bin/bash
# 2-fold symmetric designs (180 degree rotation about row (0,0)), radius 2, quotient nmax 8,
# all v7 power options; Q seeded at every quotient row; L = 6..12.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1; SR=$2
  timeout 1500 python tools/pl2_ugame.py $L 8 --sym 2 --radius 2 --seed Q --seed-row $SR --out $OUT/v10_s2_r2_n8/L${L}_q${SR/,/_} > /dev/null 2>&1
  echo "v10 sym=2 n=8 L=$L row=$SR exit $? $(date +%H:%M)" >> $OUT/progress10.txt
}
export -f job; export OUT
for L in 6 7 8 9 10 11 12; do for y in 0 1 2; do for z in -2 -1 0 1 2; do
  if [ $y -gt 0 ] || [ $z -ge 0 ]; then echo "$L $y,$z"; fi; done; done; done | xargs -P 9 -n 2 bash -c 'job "$0" "$1"'
echo "sweep10 done $(date +%H:%M)" >> $OUT/progress10.txt
