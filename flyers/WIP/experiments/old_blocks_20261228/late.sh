# Both go on from the same light flyers: late.sh MINUTES JOBS "SEEDS" "SPEEDS"  (light.py makes out/light_*)
cd "$(dirname "$0")/../../../.."; O=flyers/WIP/experiments/old_blocks_20261228/out; mkdir -p $O/late
for seed in $3; do for s in $4; do n=${s/\//_}
  for w in before after; do rm -rf $O/late/${w}_${n}_$seed; cp -r $O/light_$n $O/late/${w}_${n}_$seed; PYTHONPATH=tools python $O/breed_$w.py target/release/gc-shift.exe $O/late/${w}_${n}_$seed $1 $2 --speed $s --seed $seed > $O/late/${w}_${n}_$seed.txt 2>&1 & done; wait
  echo "$n $seed $(grep 'best level' $O/late/after_${n}_$seed.txt) | before $(grep 'min left' $O/late/before_${n}_$seed.txt | tail -1 | cut -c1-60) | after $(grep 'min left' $O/late/after_${n}_$seed.txt | tail -1 | cut -c1-60)"
done; done
