# floors.sh LOG OPTIONS E..: for every E lower limits until there is none
log=$1; shift; opt=$1; shift
for e in "$@"; do for l in 16 15 14 13 12 11 10 9 8; do r=$(python floor.py $e --limit $l --time 50 $opt); echo "$r" >> $log; case "$r" in *none*|*"?"*) case "$r" in *none*) break;; esac;; esac; done; done; echo end >> $log
