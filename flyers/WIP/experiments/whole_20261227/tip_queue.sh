# tip_queue.sh PL HOT SECONDS NUMBER: the exact solver on the fronts of the lightest different places of out/tips.jsonl, two at a time -> out/tip_queue.log
cd "$(dirname "$0")"
python - $4 <<'P' | xargs -P 2 -I{} sh -c "python tip_exact.py {} $2 $1 $3 | tr '\n' ' ' | cut -c1-420 >> out/tip_queue.log; echo >> out/tip_queue.log"
import json, sys
rows = [json.loads(l) for l in open('out/tips.jsonl')]; key = lambda r: (max(r['front']), sum(max(0, x - 5) for x in r['front'])); seen = []
for r in sorted((r for r in rows if r['loads'] and r.get('seed') != 3 and 'file' in r), key=key):
    if (r['turn'], r['at']) not in seen: seen.append((r['turn'], r['at'])); print(r['file'])
    if len(seen) == int(sys.argv[1]): break
P
