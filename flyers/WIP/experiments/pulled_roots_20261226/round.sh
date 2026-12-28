# One round for one speed: breeds from the graphs of the lightest flyers of LOG.. for 26 minutes, then builds the best graphs for longer.
# sh round.sh EXE NAME JOBS STEPS LONG_STEPS LOG..   (results in out/NAME)
D=$(dirname "$0"); X=$1; N=$2; J=$3; S=$4; L=$5; shift 5
python $D/breed.py $X $D/out/$N 26 $S $J "$@" > $D/out/$N.log 2>&1; python $D/finish.py $X $D/out/$N/log.jsonl 24 $L 3 8 $J > $D/out/$N.long.log 2>&1
echo "== $N"; head -3 $D/out/$N.log | cut -c1-120; cut -c1-200 $D/out/$N.long.log; $X close $D/out/$N/long/*.flyer 2>/dev/null | head -3 | cut -c1-240
