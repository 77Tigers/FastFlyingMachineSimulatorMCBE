# copies.py (only flyers of equal copies) against breed.py, from nothing, at the same time: race_twins.sh "SPEEDS" MINUTES JOBS "SEEDS" COPIES
cd "$(dirname "$0")/../../../.."; W=flyers/WIP/experiments/weird_20261228; O=$W/out/race_twins; mkdir -p $O; E=$PWD/target/release/graph-construct.exe
for s in $1; do for k in $4; do
  n=${s/\//_}_$k; python tools/breed.py $E $O/breed_$n $2 $3 --speed $s --seed $k > $O/breed_$n.txt 2>&1 & python $W/copies.py $E $O/copies_$n $2 $3 --copies $5 --speed $s --seed $k > $O/copies_$n.txt 2>&1; wait
  for w in breed copies; do echo "$s seed $k $w: $(grep ' left: ' $O/${w}_$n.txt | tail -1 | cut -c1-170)"; done; done; done
