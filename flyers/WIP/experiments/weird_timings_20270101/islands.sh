#!/usr/bin/env bash
# A search inside each of the lightest kinds of backs that kinds.py built, two at a time: islands.sh KINDS_OUT M/C MINUTES JOBS FIRST LAST
cd "$(dirname "$0")/../../../.."; O=$1/islands; mkdir -p $O; E=$PWD/target/q/pf.exe
python - $1 $O $5 $6 <<'P'
import collections, json, os, sys; sys.path[:0] = ['tools', 'flyers/WIP/experiments/weird_20261228']; import classes, graphs, next_step
src, out, first, last = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); found = collections.defaultdict(list)
for d, _, files in os.walk(src):
    for r in graphs.rows_of(d + '/log.jsonl') if 'log.jsonl' in files and 'islands' not in d else ():
        if r.get('loads'): found[classes.way(*graphs.parse(r['text']))].append((next_step.level(r['loads']), r))
with open(f'{out}/list_{first}.txt', 'w', newline='\n') as names:
    for i, (way, rows) in enumerate(sorted(found.items(), key=lambda x: min(l for l, _ in x[1]))[first:last], first):
        names.write(f'{i}\t{way}\n'); open(f'{out}/start_{i}.jsonl', 'w').write(''.join(json.dumps({**r, 'flyer': None}) + '\n' for _, r in rows))
P
while IFS=$'\t' read -r i way; do nice python flyers/WIP/experiments/weird_20261228/one_way.py "$way" $E $O/$i $3 $4 $O/start_$i.jsonl --speed $2 --usual 10 > $O/$i.txt 2>&1 < /dev/null; echo "$way: $(grep ' left: ' $O/$i.txt | tail -1 | cut -c1-170)"; done < $O/list_$5.txt
