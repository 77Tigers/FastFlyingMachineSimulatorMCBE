# All of "why don't big changes help?": sizes times heats (one budget), then budgets, then frozen. grid.sh GRAPH FOLDER STARTS STEPS AFTER SIZES..
g=$1; f=$2; s=$3; b=$4; a=$5; shift 5; c=""
for k in "$@"; do for h in 0 0.05 0.1 0.2 0.4; do c="$c $k,$h,$a,all"; done; done
python again.py $g $f $s $b 2 $c
