#!/bin/bash
# v7 = v6 with all power options (smooth-stone relays, rod facing a relay, same-row observers, rod visits)
# plain (non-symmetric) search on a 5x5 row grid (v3 used 3x3), seed Q in the centre, nmax 9,
# with same-row observers and the stuck-block lower bound; L = 6..12.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1
  timeout 5400 python tools/pl2_ugame.py $L 9 --grid 5 --seed Q --out $OUT/v7_g5_n9_L$L > /dev/null 2>&1
  echo "v7 g5 n=9 L=$L exit $? $(date +%H:%M)" >> $OUT/progress7.txt
}
export -f job; export OUT
printf "%s\n" 6 7 8 9 10 11 12 | xargs -P 7 -n 1 bash -c 'job "$0"'
echo "sweep7 done $(date +%H:%M)" >> $OUT/progress7.txt
