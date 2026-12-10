"""Hybrid 6-ring for a one-parity tower front: X0, X1 (and images X3, X4) drop their front RB (12 cells + 6 riders),
X2 / X5 shed the pad (1,3,3) and relink with (1,4,3) (13 cells + 5 riders, relink.py).  Even towers cannot power X0Pb
and odd towers cannot power X2Qb (tfront/pow2_env.py), so this split leaves only duties that odd towers (T1, T3, T5)
can take.  Fills every open duty of X0-X2 (power: 2-cell body, RB or observer + glue; carry: 1-cell body) with its
2-fold image ((x,y,z) -> (x,5-y,2-z), slime <-> honey), first clean option.  usage: [DROP=X0,X1] [CH=b] python hyb6.py OUT.pkl [--words T1,T3,T5]"""
import sys, pickle, pathlib, time
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import sx, nb
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open('../ptp/pl19_six.pkl', 'rb'))
img = lambda c: (c[0], 5 - c[1], 2 - c[2])
imgv = lambda v: (v[0], -v[1], -v[2])
import os
SHEDS = {'X0': ((2, 0, 1), (1, 0, 0)), 'X1': ((1, 1, 2), (1, 2, 2)), 'X2': ((1, 3, 3), (1, 4, 3))}   # relbase.py a
if os.environ.get('CH') == 'b': SHEDS.update({'X1': ((2, 2, 2), (3, 1, 2)), 'X2': ((2, 4, 3), (3, 3, 3))})   # relbase.py b
if os.environ.get('CH') == 'b1': SHEDS.update({'X1': ((2, 2, 2), (3, 1, 2))})   # X1 from b, X2 from a
DROP = os.environ.get('DROP', 'X0,X1').split(',')
for n in ('X0', 'X1', 'X2'):
    m = 'X' + str(int(n[1]) + 3)
    if n in DROP:
        for nn in (n, m):
            b = d.bodies[nn]
            for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
    else:
        s_, r_ = SHEDS[n]
        for nn, s2, r2 in ((n, s_, r_), (m, img(s_), img(r_))):
            b = d.bodies[nn]; del b.cells[s2]; b.cells[r2] = ('G',)
W = sys.argv[sys.argv.index('--words') + 1].split(',') if '--words' in sys.argv else ['T1', 'T3', 'T5']
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
flip = {'S': 'H', 'H': 'S'}
pist = {p.name: p for p in d.pistons}
e0 = d.check()
print('open:', sorted({(x[0], x[2], x[1]) for x in e0}), 'other' if any(x[0] not in ('power', 'no_carrier') for x in e0) else '')
k = 0
def try_body(cells_fn, w, mat):
    global k
    names = []
    for j, m in ((0, mat), (1, flip[mat])):
        n = f'F{k}_{j}'; B = d.body(n, w, m); names.append(n)
        for c, v in cells_fn(j, B): B.cells[c] = v
    k += 1
    return names
base0 = d.check(); bk0 = {repr(e) for e in base0}
duties = sorted([x for x in base0 if x[0] in ('power', 'no_carrier') and x[2][1] in '012'], key=lambda x: x[0] != 'no_carrier')
def fixed(e, x):
    return not any(y[0] == x[0] and y[2] == x[2] and y[1] == x[1] for y in e)
def options(x):
    """all individually clean options for duty x on the bare ring: (desc, cells_fn, w, mat)"""
    kind, t, name = x[0], x[1], x[2]; p = pist[name]; f = p.f; out = []
    for wn in W:
        w = tuple(1 if c == 'm' else 0 for c in PRESETS[wn])
        for mat in 'SH':
            cands = []
            if kind == 'power':
                pos = p.P[f]; front = sx(pos, p.face)
                for v in NB:
                    q = add(pos, v)
                    if q == front: continue
                    for pk in ('R', 'O'):
                        for g in NB:
                            gq = add(q, g)
                            if gq == pos: continue
                            def cf(j, B, q=q, gq=gq, v=v, pk=pk):
                                qq, gg, vv = (q, gq, v) if j == 0 else (img(q), img(gq), imgv(v))
                                pc = ('R',) if pk == 'R' else ('O', NB.index(tuple(-c for c in vv)))
                                return [((qq[0] - B.D[f], qq[1], qq[2]), pc), ((gg[0] - B.D[f], gg[1], gg[2]), ('G',))]
                            cands.append((f'{name} power f{f}: {wn} {pk} {mat} side {v} glue {g}', cf))
            else:
                pos = x[3]
                for q in nb(pos):
                    if q == sx(pos, p.face): continue
                    def cf(j, B, q=q):
                        qq = q if j == 0 else img(q)
                        return [((qq[0] - B.D[t], qq[1], qq[2]), ('G',))]
                    cands.append((f'{name} carry @{t}: {wn} {mat} at {q}', cf))
            for desc, cf in cands:
                names = try_body(cf, w, mat); e = d.check()
                if not [y for y in e if repr(y) not in bk0] and fixed(e, x): out.append((desc, cf, w, mat))
                for n in names: del d.bodies[n]
    return out
opts = [options(x) for x in duties]
print('options per duty', [(x[2], x[0][0], len(o)) for x, o in zip(duties, opts)], f'{time.time() - t0:.1f}s', flush=True)
chosen = []
def dfs(i):
    if i == len(duties): return True
    if time.time() - t0 > 4.6: return False
    e_now = d.check()
    if fixed(e_now, duties[i]): return dfs(i + 1)
    for desc, cf, w, mat in opts[i]:
        names = try_body(cf, w, mat); e = d.check()
        if not [y for y in e if repr(y) not in bk0] and fixed(e, duties[i]):
            chosen.append(desc)
            if dfs(i + 1): return True
            chosen.pop()
        for n in names: del d.bodies[n]
    return False
ok = dfs(0)
print('solved' if ok else 'no combination (or time)'); print(chr(10).join(chosen))
e = d.check()
L = d.loads()
print('open left', [(x[0], x[2], x[1]) for x in e], 'ring max load', max(o + r for (n, t), (o, r, f_, rs) in L.items() if n.startswith('X')), f'{time.time() - t0:.1f}s')
pickle.dump(d, open(sys.argv[1], 'wb'))
