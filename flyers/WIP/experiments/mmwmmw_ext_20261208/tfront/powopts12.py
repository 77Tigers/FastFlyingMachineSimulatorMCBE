"""Every clean 2-cell power option (power cell + one glue cell, rot90 images) for one sticky of a 12-ring design, for
choosing power cells that sit close to the carriers of the same word (lighter merged front bodies, n4_38).
usage: RING=../s1t/s12norb.pkl python powopts12.py STICKY [--words T0,T2,T4]   -> appends to powopts12.pkl
An option: (sticky, word, kind R/O, material of the _0 image, power cell, glue cell, side vector), slot-0 frame of
the fire slot (as pow12sym.py)."""
import sys, os, pickle, time
sys.path.insert(0, '../../../../../tools')
from spacetime import sx
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open(os.environ.get('RING', '../s1t/s12norb.pkl'), 'rb'))
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])
flip = {'S': 'H', 'H': 'S'}
W = sys.argv[sys.argv.index('--words') + 1].split(',') if '--words' in sys.argv else ['T0', 'T2', 'T4']
name = sys.argv[1]
p = {q.name: q for q in d.pistons}[name]; f = p.f; pos = p.P[f]; front = sx(pos, p.face)
base = d.check(); bk = {repr(e) for e in base}
out = []
for wn in W:
    w = tuple(1 if c == 'm' else 0 for c in PRESETS[wn])
    for v in NB:
        q = add(pos, v)
        if q == front: continue
        for kind in ('R', 'O'):
            for g in NB:
                gq = add(q, g)
                if gq == pos: continue
                for mat in 'SH':
                    names = []; m = mat; qq, gg, vv = q, gq, v
                    for j in range(4):
                        n = f'Q_{j}'; B = d.body(n, w, m); names.append(n)
                        B.cells[(qq[0] - B.D[f], qq[1], qq[2])] = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in vv)))
                        B.cells[(gg[0] - B.D[f], gg[1], gg[2])] = ('G',)
                        qq, gg, vv, m = rot(qq), rot(gg), rotv(vv), flip[m]
                    D0 = d.bodies['Q_0'].D[f]
                    e = d.check(); new = [x for x in e if repr(x) not in bk]
                    if not new and not any(x[0] == 'power' and x[2] == name for x in e):
                        out.append((name, wn, kind, mat, (q[0] - D0, q[1], q[2]), (gq[0] - D0, gq[1], gq[2]), v))
                    for n in names: del d.bodies[n]
print(name, len(out), 'options', sorted({(o[1], o[2], o[3]) for o in out}), f'{time.time() - t0:.1f}s')
P = 'powopts12.pkl'
allo = pickle.load(open(P, 'rb')) if os.path.exists(P) else {}
allo[name] = out; pickle.dump(allo, open(P, 'wb'))
