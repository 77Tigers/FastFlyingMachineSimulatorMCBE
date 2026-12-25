"""What the loop of pushes weighs by itself, more than 14 per segment, per family: the lightest build in which everybody else is at 15 or less. (A front can be made light; the loop is what PL14 fails on.)"""
import glob, json, os, hunt, bank, feats as F
from family import family, loops, show
best = {}; count = {}
def put(w, a, l, name):
    L = loops(w, a) or [range(len(w))]; k = family(w, a); inside = {x for y in L for x in y}; rest = [l[x] for x in range(len(w)) if x not in inside]; count[k] = count.get(k, 0) + 1
    if max(rest, default=0) > 15: return
    t = max(sum(l[x] - 14 for x in y) for y in L), sum(max(0, x - 14) for x in l), len(l), name, [int(l[x]) for y in L for x in y], [int(x) for x in rest]; best[k] = min(best.get(k, t), t)
for f in glob.glob(hunt.root + '/flyers/bank/pl1[56]/*.flyer'):
    w, a, l = bank.graph(f)
    if l and all(x in F.NAMES for x in w) and all(s < len(w) for _, _, s, _ in a): put(w, a, l, 'BANK ' + os.path.basename(f)[:-6])
for g in glob.glob(hunt.here + '/out/*/log.jsonl'):
    for x in open(g):
        r = json.loads(x)
        if r.get('loads'): put(r['words'], [tuple(y) for y in r['arrows']], r['loads'], os.path.basename(os.path.dirname(g)))
for k, t in sorted(best.items(), key=lambda x: x[1])[:16]: print('loop', t[0], 'too heavy,', t[1], 'above 14 |', t[2], t[3], 'loop', t[4], 'rest', t[5], f'({count[k]} builds)', show(k))
