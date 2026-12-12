"""Power options for the n4_27 ring stickies (pl19_six without its six front RBs) from 2-cell bodies of given words:
an RB or an observer (output toward the sticky) on any free side of the sticky's base at its fire slot, plus one glue
cell on any side of the power cell.  Clean = no new checker errors and the sticky's power error gone.
usage: python pow2.py WORDS [STICKY ...]   (WORDS like T0,T2,T4, or ALL for the 15 four-move words)"""
import sys, pickle, time
sys.path.insert(0, '../../../../../tools')
from spacetime import sx, nb
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open(__import__('os').environ.get('RING', '../ptp/pl19_six.pkl'), 'rb'))
for b in d.bodies.values():
    for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
base = d.check(); bk = {repr(e) for e in base}
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
W = sys.argv[1].split(','); only = sys.argv[2:]
import itertools
if W == ['ALL']:
    W = [''.join(w) for w in itertools.product('mw', repeat=6) if w.count('m') == 4]
    PRESETS.update({w: w for w in W})
for p in [p for p in d.pistons if p.sticky and (not only or p.name in only)]:
    f = p.f; pos = p.P[f]; front = sx(pos, p.face); ok = []
    for v in NB:
        q = add(pos, v)
        if q == front: continue
        for wn in W:
            w = tuple(1 if c == 'm' else 0 for c in PRESETS[wn])
            for kind in ('R', 'O'):
                for g in NB:
                    gq = add(q, g)
                    if gq == pos: continue
                    for mat in 'SH':
                        B = d.body('F', w, mat)
                        loc = (q[0] - B.D[f], q[1], q[2])
                        B.cells[loc] = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in v)))
                        B.cells[(gq[0] - B.D[f], gq[1], gq[2])] = ('G',)
                        e = d.check(); del d.bodies['F']
                        new = [x for x in e if repr(x) not in bk]
                        if not new and not any(x[0] == 'power' and x[2] == p.name for x in e):
                            ok.append((wn, kind, mat, v, g))
    print(p.name, 'f', f, len(ok), sorted({(o[0], o[1]) for o in ok}), flush=True)
print('%.1fs' % (time.time() - t0))
