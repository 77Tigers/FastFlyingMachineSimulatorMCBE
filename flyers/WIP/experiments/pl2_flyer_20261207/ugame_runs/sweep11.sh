#!/bin/bash
# compact core {A, g2} + {g, Q} seeded, ONE injected pulse allowed, nmax 10 (grid 4), all power
# options: can the core's other source chain be supplied from inside within 10 blocks?
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1
  timeout 4000 python tools/pl2_ugame.py $L 10 --seed compact --grid 4 --free-pulses 1 --max-sol 20 --out $OUT/v11_compact_1p_n10_L$L > /dev/null 2>&1
  echo "v11 compact 1 pulse n=10 L=$L exit $? $(date +%H:%M)" >> $OUT/progress11.txt
}
export -f job; export OUT
printf "%s\n" 6 7 8 9 10 11 12 | xargs -P 7 -n 1 bash -c 'job "$0"'
