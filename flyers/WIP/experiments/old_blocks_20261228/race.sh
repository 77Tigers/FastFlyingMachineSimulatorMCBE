# breed.py before and after it could go on from old blocks, from nothing, side by side: race.sh MINUTES JOBS SEEDS SPEEDS  (breed_before.py: tools/breed.py of 43bc4bc9)
cd "$(dirname "$0")/../../../.."; O=flyers/WIP/experiments/old_blocks_20261228/out/race; mkdir -p $O
for seed in $3; do for s in $4; do n=${s/\//_}_$seed
  PYTHONPATH=tools python $O/../breed_before.py target/release/gc-shift.exe $O/old_$n $1 $2 --speed $s --seed $seed > $O/old_$n.txt 2>&1 &
  PYTHONPATH=tools python $O/../breed_after.py target/release/gc-shift.exe $O/new_$n $1 $2 --speed $s --seed $seed > $O/new_$n.txt 2>&1 & wait
  echo "$n old $(grep 'min left' $O/old_$n.txt | tail -1 | cut -c1-70) | new $(grep 'min left' $O/new_$n.txt | tail -1 | cut -c1-70)"
done; done
