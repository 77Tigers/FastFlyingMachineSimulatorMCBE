"""n4_27's change on the rot90 12-ring: ../ptp/pl19_t12.pkl without its 12 front RBs (12 cells + 6 riders = 18), and
its 24 stickies powered by 2-cell tower bodies (power cell = RB or observer facing the sticky base, plus one glue
cell), placed rot90 symmetric ((x,y,z) -> (x,z-5,6-y), X_i -> X_(i-3), slime <-> honey).  For each sticky of the
orbit representatives X0, X1, X2 try every option with its three images and keep the first clean one (no new checker
error, the four power errors gone).  usage: python pow12sym.py OUT.pkl [--words T0,T2,T4,...]"""
import sys, pickle, time
sys.path.insert(0, '../../../../../tools')
from spacetime import sx
from slot_closure import PRESETS
t0 = time.time()
d = pickle.load(open(__import__('os').environ.get('RING', '../ptp/pl19_t12.pkl'), 'rb'))
for b in d.bodies.values():
    for c in [c for c, v in b.cells.items() if v[0] == 'R' and c[0] == 3]: del b.cells[c]
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
add = lambda a, b: tuple(x + y for x, y in zip(a, b))
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def rotv(v): return (v[0], v[2], -v[1])          # direction under rot (linear part)
flip = {'S': 'H', 'H': 'S'}
W = sys.argv[sys.argv.index('--words') + 1].split(',') if '--words' in sys.argv else ['T0', 'T2', 'T4', 'T5', 'T1', 'T3']
pist = {p.name: p for p in d.pistons}
k = 0
print('power errors', sum(1 for e in d.check() if e[0] == 'power'))
for name in [p.name for p in d.pistons if p.sticky and p.name[1:-2] in ('0', '1', '2')]:
    base = d.check(); bk = {repr(e) for e in base}
    if not any(e[0] == 'power' and e[2] == name for e in base): continue
    p = pist[name]; f = p.f; pos = p.P[f]; front = sx(pos, p.face); done = False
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
                            n = f'P{k}_{j}'; B = d.body(n, w, m); names.append(n)
                            B.cells[(qq[0] - B.D[f], qq[1], qq[2])] = ('R',) if kind == 'R' else ('O', NB.index(tuple(-x for x in vv)))
                            B.cells[(gg[0] - B.D[f], gg[1], gg[2])] = ('G',)
                            qq, gg, vv, m = rot(qq), rot(gg), rotv(vv), flip[m]
                        e = d.check(); new = [x for x in e if repr(x) not in bk]
                        if not new and not any(x[0] == 'power' and x[2] == name for x in e):
                            print(f'{name} f{f}: {wn} {kind} {mat} side {v} glue {g} x4', flush=True); done = True; break
                        for n in names: del d.bodies[n]
                    if done: break
                if done: break
            if done: break
        if done: break
    if not done: print(name, 'NONE')
    k += 1
    if time.time() - t0 > 4.5: print('time'); break
e = d.check()
print('power left', sum(1 for x in e if x[0] == 'power'), 'other', [x for x in e if x[0] != 'power'][:3], f'{time.time() - t0:.1f}s')
pickle.dump(d, open(sys.argv[1], 'wb'))
