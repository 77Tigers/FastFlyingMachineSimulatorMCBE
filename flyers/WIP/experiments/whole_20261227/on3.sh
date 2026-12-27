# on3.sh STEPS SHIFT SEED NAME..: long builds of out/NAME.t with the usual 8 builders (gc-lab15), a line each in out/${LOG:-on3}.log
cd "$(dirname "$0")"; st=$1; sh=$2; s=$3; shift 3
for f in "$@"; do echo "$f steps $st shift $sh seed $s $(SHIFT=$sh ../../../../target/release/gc-lab15.exe build --timing out/$f.t --steps $st --seed $s -o out/${f}_${st}_$s.flyer)" >> out/${LOG:-on3}.log; done
