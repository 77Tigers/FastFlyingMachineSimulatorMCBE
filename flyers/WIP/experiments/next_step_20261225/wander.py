"""Which segments are soft? wander.py FINISHED.jsonl..
Soft things wander, stiff ones stay: how far does each segment go from round 3 to the end, against the middle of the flyer? And do partners go together? By place in the graph: on a loop, or on a chain with a free end, and how far from the loops."""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *
rows = [r for p in sys.argv[1:] for r in t.graphs.rows_of(p) if r['flies']]; every = collections.defaultdict(list)
for text in dict.fromkeys(r['text'] for r in rows):
    own = [r for r in rows if r['text'] == text]; near = collections.defaultdict(set); n = len(own[0]['last']['loads'])
    for v, _, s in t.graphs.parse(text)[1]: near[v].add(s); near[s].add(v)
    # What is left when ends are taken off again and again is on loops, or between two of them.
    core = set(range(n))
    while (ends := {s for s in core if len(near[s] & core) < 2}): core -= ends
    far = {s: 0 for s in core}; todo = list(core)
    for s in todo:
        for q in near[s]:
            if q not in far: far[q] = far[s] + 1; todo.append(q)
    D = []
    for r in own:
        a, b = (t.Flyer(dict(r[k], text=text)).middle for k in ('early', 'last')); d = b - a; D.append(d - np.median(d, 0))
    D = np.array(D); go = np.sqrt((D ** 2).mean(0)); side, along = np.hypot(go[:, 0], go[:, 1]), go[:, 2]
    print(f'{own[0]["moves"]} in a row, {len(own)} flyers'); word = text.split()[1]
    for s in sorted(range(n), key=lambda s: (far.get(s, 99), -len(near[s]))):
        kind = f'loops, {len(near[s])} partners' if far.get(s, 99) == 0 else f'chain, {far.get(s)} from the loops' + (', free end' if len(near[s]) == 1 else ''); every[kind].append((side[s], along[s])); print(f'   {s:2d} {kind:40} wanders {side[s]:.2f} sideways, {along[s]:.2f} along')
    together = {}
    for a, b in {frozenset((v, s)) for v, _, s in t.graphs.parse(text)[1]}:
        u, w = D[:, a, :], D[:, b, :]; c = (u * w).sum() / np.sqrt((u ** 2).sum() * (w ** 2).sum()); together.setdefault('both on loops' if a in core and b in core else 'chain', []).append(c)
    print('   partners go together:', {k: round(float(np.mean(v)), 2) for k, v in together.items()})
