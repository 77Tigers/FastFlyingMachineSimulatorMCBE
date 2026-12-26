"""Does it pay to go on with flyers that differ? keep_different.py FINISHED.jsonl [START] [KEEP]    (from finished.py: each flyer after round 3 and at the end)
START flyers are built up to round 3, KEEP of them to the end, chosen in some way; what counts is the lightest at the end. Drawn many times from the flyers that are there."""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end
from choices import ALL, inside, table
START, KEEP = (int(x) for x in (sys.argv[2:4] or (24, 8)))
rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies']]; G = np.array([r['text'] for r in rows]); graphs = list(dict.fromkeys(G))
last, now = (np.array([end(r[k]['loads']) for r in rows]) for k in ('last', 'early')); X = inside(table(rows, 'early'), G)
rng = np.random.default_rng(1)


def spread(i, first):
    """Each time the one that is farthest from all that are there already."""
    got = [first]
    while len(got) < KEEP:
        d = ((X[i][:, None] - X[got][None]) ** 2).sum(-1).min(1); got.append(i[int(np.argmax(d))])
    return np.array(got)
def alike(i, first): return i[np.argsort(((X[i] - X[first]) ** 2).sum(-1))[:KEEP]]
WAYS = {'any': lambda i: i[:KEEP], 'the lightest': lambda i: i[np.argsort(now[i])[:KEEP]], 'the most different': lambda i: spread(i, i[0]), 'the most alike': lambda i: alike(i, i[0]),
        'different, of the lighter half': lambda i: (lambda h: spread(h, h[0]))(i[np.argsort(now[i])[:max(KEEP, START // 2)]])}
out = {w: np.zeros((len(graphs), 4000)) for w in WAYS}
for g, text in enumerate(graphs):
    own = np.where(G == text)[0]
    for k in range(4000):
        i = rng.choice(own, START, replace=False)
        for w, f in WAYS.items(): out[w][g, k] = last[f(i)].min()
print(f'{START} up to round 3, {KEEP} to the end; lightest at the end against any {KEEP} (lower is lighter), per graph (moves in a row {[next(r["moves"] for r in rows if r["text"] == x) for x in graphs]})')
for w, v in out.items(): d = (v - out['any']).mean(1); print(f'{w:32} {d.mean():+.3f} +- {d.std(ddof=1) / len(d) ** .5:.3f}   ' + ' '.join(f'{x:+.2f}' for x in d))
