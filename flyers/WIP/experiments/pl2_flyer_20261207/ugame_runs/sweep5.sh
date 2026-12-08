#!/bin/bash
# diagnostic sweep: how close can a design in the u-game model get? Allows 1 injected pulse
# (--free-pulses 1) or 1 injected move (--free-moves 1); abstract check only.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1; K=$2; N=$3
  timeout 3600 python tools/pl2_ugame.py $L $N --grid 3 --seed Q $K 1 --max-sol 50 --out $OUT/v5${K}_n${N}_L$L > /dev/null 2>&1
  echo "v5 $K n=$N L=$L exit $? $(date +%H:%M)" >> $OUT/progress5.txt
}
export -f job; export OUT
{ for L in 6 7 8 9 10 11 12; do echo "$L --free-pulses 9"; done
  for L in 6 7 8 9 10 11 12; do echo "$L --free-moves 9"; done; } | xargs -P 7 -n 3 bash -c 'job "$0" "$1" "$2"'
echo "sweep5 done $(date +%H:%M)" >> $OUT/progress5.txt
