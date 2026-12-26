# One round for one speed: breeds from the lightest flyers of FOLDER.. for 26 minutes, then builds the best graphs for longer.
# sh round.sh EXE NAME JOBS STEPS LONG_STEPS FOLDER..   (results in out/NAME)
D=$(dirname "$0"); X=$1; N=$2; J=$3; S=$4; L=$5; shift 5
B=$(for f in "$@"; do ls $f/*.flyer; done | xargs $X close | sort -V | head -5 | awk '{print $NF}')
python $D/breed.py $X $D/out/$N 26 $S $J $B > $D/out/$N.log 2>&1; python $D/finish.py $X $D/out/$N/log.jsonl 24 $L 3 8 $J > $D/out/$N.long.log 2>&1
echo "== $N"; head -3 $D/out/$N.log | cut -c1-120; cut -c1-200 $D/out/$N.long.log; $X close $D/out/$N/long/*.flyer 2>/dev/null | head -3 | cut -c1-240
