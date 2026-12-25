# the climb with the guess against the blind one, from the same flyers, the same time: bench.sh SECONDS START..
s=$1; shift; i=0
for f in "$@"; do i=$((i+1)); for look in 60 1; do echo "start $i look $look"; SUM=1 GROW=.1 python -u gclimb.py out/bench/${B:-a}${i}_$look $s 20000 1 $look $(ls out/bench/${B:-a}${i}_$look/state.json >/dev/null 2>&1 || echo $f) | tail -3 | cut -c1-200; done; done
