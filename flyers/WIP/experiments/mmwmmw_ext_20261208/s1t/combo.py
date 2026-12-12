"""Pick one 1-cell even-tower carrier per missing duty of s1base_c.pkl (options from carry1.py --c --words T0,T2,T4),
2-fold symmetric (X_i <-> X_i+3, (x, y, z) -> (x, 5 - y, 2 - z), slime <-> honey), so that the whole design is clean.
Shared cells (one carrier for two duties) are merged.  Backtracking, fewest options first.
usage: python combo.py [--avoid-rear]   (writes s1c_front.pkl)"""
import sys, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from slot_closure import PRESETS
d = pickle.load(open('s1base_c.pkl', 'rb')); res = pickle.load(open('carry1_c.pkl', 'rb'))
img = lambda n: n[0] + str((int(n[1]) + 3) % 6) + n[2:]
mir = lambda c: (c[0], 5 - c[1], 2 - c[2])
duties = sorted([s for s in res if s[1] in '012'], key=lambda s: len(res[s]))
def opts(s):
    out = []
    for w, m, c, g in res[s]:
        o2 = [(w2, m2, c2) for w2, m2, c2, g2 in res[img(s)] if w2 == w and m2 != m and c2 == mir(c)]
        if o2: out.append((w, m, c))
    return out
def add(d, s, o):
    w, m, c = o
    for nm, mm, cc in ((f'C_{s}', m, c), (f'C_{img(s)}', 'H' if m == 'S' else 'S', mir(c))):
        hit = [b for b in d.bodies.values() if b.name.startswith('C_') and cc in b.cells]
        if hit:
            if hit[0].mat != mm or hit[0].word != tuple(1 if x == 'm' else 0 for x in PRESETS[w]): return False
            continue
        B = d.body(nm, tuple(1 if x == 'm' else 0 for x in PRESETS[w]), mm); B.cells[cc] = ('G',)
    return True
import copy, time
t0 = time.time()
def nerr(d): return [e for e in d.check() if e[0] != 'no_carrier']
def solve(d, k):
    if time.time() - t0 > 4.5: return None
    if k == len(duties):
        return d if not d.check() else None
    s = duties[k]
    if not any(e[0] == 'no_carrier' and e[2] == s for e in d.check()): return solve(d, k + 1)
    for o in opts(s):
        if '--avoid-rear' in sys.argv and o[2][0] < 0: continue
        d2 = copy.deepcopy(d)
        if not add(d2, s, o): continue
        if nerr(d2): continue
        r = solve(d2, k + 1)
        if r: return r
    return None
r = solve(d, 0)
print('time', round(time.time() - t0, 2))
if r:
    for n, b in sorted(r.bodies.items()):
        if n.startswith('C_'): print(n, b.mat, ''.join('m' if x else 'w' for x in b.word), b.cells)
    L = r.loads()
    for n in sorted(r.bodies):
        print(n, ' '.join(f'{t}:{own + rr}' for (bn, t), (own, rr, f, rs) in sorted(L.items()) if bn == n))
    pickle.dump(r, open('s1c_front.pkl', 'wb'))
else: print('none')
