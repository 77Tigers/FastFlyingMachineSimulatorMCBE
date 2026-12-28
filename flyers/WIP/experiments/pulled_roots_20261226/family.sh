# A family from nothing for one speed: designs of all sizes, a cup of the designs, a round of breeding and long builds. About 65 minutes.
# sh family.sh EXE NAME MOVES CYCLE SEED JOBS SIZES TAILS FAR   (results in out/NAME*)
D=$(dirname "$0"); X=$1; N=$2; O=$D/out
python $D/design.py $X $3 $4 $O/${N}_designs 3 6000 1 0 --seed $5 --sizes $7 --tails $8 --far $9 > $O/${N}_designs.log 2>&1
python $D/cup.py $X $O/${N}_first 12 $6 6000 90 $O/${N}_designs/designs.jsonl > $O/${N}_first.log 2>&1
sh $D/round.sh $X $N $6 25000 250000 $O/${N}_first/log.jsonl
