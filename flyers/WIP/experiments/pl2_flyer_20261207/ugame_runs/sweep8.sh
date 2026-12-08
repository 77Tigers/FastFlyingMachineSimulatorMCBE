#!/bin/bash
# randomised restarts (random branch block and order, 20000 nodes each) at nmax 14 on a 5x5
# grid, seed Q, all v7 power options: samples designs too big for the exhaustive sweeps.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1
  timeout 6000 python tools/pl2_ugame.py $L 14 --grid 5 --seed Q --restarts 100000 --budget 20000 --max-sol 100 --out $OUT/v8_rand_n14_L$L > /dev/null 2>&1
  echo "v8 rand n=14 L=$L exit $? $(date +%H:%M)" >> $OUT/progress8.txt
}
export -f job; export OUT
printf "%s\n" 6 7 8 9 10 11 12 | xargs -P 7 -n 1 bash -c 'job "$0"'
