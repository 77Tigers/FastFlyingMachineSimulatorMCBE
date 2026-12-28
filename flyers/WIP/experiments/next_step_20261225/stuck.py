"""What is wrong with a ring that got stuck? stuck.py LOOP5.jsonl (from small.py)
In a ring of pushes every segment is ahead of its pusher by nature, so all of them together have to reach back again. For every joint: how far along x the pushed segment's pistons are from the pusher's own, in frames that fly along (the clock does not count)."""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from shapes import *
rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies']]; n = 5; shift = [phase(l.split()[1]) for l in rows[0]['text'].splitlines() if l.startswith('word')]


def look(r):
    front, back = collections.defaultdict(list), collections.defaultdict(list)  # per segment the pistons that it brings, and those that push it
    for v, s, y, z, x in r['last']['pistons']: front[s].append((y, z, x - shift[s])); back[v].append((y, z, x - shift[v]))
    f, b = (np.array([np.mean(q[s], 0) for s in range(n)]) for q in (front, back)); d = f - b
    return dict(along=d[:, 2], side=np.linalg.norm(d[:, :2], axis=1), glue=np.bincount([c[0] for c in r['last']['cells'] if c[1] == 0], minlength=n))
L = [look(r) for r in rows]; top = np.array([max(r['loads']) for r in rows]); bad = top > 16
for k in ('along', 'side', 'glue'):
    v = np.array([np.sort(x[k]) for x in L]); print(f'{k:6} per segment, sorted: good', np.median(v[~bad], 0).round(1), ' stuck', np.median(v[bad], 0).round(1), '| sum: good', np.median(v[~bad].sum(1)).round(1), 'stuck', np.median(v[bad].sum(1)).round(1), '| unevenness: good', np.percentile(v[~bad].std(1), [5, 50, 95]).round(2), 'stuck', np.sort(v[bad].std(1)).round(1))
for r, x in zip(rows, L):
    if max(r['loads']) > 16: print(r['seed'], 'loads', r['loads'], 'along', x['along'].round(1), 'side', x['side'].round(1))
