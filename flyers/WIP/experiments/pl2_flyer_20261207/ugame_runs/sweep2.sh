#!/bin/bash
# v2 sweep of tools/pl2_ugame.py (u-calculus + observer shuttle visits + glazed relays),
# 12 jobs in parallel, 2.5 h cap each; results in v2_<seed>_L<L>/ in this folder.
cd "$(dirname "$0")/../../../../.."
OUT=flyers/WIP/experiments/pl2_flyer_20261207/ugame_runs
job() {
  L=$1; S=$2
  case $S in compact) N=12; G=4;; *) N=10; G=3;; esac
  timeout 9000 python tools/pl2_ugame.py $L $N --dim 3 --grid $G --seed $S --out $OUT/v2_${S}_L$L > /dev/null 2>&1
  echo "v2 $S L=$L exit $? $(date +%H:%M)" >> $OUT/progress2.txt
}
export -f job; export OUT
for L in 7 8 9 10 11 12; do for S in compact Q P; do echo "$L $S"; done; done | xargs -P 12 -n 2 bash -c 'job "$0" "$1"'
