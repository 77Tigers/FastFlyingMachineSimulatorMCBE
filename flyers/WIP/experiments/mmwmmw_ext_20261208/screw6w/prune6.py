"""Prune a joined screw design: drop glue cells (with their sigma image) that keep every body connected and add no
checker error; cells of the carriers-only skeleton (--keep SKEL.pkl) stay.  One run < 5 s, saves in place.
usage: python prune6.py SRC.pkl GEOM --keep SKEL.pkl"""
import sys, pickle, time
sys.path.insert(0, '../ptp'); sys.path.insert(0, '../hring')
import gen6w
from spacetime import nb
from spacetime_route import _key
t0 = time.time(); a = sys.argv; src, geom = a[1], a[2]
d = pickle.load(open(src, 'rb')); skel = pickle.load(open(a[a.index('--keep') + 1], 'rb')); Sy, Sz = gen6w.SYMS[geom]
def mirror(name, c):
    k = int(name[1]); dx = gen6w.DXS(k) if name[0] == 'A' else -gen6w.DXS(k)
    return ('B' if name[0] == 'A' else 'A') + name[1:], (c[0] + dx, Sy - c[1], Sz - c[2])
def npieces(B):
    cells = B.cells; left = set(cells); n = 0
    while left:
        st = [left.pop()]; n += 1
        while st:
            x = st.pop()
            for y in nb(x):
                if y in left and (cells[x][0] == 'G' or cells[y][0] == 'G'): left.remove(y); st.append(y)
    return n
base = {_key(e) for e in d.check()}; dropped = 0
L = d.loads(); order = sorted(('A0', 'A1', 'A2'), key=lambda n: -max(v[0] + v[1] for k, v in L.items() if k[0] == n))
for name in order:
    B = d.bodies[name]; m, _ = mirror(name, (0, 0, 0)); Bm = d.bodies[m]
    for c in sorted(B.cells):
        if time.time() - t0 > 4.5: break
        if c in skel.bodies[name].cells or B.cells[c][0] != 'G': continue
        _, c2 = mirror(name, c); v, v2 = B.cells.pop(c), Bm.cells.pop(c2)
        if npieces(B) == 1 and not ({_key(e) for e in d.check()} - base): dropped += 1; continue
        B.cells[c] = v; Bm.cells[c2] = v2
pickle.dump(d, open(src, 'wb')); L = d.loads()
print('dropped', dropped, {n: len(B.cells) for n, B in d.bodies.items()}, 'maxload', max(v[0] + v[1] for v in L.values()),
      'errors', len(d.check()), '%.1fs' % (time.time() - t0))
