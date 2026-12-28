"""Do the partners of a hub stand round it in the order in which they are connected with each other? order_round.py FINISHED.jsonl..  Compared with inside.py."""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *
def in_order(r, h, loop):
    """How many neighbours in the loop are also neighbours round the hub, of all."""
    c = collections.defaultdict(list)
    for v, s, y, z, x in r['pistons']:
        if h in (v, s): c[v + s - h].append((y, z)); c[h].append((y, z))
    ring_ = [p for p in loop if p in c]; m = {k: np.mean(p, 0) - np.mean(c[h], 0) for k, p in c.items()}; a = sorted(ring_, key=lambda p: np.arctan2(m[p][1], m[p][0])); n = len(a)
    sides = {frozenset((a[k], a[(k + 1) % n])) for k in range(n)}; return sum(frozenset((loop[k], loop[(k + 1) % len(loop)])) in sides for k in range(len(loop))) / len(loop)
for path in sys.argv[1:]:
    rows = [r for r in t.graphs.rows_of(path) if r['flies']]
    for text in dict.fromkeys(r['text'] for r in rows):
        own = [r for r in rows if r['text'] == text]; y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early')); rest = y - np.polyval(np.polyfit(W, y, 1), W)
        for h, p in wheels(text):
            q, a = np.array([in_order(r['early'], h, p) for r in own]), np.array([around(r['early'], h, p) > 0 for r in own]); print(os.path.basename(path), own[0]['moves'], f'in a row, hub {h}: with the end {np.corrcoef(q, y)[0, 1]:+.2f}, beside the weight {np.corrcoef(q, rest)[0, 1]:+.2f} (luck {len(y) ** -.5:.2f}) |', ' | '.join(f'{v:.0%} in order: {np.sum(q == v)} flyers, inside {a[q == v].mean():.0%}, end {y[q == v].mean():.2f} +- {y[q == v].std() / np.sum(q == v) ** .5:.2f}' for v in sorted(set(q))))
