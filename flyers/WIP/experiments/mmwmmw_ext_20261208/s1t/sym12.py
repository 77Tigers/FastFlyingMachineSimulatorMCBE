"""rot90-symmetric front carriers for relbase12.pkl (the 12-ring with one shed + relink per body).  Ring symmetry:
(x, y, z) -> (x, z - 5, 6 - y), X_i -> X_(i-3) mod 12, slime <-> honey.  For each open duty of X0 / X1 (orbit
representatives) try a 1-cell front body (word, material, side) together with its three images (material flipped
at each step); keep the option that removes the most duties with no new checker error.
usage: python sym12.py OUT.pkl [--words w1,w2,..]"""
import sys, pickle, pathlib, time, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb, sx
t0 = time.time()
d = pickle.load(open(__import__('os').environ.get('RING', 'relbase12.pkl'), 'rb')); OUT = sys.argv[1]
W = sys.argv[sys.argv.index('--words') + 1].split(',') if '--words' in sys.argv else ['wwmmmm', 'mmwwmm', 'mmmmww']
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
flip = {'S': 'H', 'H': 'S'}
pist = {p.name: p for p in d.pistons}
k = 0
while time.time() - t0 < 4.5:
    base = d.check(); bk = {repr(e) for e in base}
    duties = [(e[2], e[1], e[3]) for e in base if e[0] == 'no_carrier' and e[2][1:-2] in ('0', '1')]
    if not duties: break
    s, t, pos = duties[0]; p = pist[s]; best = None
    for q in nb(pos):
        if q == sx(pos, p.face): continue
        for w in W:
            for mat in 'SH':
                names = []; c = None; m = mat
                for j in range(4):
                    n = f'F{k}_{j}'; B = d.body(n, tuple(1 if ch == 'm' else 0 for ch in w), m)
                    c = (q[0] - B.D[t], q[1], q[2]) if j == 0 else rot(c)
                    B.cells[c] = ('G',); names.append(n); m = flip[m]
                e = d.check()
                for n in names: del d.bodies[n]
                if any(repr(x) not in bk for x in e): continue
                gain = len(base) - len(e)
                if best is None or gain > best[0]: best = (gain, w, mat, (q[0] - d.bodies['X0'].D[t] * 0 - [b for b in [None]][0] if False else q))
    if not best: print('no symmetric option for', s, t); break
    gain, w, mat, q = best
    m = mat; c = None
    for j in range(4):
        n = f'F{k}_{j}'; B = d.body(n, tuple(1 if ch == 'm' else 0 for ch in w), m)
        c = (q[0] - B.D[t], q[1], q[2]) if j == 0 else rot(c)
        B.cells[c] = ('G',); m = flip[m]
    print('add', w, mat, 'at', (q[0] - d.bodies[f'F{k}_0'].D[t], q[1], q[2]), 'x4 for', s, t, 'fixes', gain, flush=True)
    k += 1
e = d.check()
print('open', sum(1 for x in e if x[0] == 'no_carrier'), 'other', [x for x in e if x[0] != 'no_carrier'][:3], f'{time.time() - t0:.1f}s')
pickle.dump(d, open(OUT, 'wb'))
