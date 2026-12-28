# seeds.sh NAME STEPS FIRST LAST: plain builds of out/NAME.t with the usual builder, one line each in out/NAME.log, sorted output by blocks above the lowest PL
cd "$(dirname "$0")"
for s in $(seq $3 $4); do echo "steps $2 seed $s $(../../../../target/release/graph-construct.exe build --timing out/$1.t --steps $2 --seed $s -o out/$1_$2_$s.flyer)" >> out/$1.log; done
