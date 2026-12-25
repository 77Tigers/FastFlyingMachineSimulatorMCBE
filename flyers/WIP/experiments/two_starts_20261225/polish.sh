# polish.sh FLYER STEPS SEEDS..  : the same graph, builds on from the flyer, three at a time (cores 0 to 2)
E=../../../../gc-round4.exe; f=$1; n=$2; shift 2
for s in "$@"; do cmd //c "start /b /wait /affinity 7 $(cygpath -w $E) build --from $f --steps $n --seed $s -o ${f%.flyer}_p$s.flyer" 2>&1 | grep -o "loads \[.*\]" | sed "s/^/$s /" & done; wait
