# valid.sh STEPS SEEDS : PL, and how many problems besides the ends that something outside has to move (should be 0): short builds of the pieces of ladder.py, 9 and 13 segments
st=$1; se=$2; X=../../../../target/release/graph-construct.exe
for a in "2 0 1" "2 1 2" "3 0 1" "3 1 2" "4 0 1" "4 1 2"; do set -- $a $st $se; for n in 9 13; do python ladder.py $1 $2 $n > out/v.t
for seed in $(seq 1 ${5}); do $X build --timing out/v.t --steps ${4} --seed $seed 2>&1 | grep -m1 "built\|panicked" | sed -E "s/, loads.*\(([0-9]+) problems.*/ \1/;s/built: //"; done | awk -v e=$3 '{n[$1" "$2" and "($3-e)" problems"]++} END {for (k in n) printf "%s x %d; ", k, n[k]}'; echo " <- N$1, $2 pulls, $n segments"; done; done
