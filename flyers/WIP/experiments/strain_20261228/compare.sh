# breed.py before and after it chose by burden, side by side: compare.sh MINUTES SEED SPEED..   -> out/race  (breed_old.py: git show 12c8fe0e:tools/breed.py; it needs PYTHONPATH=tools)
cd "$(dirname "$0")/../../../.."; m=$1; seed=$2; shift 2; O=flyers/WIP/experiments/strain_20261228/out/race; mkdir -p $O
for s in "$@"; do n=${s/\//_}_$seed
  PYTHONPATH=tools python flyers/WIP/experiments/strain_20261228/out/breed_old.py target/release/graph-construct.exe $O/old_$n $m 7 --speed $s --seed $seed > $O/old_$n.txt 2>&1 &
  python tools/breed.py target/release/graph-construct.exe $O/new_$n $m 7 --speed $s --seed $seed > $O/new_$n.txt 2>&1; wait
done; echo done
