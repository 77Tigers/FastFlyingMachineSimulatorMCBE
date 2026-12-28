"""How much of the future of a flyer after round 3 can be read from it, and what is still missing? hidden.py FINISHED.jsonl FATE_BLOCKS.jsonl
Predicts the end weight inside of each graph, on flyers that were left out (10 parts, 5 times), from more and more of what is known: the weight, functions that mean the same for every graph, and then what only makes sense for this graph: the load of each
segment, how far apart the two of each arrow are, how straight each segment is, where each is."""
import os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end, settled
from choices import ALL, flyer, table

def own(f):
    """What each part of this graph looks like."""
    pairs = sorted({(min(v, s), max(v, s)) for v, _, s in f.kinds}); m = f.middle - f.middle.mean(0)
    behind, ahead = [[] for _ in range(f.n)], [[] for _ in range(f.n)]
    for v, s, y, z, x in f.pistons: behind[v].append(x); ahead[s].append(x)
    return dict(loads=f.loads, sideways=[np.linalg.norm(m[a, :2] - m[b, :2]) for a, b in pairs], along=[m[a, 2] - m[b, 2] for a, b in pairs], straight=[np.mean(q) - np.mean(p) if p and q else 0 for p, q in zip(behind, ahead)],
        from_axis=np.hypot(m[:, 0], m[:, 1]), size=[sum(np.ptp([c[k] for c in p]) for k in (0, 1)) for p in f.places], long=[np.ptp([c[2] for c in p]) for p in f.places], glue=[len(set(c)) for c in f.of], strangers=[len(f.near[s] - f.near_partners[s]) for s in range(f.n)])


def guess(X, y, repeats=5):
    """How well left-out flyers are predicted (1 is perfect), with the ridge that does best inside the others."""
    X = (X - X.mean(0)) / np.maximum(X.std(0), 1e-9); y = y - y.mean(); n, out = len(y), []
    for seed in range(repeats):
        part = np.random.default_rng(seed).permutation(n) % 10; said = np.zeros(n)
        for k in range(10):
            A, b = X[part != k], y[part != k]; U, s, V = np.linalg.svd(A - A.mean(0), full_matrices=False); best = None
            for r in (3, 10, 30, 100, 300, 1000, 3000):
                d = s ** 2 / (s ** 2 + r); H = (U * d) @ U.T; e = (b - b.mean() - H @ (b - b.mean())) / (1 - np.diag(H) - 1 / len(b))
                if best is None or e @ e < best[0]: best = e @ e, r
            w = V.T @ (s / (s ** 2 + best[1]) * (U.T @ (b - b.mean()))); said[part == k] = (X[part == k] - A.mean(0)) @ w + b.mean()
        out.append(np.corrcoef(said, y)[0, 1])
    return np.mean(out)


def main():
    rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies']]; blocks = {}
    for r in t.graphs.rows_of(sys.argv[2]): blocks.setdefault(r['text'], []).append(np.array(r['ends'], float))
    total = {}
    for g in sorted({r['text'] for r in rows}, key=lambda g: next(r['moves'] for r in rows if r['text'] == g)):
        mine = [r for r in rows if r['text'] == g]; y = np.array([end(r['last']['loads']) for r in mine]); f = [flyer(r, 'early') for r in mine]; O = [own(x) for x in f]; parts = {k: np.array([o[k] for o in O], float) for k in O[0]}
        W = np.array([[end(x.loads)] for x in f]); F = np.array([[fun(x) for fun in ALL] for x in f]); S = F[:, [i for i, x in enumerate(ALL) if x.__name__ == 'straight']]
        b, w = settled([[[end(l)] for l in e] for e in blocks[g] if len(e) == 3]); most = np.sqrt(max(0, b) / (max(0, b) + w))
        sets = {'weight': [W], 'weight, straight': [W, S], 'weight, all functions': [W, F], **{f'weight, straight, {k} of each': [W, S, v] for k, v in parts.items()}, 'everything': [W, F, *parts.values()]}
        for n, s in sets.items(): total.setdefault(n, []).append(guess(np.column_stack(s), y))
        total.setdefault('the most that is possible (about)', []).append(most); total.setdefault('speed', []).append(f"{mine[0]['moves']}/{mine[0]['cycle']}")
    print('graphs of speed', total.pop('speed'))
    for n, v in total.items(): print(f"{n:36} {' '.join(f'{x:+.2f}' for x in v)}  in the middle {np.mean(v):+.2f}")


if __name__ == '__main__': main()
