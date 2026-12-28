"""The best of a log of share.py: top.py OUT [N]"""
import json, sys
o = lambda r: sum(max(0, x - 14) for x in r['loads']); seen = set(); n = int((sys.argv[2:] or [8])[0])
for r in sorted(map(json.loads, open(sys.argv[1] + '/log.jsonl')), key=lambda r: (o(r), sum(r['loads']))):
    k = tuple(sorted(r['loads'])), tuple(sorted(x[2] for x in r['reach']))
    if k in seen: continue
    seen.add(k); L = {s for x in r['reach'] for s in x[:2]}; print(o(r), r['loads'], sum(r['loads']), 'loop', [r['loads'][i] for i in L], sum(r['loads'][i] for i in L), sorted(x[2] for x in r['reach']), r.get('how', ''), r['file'].split('/')[-1])
    if len(seen) == n: break
