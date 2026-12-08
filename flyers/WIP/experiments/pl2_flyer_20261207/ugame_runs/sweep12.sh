#!/bin/bash
# infinite crystals: rows (y mod P, z), P = 3, 4, z in 0..2; one period cell holds nmax 8 blocks;
# abstract check only (a periodic machine cannot be simulated). If crystals exist, finite PL2
# flyers reduce to capping them; if not, the obstruction is not a boundary effect.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1; P=$2
  timeout 4000 python tools/pl2_ugame.py $L 8 --torus $P --grid 3 --seed Q --max-sol 20 --out $OUT/v12_torus${P}_n8_L$L > /dev/null 2>&1
  echo "v12 torus=$P n=8 L=$L exit $? $(date +%H:%M)" >> $OUT/progress12.txt
}
export -f job; export OUT
for P in 3 4; do for L in 6 7 8 9 10 11 12; do echo "$L $P"; done; done | xargs -P 8 -n 2 bash -c 'job "$0" "$1"'
