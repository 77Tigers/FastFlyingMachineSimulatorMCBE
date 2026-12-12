"""Which n4_27 power options (tfront/pow2.py: RB / observer beside a sticky at its fire slot + one glue cell) can be
connected to the front at all: BFS from the option's glue cell over cells where one more glue cell of that body
(slime or honey as the option, with its 2-fold image body) adds no checker error, until x >= XOPEN (slot-0 frame).
usage: python powopen.py STICKY WORDS [XOPEN]"""
import sys, pickle, time, itertools
from collections import deque
sys.path.insert(0, '../../../../../tools')
from spacetime import sx, nb
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
for b in d.bodies.values():
    for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
bk = {repr(e) for e in d.check()}
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
img = lambda c: (c[0], 5 - c[1], 2 - c[2])
S = sys.argv[1]; W = sys.argv[2].split(','); XO = int(sys.argv[3]) if len(sys.argv) > 3 else 6
p = next(q for q in d.pistons if q.name == S)
f = p.f; pos = p.P[f]; front = sx(pos, p.face)
for wn in W:
    w = tuple(1 if c == 'm' else 0 for c in PRESETS.get(wn, wn))
    for v in NB:
        q = add(pos, v)
        if q == front: continue
        for kind in ('R', 'O'):
            for g in NB:
                gq = add(q, g)
                if gq == pos: continue
                for mat in 'SH':
                    B = d.body('F', w, mat); Bi = d.body('Fi', w, 'H' if mat == 'S' else 'S')
                    loc = (q[0] - B.D[f], q[1], q[2]); gl = (gq[0] - B.D[f], gq[1], gq[2])
                    cell = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in v)))
                    for X, c, val in ((B, loc, cell), (B, gl, ('G',))):
                        X.cells[c] = val
                    if cell[0] == 'R': Bi.cells[img(loc)] = ('R',)
                    Bi.cells[img(gl)] = ('G',)
                    e = d.check()
                    clean = not [x for x in e if repr(x) not in bk and not (x[0] == 'power')] and not any(x[0] == 'power' and x[2] == p.name for x in e)
                    res = None
                    if clean:
                        seen = {gl}; dq = deque([gl]); res = 'closed'
                        while dq and len(seen) < 60:
                            c = dq.popleft()
                            if c[0] >= XO: res = f'open({len(seen)})'; break
                            for y in nb(c):
                                if y in seen or y in B.cells: continue
                                B.cells[y] = ('G',); Bi.cells[img(y)] = ('G',)
                                ok = not [x for x in d.check() if repr(x) not in bk and x[0] != 'power']
                                del B.cells[y]; del Bi.cells[img(y)]
                                if ok: seen.add(y); dq.append(y)
                    del d.bodies['F']; del d.bodies['Fi']
                    if res: print(S, wn, kind, mat, 'cell', loc, 'glue', gl, res, flush=True)
                    if time.time() - t0 > 4.6: print('time'); sys.exit()
print(f'{time.time() - t0:.1f}s')
