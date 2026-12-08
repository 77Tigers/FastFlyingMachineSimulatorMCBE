#!/bin/bash
# "how close": randomised restarts at nmax 12 (grid 5) allowing ONE injected pulse; abstract-ok
# designs are one pulse short of a flyer in the u-model.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1
  timeout 5000 python tools/pl2_ugame.py $L 12 --grid 5 --seed Q --free-pulses 1 --restarts 100000 --budget 20000 --max-sol 20 --out $OUT/v9_rand1p_n12_L$L > /dev/null 2>&1
  echo "v9 rand 1 pulse n=12 L=$L exit $? $(date +%H:%M)" >> $OUT/progress9.txt
}
export -f job; export OUT
printf "%s\n" 7 8 9 10 | xargs -P 4 -n 1 bash -c 'job "$0"'
