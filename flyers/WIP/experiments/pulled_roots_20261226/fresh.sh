# A family from nothing: designs graphs, breeds the lightest five, and builds the best of those for longer. Under an hour.
# sh fresh.sh EXE NAME MOVES CYCLE SEED JOBS [options of design.py]   (results in out/NAME_designs and out/NAME)
D=$(dirname "$0"); X=$1; N=$2; M=$3; C=$4; S=$5; J=$6; shift 6
python $D/design.py $X $M $C $D/out/${N}_designs 9 20000 1 70 --seed $S --jobs $J "$@" > $D/out/${N}_designs.log 2>&1
sh $D/round.sh $X $N $J 25000 300000 $D/out/${N}_designs/log.jsonl
