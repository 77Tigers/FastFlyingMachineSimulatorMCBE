"""Hard power through ring glue for the n4_27 ring: an observer on a front body faces a ring glue cell that touches
the sticky at its fire slot (the glue then powers every piston it touches; tools/spacetime.py `powered`).  Tries
every such observer cell (output toward the glue) for the given words, plus one glue cell on any side; prints the
clean options.   usage: python powhard.py WORDS STICKY ...   (WORDS like T0,T2,T4 or ALL)"""
import sys, pickle, time, itertools
sys.path.insert(0, '../../../../../tools')
from spacetime import sx, nb
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
for b in d.bodies.values():
    for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
base = d.check(); bk = {repr(e) for e in base}
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
sub = lambda a, b: tuple(x - y for x, y in zip(a, b))
W = sys.argv[1].split(',')
if W == ['ALL']:
    W = [''.join(w) for w in itertools.product('mw', repeat=6) if w.count('m') == 4]; PRESETS.update({w: w for w in W})
for s in sys.argv[2:]:
    p = [q for q in d.pistons if q.name == s][0]; f = p.f; pos = p.P[f]
    occ, _ = d.state(d.instantiate(), f); ok = []
    glue = [g for g in nb(pos) if occ.get(g, ('',))[0] == 'B' and occ[g][2][0] == 'G']
    for g in glue:
        for q in nb(g):
            if q in occ or q == pos: continue
            dirn = NB.index(sub(g, q))
            for wn in W:
                w = tuple(1 if c == 'm' else 0 for c in PRESETS[wn])
                for gv in NB:
                    gq = add(q, gv)
                    if gq in occ or gq == g: continue
                    for mat in 'SH':
                        B = d.body('F', w, mat); B.cells[(q[0] - B.D[f], q[1], q[2])] = ('O', dirn); B.cells[(gq[0] - B.D[f], gq[1], gq[2])] = ('G',)
                        e = d.check(); del d.bodies['F']
                        new = [x for x in e if repr(x) not in bk]
                        if not new and not any(x[0] == 'power' and x[2] == s for x in e): ok.append((wn, mat, occ[g][1], q, gv))
    print(s, 'f', f, 'glue touching it:', [(occ[g][1], g) for g in glue], len(ok), sorted({(o[0], o[2]) for o in ok}), flush=True)
print('%.1fs' % (time.time() - t0))
