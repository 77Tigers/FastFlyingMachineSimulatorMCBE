"""What makes finished flyers of one graph different, and which of that is a pure choice? choices.py FINISHED.jsonl (from finished.py)
For every function, inside of each graph: does it go with the end weight; does it help some graphs and hurt others (more than luck can explain); how much of it was there already after round 3; and is it one of two or a sliding scale."""
import math, os, sys
import numpy as np
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import topology as t
from checks import end, mean_shift


def straight(f):
    """How far the pistons at its front are ahead of those at its back, over the segments: see folded.py."""
    kinds = {}
    for v, k, s in f.kinds: kinds.setdefault((v, s), set()).add(k)
    behind, ahead = [[] for _ in range(f.n)], [[] for _ in range(f.n)]
    for v, s, y, z, x in f.pistons:
        if len(kinds[v, s]) == 1:
            back, front = (s, v) if 'push' in kinds[v, s] else (v, s); ahead[back].append(x); behind[front].append(x)
    return float(np.mean([np.mean(q) - np.mean(p) for p, q in zip(behind, ahead) if p and q]))
def handed(f):
    """Which way round partners are, looking from the front: 1 all to one side, 0 mixed. The sign is only a mirror image."""
    m = f.middle[:, :2] - f.middle[:, :2].mean(0); a, b = (np.array(x) for x in zip(*[(v, s) if k == 'push' else (s, v) for v, k, s in f.kinds]))
    return abs(float(np.mean(m[a, 0] * m[b, 1] - m[a, 1] * m[b, 0]) / (np.mean(m ** 2) + 1e-9)))
def drawn_out(f):
    """How far from the axis blocks are, against a full disc with as many lanes."""
    c = np.array(sorted({x[:2] for x in f.solid}), float); r = c - c.mean(0); return float(np.sqrt((r ** 2).sum(1).mean()) / math.sqrt(len(c) / (2 * math.pi)))
def even(f):
    """How evenly the glue is shared by lanes: do segments lie along x or stand across?"""
    return float(np.mean([(1 + np.ptp([c[2] for c in p])) / (1 + np.ptp([c[0] for c in p]) + np.ptp([c[1] for c in p])) for p in f.of if p]))
def glue_joining(f): return sum(len(set(f.of[s]) - f.needed[s]) for s in range(f.n)) / f.n
def pull_push_apart(f):
    """Are partners by push nearer to each other than partners by pull?"""
    d = lambda k: np.mean([np.linalg.norm(f.middle[v, :2] - f.middle[s, :2]) for v, kk, s in f.kinds if kk == k]); return float(d('pull') - d('push'))
def core_middle(f):
    """Is who has many partners in the middle of the cross-section?"""
    n = np.array([len(f.near_partners[s]) for s in range(f.n)]); r = np.hypot(*(f.middle[:, :2] - f.middle[:, :2].mean(0)).T); return -float(np.corrcoef(n, r)[0, 1]) if n.std() > 0 else 0.
MORE = [straight, handed, drawn_out, even, glue_joining, pull_push_apart, core_middle]
SKIP = {'order_along', 'lane_turns', 'twist_mix'}  # depends on where the clock starts; nearly always 0; the same as handed, but coarse
ALL = [x for x in t.TESTS if x.__name__ not in SKIP] + MORE


def flyer(r, when):
    f = t.Flyer(dict(r[when], text=r['text'])); f.kinds = list(t.graphs.parse(r['text'])[1]); f.near_partners = [set() for _ in range(f.n)]
    for v, _, s in f.kinds: f.near_partners[v].add(s); f.near_partners[s].add(v)
    return f


def table(rows, when): return np.array([[x(f) for x in ALL] for r in rows for f in [flyer(r, when)]])
def inside(X, G, scale=True):
    X = X.astype(float).copy()
    for g in set(G): X[G == g] -= X[G == g].mean(0); X[G == g] /= np.maximum(X[G == g].std(0), 1e-9) if scale else 1
    return X


def main():
    rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies']]; G = np.array([r['text'] for r in rows]); graphs = sorted(set(G)); names = [x.__name__ for x in ALL]
    y = inside(np.array([end(r['last']['loads']) for r in rows])[:, None], G)[:, 0]; X, E = table(rows, 'last'), table(rows, 'early')
    early = inside(np.array([end(r['early']['loads']) for r in rows])[:, None], G)[:, 0]
    print(f'{len(rows)} finished flyers of {len(graphs)} graphs; the weight after round 3 goes with that at the end {np.mean(early * y):.2f}')
    X, E = inside(X, G), inside(E, G); out = []
    for k, n in enumerate(names):
        per = [np.mean(X[G == g, k] * y[G == g]) for g in graphs]; z = np.arctanh(np.clip(per, -.99, .99)); w = np.array([(G == g).sum() - 3 for g in graphs]); mean = (w @ z) / w.sum(); Q = w @ (z - mean) ** 2
        x = X[:, k]; two = (np.mean(x ** 3) ** 2 + 1) / np.mean(x ** 4)  # above 0.56: more like two heaps than one
        out.append((abs(mean), n, mean, mean * math.sqrt(w.sum()), Q, per, np.mean(E[:, k] * x), two))
    print(f"{'':20} with the end   (se)  | per graph                              more different than luck? | from round 3 | two heaps?")
    for _, n, mean, se, Q, per, stay, two in sorted(out): print(f"{n:20} {math.tanh(mean):+.2f}       ({se:+5.1f})  | {' '.join(f'{p:+.2f}' for p in per)}   {'YES' if Q > 15.1 else 'a bit' if Q > 11.1 else '-':5} ({Q:4.1f}, luck gives 5) | {stay:+.2f} | {two:.2f}")
    C = np.corrcoef(X.T); print('the same thing twice (0.6 or more):', '; '.join(f'{names[i]} ~ {names[j]} {C[i, j]:+.2f}' for i in range(len(names)) for j in range(i) if abs(C[i, j]) >= .6))


if __name__ == '__main__': main()
