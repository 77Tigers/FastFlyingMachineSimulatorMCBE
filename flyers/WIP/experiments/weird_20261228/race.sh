# Two versions of tools/ against each other, breed.py from nothing, at the same time on the same computer: race.sh OLD_CHECKOUT NEW_CHECKOUT OUT EXE "SPEEDS" MINUTES JOBS "SEEDS"
A=$1; B=$2; O=$3; E=$4; mkdir -p $O
for k in $8; do for s in $5; do
  n=${s/\//_}_$k; python $B/tools/breed.py $E $O/new_$n $6 $7 --speed $s --seed $k > $O/new_$n.txt 2>&1 & python $A/tools/breed.py $E $O/old_$n $6 $7 --speed $s --seed $k > $O/old_$n.txt 2>&1; wait
  for w in old new; do echo "$s seed $k $w: $(grep ' left: ' $O/${w}_$n.txt | tail -1 | cut -c1-170)"; done; done; done
