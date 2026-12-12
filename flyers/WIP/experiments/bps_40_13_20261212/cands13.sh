#!/bin/bash
# all 13 candidate runs (two parallel batches, each run < 5 s) and the coverage report: bash cands13.sh NA PAT
NA=$1; P=$2
for b in "0 1 2 3" "4 5 6 7" "8 9 10 11" "12"; do for i in $b; do timeout 6 python route13.py cand $NA $P $i > /dev/null & done; wait; done
python cover13.py $NA $P
