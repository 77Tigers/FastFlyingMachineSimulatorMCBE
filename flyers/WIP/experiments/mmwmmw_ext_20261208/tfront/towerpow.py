"""Which tower words can power each n4_27 ring sticky with a tiny front body (power cell + glue cells behind it, in
+x), checked by tools/spacetime.py?  Ring = pl19_six.pkl minus its six front RBs.  For each sticky, each of the six
tower words (rotations of mmmmww), RB or observer, power cell on any free side of the sticky at its fire slot, glue
1-2 cells straight out from the power cell.  Prints the clean options.  usage: python towerpow.py [--glue N]"""
import sys, pickle, time
sys.path.insert(0, '../../../../../tools')
from spacetime import sx
t0 = time.time(); G = int(sys.argv[sys.argv.index('--glue') + 1]) if '--glue' in sys.argv else 1
d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
for b in d.bodies.values():
    for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
base = d.check(); bk = {repr(e) for e in base}
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
words = {f'T{k}': tuple(1 if 'mmmmww'[(t + k) % 6] == 'm' else 0 for t in range(6)) for k in range(6)}
res = {}
for p in [p for p in d.pistons if p.sticky]:
    f = p.f; pos = p.P[f]; front = sx(pos, p.face); ok = []
    for v in NB:
        q = add(pos, v)
        if q == front: continue
        for wn, w in words.items():
            for mat in 'SH':
                for kind in ('R', 'O'):
                    B = d.body('F', w, mat)
                    loc = (q[0] - B.D[f], q[1], q[2])
                    B.cells[loc] = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in v)))
                    for g in range(1, G + 1): B.cells[add(loc, tuple(g * x for x in v))] = ('G',)
                    e = d.check(); del d.bodies['F']
                    new = [x for x in e if repr(x) not in bk]
                    fixed = not any(x[0] == 'power' and x[2] == p.name for x in e)
                    if fixed and not new: ok.append((wn, kind, mat, v))
    res[p.name] = ok
    print(p.name, 'f', f, len(ok), sorted({(o[0], o[1]) for o in ok}), flush=True)
print('%.1fs' % (time.time() - t0))
