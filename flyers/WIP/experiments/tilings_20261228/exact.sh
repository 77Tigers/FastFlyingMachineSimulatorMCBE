#!/bin/bash
# The lowest PL per number of pulls, by trying everything (`graph-construct tile`): exact.sh WORD "PLS" SECONDS JOBS [OPTIONS..]. Per PL all numbers of own blocks that fit.
cd "$(dirname "$0")"; m=$(tr -d 0 <<< "$1" | wc -c); m=$((m - 1)); c=${#1}; exe=../../../../target/release/${EXE:-gc-tile.exe}; name="${m}_$c$(echo "${*:5}" | tr -d ' -')"
for pl in $2; do for b in $(seq 2 $((pl - m))); do
  timeout "$3" $exe tile "$1" --blocks "$b" --pl "$pl" --jobs "$4" "${@:5}" 2> "out/err_$name" | tee -a "out/tiles_$name.jsonl" | grep -o '"pl":[0-9]*,"pulls":[0-9]*' | tr '\n' ' ' > "out/found_$name"
  echo "$1 ${*:5} PL$pl, $b own blocks: $(tail -1 "out/err_$name") | $(cat "out/found_$name")"
done; done
