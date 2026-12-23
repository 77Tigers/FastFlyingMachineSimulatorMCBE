#!/usr/bin/env bash
# Explorer runs, one after the other: hunt.sh EXE OUT SECONDS "FLYER SEED [OPTION..]"...
exe=$1 out=$2 seconds=$3; shift 3
for run in "$@"; do
  read -r file seed options <<< "$run"
  name=$(basename "$file" .flyer)_s$seed${options// /}
  # shellcheck disable=SC2086
  "$exe" explore "$file" "$seconds" "$seed" "$out/$name.flyer" $options > "$out/$name.log" 2>&1
  echo "$name: $(grep -v ' s: ' "$out/$name.log" | tail -1 | cut -c1-160)" >> "$out/all.txt"
done
