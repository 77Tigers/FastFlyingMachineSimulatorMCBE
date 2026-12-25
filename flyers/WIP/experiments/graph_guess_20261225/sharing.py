"""Does sharing the reach make flyers heavier? sharing.py LOG..   (logs of ladder.py and profiles.py). For every number of steps and every biggest reach: builds, the weight of the loop above 14 per segment and of the others."""
import sys, json, collections, numpy as np
T = collections.defaultdict(list)
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l); q = r['reach']
        if not q: continue
        L = {s for s, _, _ in q}; m = max(abs(x) for *_, x in q); T[len(L), r.get('rung', '-'), int(m)].append((sum(r['loads'][s] - 14 for s in L), sum(max(0, x - 14) for x in r['loads']), max(r['loads'][s] for s in L), r))
for k, v in sorted(T.items(), key=str): print('loop', k[0], 'rung', k[1], 'reach', k[2], '| n', len(v), 'loop above', round(np.mean([x[0] for x in v]), 1), 'best', min(x[0] for x in v), '| too many', round(np.mean([x[1] for x in v]), 1), 'best', min(x[1] for x in v), '| heaviest of loop', round(np.mean([x[2] for x in v]), 1))
