"""What makes a segment light, says the network? A straight line through its guesses for 40,000 steps (graphs of all logs and changed ones), in blocks of load per segment."""
import random, pickle, numpy as np, hunt, feats as F
from family import loops
G = pickle.load(open(hunt.OUT + '/model.pkl', 'rb')); rng = random.Random(1); R = [r for r in hunt.read() if r['src'] != 'out' or np.mean(r['loads']) < 20]; rng.shuffle(R); g = []
for r in R[:1500]:
    g.append((r['words'], r['arrows']))
    for _ in range(3):
        x = hunt.change(r['words'], r['arrows'], rng)
        if x and F.feats(*x): g.append(x)
P = [p.mean(0) for p in G.loads([F.feats(w, a, 40000) for w, a in g])]
names = ['constant', 'mmmwmw itself', 'mmwmmw itself', 'jobs for others, each', 'segments that it moves, each', 'segments that move it, each beyond 1', 'pulled in move 1', 'pulled in move 2', 'pulled in move 3', 'pulled in move 4', 'pulls it makes, each', 'in a loop of pushes', 'loops of pushes: segments in it', 'segments in all', 'mover with another kind of timing, each', 'moves nobody']
X, y = [], []
for (w, a), p in zip(g, P):
    L = {x: len(l) for l in loops(w, a) for x in l}
    for v in range(len(w)):
        mine = tuple((w[s], k, c) for q, k, s, c in a if q == v); sh = F.shares(w[v], mine); sl = [0] * 4; sv = F.slots(w[v])
        for (_, k, _), q in zip(mine, sh):
            if k == 'pull':
                for t, x in q.items(): sl[sv[t]] += x
        out = [(q, k, c) for q, k, s, c in a if s == v]; b = F.BASE[F.NAMES[w[v]][0]]
        X.append([1, b == 1, b == 2, sum(c for *_, c in out), len({q for q, *_ in out}), len({s for q, _, s, _ in a if q == v}) - 1, *sl, sum(c for _, k, c in out if k == 'pull'), v in L, L.get(v, 0), len(w), sum(F.NAMES[w[s]][0] != F.NAMES[w[v]][0] for s in {s for q, _, s, _ in a if q == v}), not out]); y.append(p[v])
X, y = np.array(X, float), np.array(y); b, *_ = np.linalg.lstsq(X, y, rcond=None); print(len(y), 'segments; the line explains', round(1 - ((y - X @ b) ** 2).mean() / y.var(), 2), 'of the differences')
for n, c, x in zip(names, b, X.T): print(f'{c:+.2f}  {n}   (on average {x.mean():.2f})')
