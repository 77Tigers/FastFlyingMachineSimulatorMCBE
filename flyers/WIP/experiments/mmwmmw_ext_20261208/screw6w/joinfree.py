"""Join the pieces of a carriers-only screw design over precomputed free cells (free6.py -> FREE_SRC_BODY.pkl): BFS
over free cells only (no copies), add the path with its sigma image, re-check; a cell that adds checker errors is
banned and the BFS reruns.  One run < 5 s; saves SRC_j.pkl (resume by passing it as SRC with --free SRC0).
usage: python joinfree.py SRC.pkl GEOM [--free FREESRC] [--budget 4.6] [--order A2,A0,A1] [--out F.pkl] [--root I] [--seed S]
(--root: grow the first listed body from its I-th piece; --seed: random neighbour order, for variety)"""
import sys, pickle, time
from collections import deque
sys.path.insert(0, '../ptp'); sys.path.insert(0, '../hring')
import gen6w
from spacetime import nb
from spacetime_route import _key
t0 = time.time(); a = sys.argv
src, geom = a[1], a[2]
fsrc = a[a.index('--free') + 1] if '--free' in a else src[:-4]
BUD = float(a[a.index('--budget') + 1]) if '--budget' in a else 4.6
d = pickle.load(open(src, 'rb')); Sy, Sz = gen6w.SYMS[geom]
def mirror(name, c):
    k = int(name[1]); dx = gen6w.DXS(k) if name[0] == 'A' else -gen6w.DXS(k)
    return ('B' if name[0] == 'A' else 'A') + name[1:], (c[0] + dx, Sy - c[1], Sz - c[2])
def pieces(B):
    cells = B.cells; left = set(cells); out = []
    while left:
        st = [left.pop()]; c = set(st)
        while st:
            x = st.pop()
            for y in nb(x):
                if y in left and (cells[x][0] == 'G' or cells[y][0] == 'G'): left.remove(y); c.add(y); st.append(y)
        out.append(c)
    return sorted(out, key=len, reverse=True)
base = {_key(e) for e in d.check()}
occ = lambda: {c for B in d.bodies.values() for c in B.cells}
banned = set(); log = []
import random
ROOT = int(a[a.index('--root') + 1]) if '--root' in a else 0
SEED = int(a[a.index('--seed') + 1]) if '--seed' in a else None
rng = random.Random(SEED)
def nbs(x):
    v = list(nb(x))
    if SEED is not None: rng.shuffle(v)
    return v
rootcell = None
ORD = a[a.index('--order') + 1].split(',') if '--order' in a else ['A0', 'A1', 'A2']
OUT = a[a.index('--out') + 1] if '--out' in a else src[:-4] + ('' if src.endswith('_j.pkl') else '_j') + '.pkl'
for name in ORD:
    box, free = pickle.load(open(f'FREE_{fsrc}_{name}.pkl', 'rb'))
    B = d.bodies[name]; m, _ = mirror(name, (0, 0, 0)); Bm = d.bodies[m]
    while time.time() - t0 < BUD:
        ps = pieces(B)
        if len(ps) == 1: log.append((name, 'connected')); break
        if rootcell is None and name == ORD[0]: rootcell = min(ps[min(ROOT, len(ps) - 1)])
        main = next((p for p in ps if rootcell in p), ps[0]) if name == ORD[0] else ps[0]; O = occ()
        other = {c: i for i, p in enumerate(ps) if p is not main for c in p}
        prev = {}; q = deque()
        for c in main:
            if B.cells[c][0] != 'G' and len(main) > 1: continue
            for n in nbs(c):
                if n in free and n not in O and n not in banned and n not in prev: prev[n] = None; q.append(n)
        hit = None
        while q and hit is None:
            x = q.popleft()
            if any(y in other for y in nb(x)): hit = x; break
            for y in nbs(x):
                if y in free and y not in O and y not in banned and y not in prev:
                    _, y2 = mirror(name, y)
                    if y2 in O: continue
                    prev[y] = x; q.append(y)
        if hit is None: log.append((name, 'no path', len(ps))); break
        path = []; x = hit
        while x is not None: path.append(x); x = prev[x]
        path.reverse(); ok = True
        for c in path:
            _, c2 = mirror(name, c); B.cells[c] = ('G',); Bm.cells[c2] = ('G',)
            if {_key(e) for e in d.check()} - base:
                del B.cells[c]; del Bm.cells[c2]; banned.add(c); ok = False; break
        if ok: log.append((name, 'path', len(path)))
pickle.dump(d, open(OUT, 'wb'))
L = d.loads()
print(log[-6:], 'banned', len(banned))
print({n: (len(B.cells), len(pieces(B))) for n, B in d.bodies.items()}, 'maxload', max(v[0] + v[1] for v in L.values()),
      'errors', len(d.check()), '%.1fs' % (time.time() - t0))
