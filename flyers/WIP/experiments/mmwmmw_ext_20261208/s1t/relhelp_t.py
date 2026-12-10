"""relbase_a.pkl (six-ring, one shed + one relink cell per body: 13 cells, both RBs) plus 1-cell front helpers that
carry the shed duties: mwmmmw at (1,2,1) S / (1,3,1) H (X0Pb u2-u3, X1Pb u2 and images), mmwmwm at (1,-1,2) and
(1,1,3) S, images H (X0Qb u2-u3, X1Qb u2).  Writes rel_t.pkl.  usage: python relhelp.py"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
d = pickle.load(open('relbase_a.pkl', 'rb'))
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
img = lambda c: (c[0], 5 - c[1], 2 - c[2])
for name, word, cells in (('F_P', 'wwmmmm', [(2, 2, 1)]), ('F_Q', 'mmwwmm', [(1, -1, 2), (1, 1, 3)])):
    for mat, f in (('S', lambda c: c), ('H', img)):
        b = d.body(name + mat, W(word), mat)
        for c in cells: b.cells[f(c)] = ('G',)
e = d.check(); print('errors', e)
L = d.loads()
for n, b in sorted(d.bodies.items()):
    print(n, len(b.cells), 'max', max(o + r for (bn, t), (o, r, f, rs) in L.items() if bn == n))
pickle.dump(d, open('rel_t.pkl', 'wb'))
