#!/usr/bin/env bash
# The usual graph search at N3.5 and at N4, each from its own best flyers of free.py, with the same time and threads. usage: breed2.sh MINUTES JOBS
cd "$(dirname "$0")"; export EXE=../../../../target/q/pf.exe
best() { python - "$1" <<'P'
import json,sys
R=[json.loads(l) for l in open(f'out/free/{sys.argv[1]}/log.jsonl')]; R=sorted((r for r in R if r['loads']),key=lambda r:r['level'])[:8]; print(' '.join(r['file'] for r in R))
P
}
nice python ../../../../tools/breed.py $EXE out/breed35 $1 $2 $(best N35) --speed 7/22 --rhythms 1010100000101010100000 --usual 11 > out/breed35.log 2>&1 &
nice python ../../../../tools/breed.py $EXE out/breed4 $1 $2 $(best N4) --speed 4/12 --usual 11 > out/breed4.log 2>&1 &
wait; tail -n 3 out/breed35.log out/breed4.log | cut -c1-300
