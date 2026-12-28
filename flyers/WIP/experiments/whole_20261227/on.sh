# on.sh STEPS SEEDS NAME..: go on from flyers of ours that are close (out/NAME.flyer), one line each in out/on.log
cd "$(dirname "$0")"; st=$1; n=$2; shift 2
for s in $(seq 1 $n); do for f in "$@"; do echo "$f steps $st seed $s $(SHIFT=20 ../../../../target/release/gc-lab15.exe build --from out/$f.flyer --steps $st --seed $s -o out/on_${f}_${st}_$s.flyer)" >> out/on.log; done; done
