#!/bin/bash
# v3 sweep of tools/pl2_ugame.py: v2 + slime relays + multi-glue + root symmetry reduction.
# (v3 rediscovers bank/pl3/compact_slime at --pl 3, L = 6, 20/20 real sim: pipeline check.)
# Jobs: seeds Q, P at nmax 10 and 11 (grid 3), compact at nmax 12 (grid 4), L = 6..12.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1; S=$2; N=$3
  G=3; [ $S = compact ] && G=4
  timeout 10800 python tools/pl2_ugame.py $L $N --dim 3 --grid $G --seed $S --out $OUT/v3_${S}_n${N}_L$L > /dev/null 2>&1
  echo "v3 $S n=$N L=$L exit $? $(date +%H:%M)" >> $OUT/progress3.txt
}
export -f job; export OUT
{ for L in 6 7 8 9 10 11 12; do echo "$L Q 10"; echo "$L P 10"; done
  for L in 6 7 8 9 10 11 12; do echo "$L compact 12"; echo "$L Q 11"; done; } | xargs -P 15 -n 3 bash -c 'job "$0" "$1" "$2"'
