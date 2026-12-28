# A search inside each of the best kinds of backs of a log of kinds.py, one after the other: islands.sh LOG SPEED MINUTES JOBS HOW_MANY [SKIP]
cd "$(dirname "$0")/../../../.."; W=flyers/WIP/experiments/weird_20261228; O=$W/out/islands_${2/\//_}; mkdir -p $O; E=$PWD/target/release/gc-bend.exe
python - "$1" $O $5 ${6:-0} <<'P'
import collections, json, sys; sys.path[:0] = ['tools', 'flyers/WIP/experiments/weird_20261228']; import classes, graphs, next_step
log, out, many, skip = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]); found = collections.defaultdict(list)
for r in graphs.rows_of(log):
    if r.get('loads'): found[classes.way(*graphs.parse(r['text']))].append((next_step.level(r['loads']), r))
with open(out + '/list.txt', 'w') as names:
    for i, (way, rows) in enumerate(sorted(found.items(), key=lambda x: min(l for l, _ in x[1]))[skip:skip + many], skip):
        names.write(f'{i}\t{way}\n'); open(f'{out}/start_{i}.jsonl', 'w').write(''.join(json.dumps({**r, 'flyer': None}) + '\n' for _, r in rows))
P
while IFS=$'\t' read -r i way; do python $W/one_way.py "$way" $E $O/$i $3 $4 $O/start_$i.jsonl --speed $2 > $O/$i.txt 2>&1 < /dev/null; echo "$way: $(grep ' left: ' $O/$i.txt | tail -1 | cut -c1-170)"; done < $O/list.txt
