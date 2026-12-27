# many.sh NAME STEPS SHIFT FIRST LAST: builds of out/NAME.t, one line each in out/NAME.log
cd "$(dirname "$0")"
for s in $(seq $4 $5); do echo "steps $2 shift $3 seed $s $(SHIFT=$3 ../../../../target/release/gc-lab15.exe build --timing out/$1.t --steps $2 --seed $s -o out/$1_$2_$3_$s.flyer)" >> out/$1.log; done
