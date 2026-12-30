#!/bin/bash
# Does everything fly that a builder makes? broken.sh PROGRAM STEPS SEEDS JOBS: the graphs of pick.py, prints what does not, and how many there were.
cd "$(dirname "$0")/../../../.."; O=flyers/WIP/experiments/builder_tricks_20261230/out
one(){ said=$(timeout 110 target/release/$1.exe build --timing $3 --steps $2 --builders 1 --seed $4 -o ${3%.t}_$1_$4.flyer 2>&1 | head -3 | cut -c1-260); case "$said" in *"flies (0 problems)"*) echo good;; "") echo late;; *) echo "BAD $3 seed $4: $said";; esac; }
export -f one; for s in $(seq 1 $3); do for t in $O/*[0-9].t; do echo $1 $2 $t $s; done; done | xargs -P $4 -L 1 bash -c 'one "$@"' _ | sort | uniq -c
