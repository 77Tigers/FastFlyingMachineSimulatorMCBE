"""n4_27 ring (pl19_six without its six front RBs) powered by four tower words only: T0, T2, T4, T5.
Each sticky's power cell (RB or observer) + one glue cell goes into the front body of its word and material
(F_T0S, F_T0H, ...), so same-word cells share one body; 2-fold symmetric (X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z),
slime <-> honey).  Backtracking over sticky pairs, fewest options first; the whole design must stay clean except
that a front body may be in several pieces (joined later by tools/spacetime_join.py).
usage: python pick4.py [--opts]   (--opts caches every option in opts4.pkl; then a plain run picks -> pick4.pkl)"""
import sys, pickle, copy, time, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import sx, nb
from slot_closure import PRESETS
t0 = time.time()
WORD = {'X0Pb': 'T5', 'X0Qb': 'T2', 'X1Pb': 'T0', 'X1Qb': 'T2', 'X2Pb': 'T0', 'X2Qb': 'T4'}
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add3 = lambda a, b: tuple(x + y for x, y in zip(a, b))
mir = lambda c: (c[0], 5 - c[1], 2 - c[2])
mird = lambda k: {2: 3, 3: 2, 4: 5, 5: 4}.get(k, k)
def ring():
    d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
    for b in d.bodies.values():
        for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
    return d
d0 = ring(); base = {repr(e) for e in d0.check()}
P = {p.name: p for p in d0.pistons}
W = lambda k: tuple(1 if c == 'm' else 0 for c in PRESETS[k])
def put(d, s, o):
    """o = (kind, mat, power cell, glue cell) in body-local coordinates; s's word; and its image."""
    kind, mat, pc, gc = o
    for nm, m, p_, g_, k in ((s, mat, pc, gc, kind), ('X' + str((int(s[1]) + 3) % 6) + s[2:], 'H' if mat == 'S' else 'S', mir(pc), mir(gc), kind if kind == 'R' else ('O', mird(kind[1])))):
        b = f'F_{WORD[s]}{m}'
        if b not in d.bodies: d.body(b, W(WORD[s]), m)
        B = d.bodies[b]
        if p_ in B.cells or g_ in B.cells and B.cells[g_] != ('G',): return False
        B.cells[p_] = k if k != 'R' else ('R',); B.cells[g_] = ('G',)
    return True
def errs(d): return [e for e in d.check() if repr(e) not in base]
if '--opts' in sys.argv:
    opts = {}
    for s in WORD:
        p = P[s]; f = p.f; pos = p.P[f]; front = sx(pos, p.face); D = [sum(W(WORD[s])[:t]) for t in range(7)]; out = []
        for v in NB:
            q = add3(pos, v)
            if q == front: continue
            for kind in (('R',), ('O', NB.index(tuple(-x for x in v)))):
                for g in NB:
                    gq = add3(q, g)
                    if gq == pos: continue
                    for mat in 'SH':
                        o = (kind if kind[0] == 'O' else 'R', mat, sx(q, -D[f]), sx(gq, -D[f]))
                        d = copy.deepcopy(d0)
                        if not put(d, s, o): continue
                        e = d.check(); new = [x for x in e if repr(x) not in base]
                        if not new and not any(x[0] == 'power' and x[2] in (s, 'X' + str((int(s[1]) + 3) % 6) + s[2:]) for x in e): out.append(o)
        opts[s] = out; print(s, WORD[s], len(out), '%.1fs' % (time.time() - t0), flush=True)
    pickle.dump(opts, open('opts4.pkl', 'wb')); sys.exit()
opts = pickle.load(open('opts4.pkl', 'rb'))
order = sorted(WORD, key=lambda s: len(opts[s]))
for s in opts: opts[s].sort(key=lambda o: (-o[3][0], -abs(o[3][1] - 2.5) - abs(o[3][2] - 1)))   # glue cell forward and outward first (pieces must reach free space)
best = [None]
def rec(i, d):
    if time.time() - t0 > 4.6: return False
    if i == len(order): best[0] = d; return True
    for o in opts[order[i]]:
        d2 = copy.deepcopy(d)
        if not put(d2, order[i], o): continue
        if errs(d2): continue
        if rec(i + 1, d2): return True
    return False
if rec(0, d0):
    d = best[0]; pickle.dump(d, open('pick4.pkl', 'wb'))
    for n, B in sorted(d.bodies.items()):
        if n.startswith('F_'): print(n, B.cells)
    e = d.check(); print('errors', len(e), e[:5]); L = d.loads(); print('max load', max(v[0] + v[1] for v in L.values()))
else: print('none', '%.1fs' % (time.time() - t0))
