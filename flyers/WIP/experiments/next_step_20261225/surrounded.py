"""Is it good for any segment to be in the middle of its partners? surrounded.py FINISHED.jsonl..
Per segment with at least 3 partners, seen from the front: the widest gap between the directions of its partners (a half turn or more: it is outside of them). Which segments, by number of partners, and does it tell the end beside the weight?"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from inside import *


def outside(r, near):
    """Per segment with 3 partners or more: is it outside of them?"""
    c = collections.defaultdict(list)
    for v, s, y, z, x in r['pistons']: c[frozenset((v, s))].append((y, z)); c[v].append((y, z)); c[s].append((y, z))
    m = {k: np.mean(p, 0) for k, p in c.items()}; out = []
    for s, q in near.items():
        a = np.sort([np.arctan2(*(m[frozenset((s, p))] - m[s])[::-1]) for p in q]); out.append(np.max(np.diff(np.r_[a, a[0] + 2 * np.pi])) >= np.pi)
    return np.array(out, float)
if __name__ == '__main__':
    for path in sys.argv[1:]:
        rows = [r for r in t.graphs.rows_of(path) if r['flies']]
        for text in dict.fromkeys(r['text'] for r in rows):
            own = [r for r in rows if r['text'] == text]; near = collections.defaultdict(set)
            for v, _, s in t.graphs.parse(text)[1]: near[v].add(s); near[s].add(v)
            near = {s: q for s, q in near.items() if len(q) >= 3}; y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early')); rest = y - np.polyval(np.polyfit(W, y, 1), W); X = np.array([outside(r['early'], near) for r in own]); c = lambda u, v: np.corrcoef(u, v)[0, 1] if u.std() else 0.
            print(f'{os.path.basename(path)} {own[0]["moves"]} in a row, {len(own)} flyers: how many are outside, with the end {c(X.sum(1), y):+.2f}, beside the weight {c(X.sum(1), rest):+.2f} (luck {len(y) ** -.5:.2f}); per segment (partners, outside, with the end):', ' '.join(f'{s}({len(q)},{X[:, k].mean():.0%},{c(X[:, k], y):+.2f})' for k, (s, q) in enumerate(near.items())))
