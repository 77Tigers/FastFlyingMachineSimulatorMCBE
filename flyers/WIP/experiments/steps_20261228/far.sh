# (used STEP=BOX, a switch that the builder no longer has) far.sh STEPS SEEDS BOX.. : ladders with boxes of so many segments, next to the usual builder (0)
X=../../../../target/release/graph-construct.exe; steps=$1; seeds=$2; shift 2
for a in "2 0" "2 1" "3 0" "3 1" "4 0" "4 1"; do for box in $@; do n=$((box * 4 + 2)); [ $box = 0 ] && n=12; [ $n -lt 9 ] && n=9
python ladder.py $a $n > out/l$box.t; if [ $box = 0 ]; then unset STEP; else export STEP=$box; fi
echo "$a box $box: $(timeout 60 $X build --timing out/l$box.t --steps $steps --seeds $seeds | tail -1)"; done; done
