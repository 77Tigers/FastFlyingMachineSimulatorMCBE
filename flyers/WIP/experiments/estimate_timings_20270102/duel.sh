# bash duel.sh MINUTES SEED SPEED..   the old and the new search from nothing at the same time, six jobs on six threads each (start it in one box); which half of the threads changes
M=$1 S=$2; shift 2; a=${FIRST:-0} b=$((6-a))
for v in "$@"; do n=${v/\//_}
python on_cores.py $a 6 python -u out/oldtools/breed.py out/old.exe out/duel_old_${n}_$S $M 6 --speed $v --usual 12 --seed $S > out/duel_old_${n}_$S.txt 2>&1 &
python on_cores.py $b 6 python -u out/tools4/breed.py out/s2.exe out/duel_new_${n}_$S $M 6 --speed $v --usual 12 --seed $S > out/duel_new_${n}_$S.txt 2>&1 &
wait; t=$a; a=$b; b=$t; done
