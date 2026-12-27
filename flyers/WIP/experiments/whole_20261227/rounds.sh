# rounds.sh MOVES/CYCLE NAME ROUNDS CLIMB_SECONDS FIRST_STEPS LOG..: graphs by estimate and strain from the best graphs built so far (LOG..), all built short, knock-out; what was built counts in the next round. out/NAME_R*/
cd "$(dirname "$0")"; sp=$1; name=$2; rounds=$3; sec=$4; st=$5; shift 5; logs="$*"
for r in $(seq 1 $rounds); do d=out/${name}_$r; mkdir -p $d
python - $d $sp $logs <<'P'
import sys; from thin import graphs; from evolve import then
best = {}
cycle = int(sys.argv[2].split('/')[1])
for f in sys.argv[3:]:
    for r in graphs.rows_of(f):
        if r['loads'] and r['steps'] <= 10000 and len(r['text'].split()[1]) == cycle and (r['text'] not in best or then(r['loads']) < best[r['text']]): best[r['text']] = then(r['loads'])
for k, T in enumerate(sorted(best, key=best.get)[:16]): open(f'{sys.argv[1]}/start{k}.t', 'w').write(T)
P
for s in $(seq 1 14); do PULL=.35 python est_climb.py $sp $sec $r$s $d/g $(python -c "print([.2,.4,.7,1.2][$s%4])") $d/start*.t >> $d/climb.log 2>&1 & done; wait
python thin_build.py 10000 1 14 $d/build.jsonl $d/g_*.t > $d/build.log 2>&1; logs="$logs $d/build.jsonl"
python -u knockout.py $d/knock 24 60000 14 0.2 $d/build.jsonl > $d/knock.log 2>&1; echo "round $r done: $(grep -h '^    ' $d/knock.log | sort | head -1)" >> out/$name.log; done; echo done >> out/$name.log
