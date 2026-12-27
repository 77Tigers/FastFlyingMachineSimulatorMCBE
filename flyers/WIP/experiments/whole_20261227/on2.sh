# on2.sh TIMING STEPS SEEDS NAME..: like on.sh, but with the timing out/TIMING.t, whose `extra` lines keep the chain light
cd "$(dirname "$0")"; t=$1; st=$2; n=$3; shift 3
for s in $(seq 1 $n); do for f in "$@"; do echo "$f timing $t steps $st seed $s $(SHIFT=20 ../../../../target/release/gc-lab15.exe build --timing out/$t.t --from out/$f.flyer --steps $st --seed $s -o out/ex_${f}_${st}_$s.flyer)" >> out/on2.log; done; done
