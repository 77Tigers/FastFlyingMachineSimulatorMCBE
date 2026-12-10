"""Connect the pieces of a carriers-only screw design (gen6w.py NOCON=1 -> TAG_nocon.pkl) by shortest checker-clean glue
paths (BFS), one join per A body per round, each copied to its image B body (sigma of gen6w: x + DXS(k), (y, z)
image).  Run repeatedly (each run < 5 s); it saves back to the same file.
usage: python join6.py TAG [--maxlen 8] [--budget 4.5]"""
import sys, pickle, copy, time
from collections import deque
import gen6w, gen2
sys.path.insert(0, str(gen6w.HERE.parent / 'hring'))
from spacetime import nb
from drive import E
t0 = time.time()
a = sys.argv; tag = a[1]
ML = int(a[a.index('--maxlen') + 1]) if '--maxlen' in a else 8
BUD = float(a[a.index('--budget') + 1]) if '--budget' in a else 4.5
d = pickle.load(open(f'{tag}_nocon.pkl', 'rb'))
Sy, Sz = gen6w.SYMS[tag]

def pieces(B):
    cells = dict(B.cells); left = set(cells); out = []
    while left:
        st = [left.pop()]; c = set(st)
        while st:
            x = st.pop()
            for y in nb(x):
                if y in left and (cells[x][0] == 'G' or cells[y][0] == 'G'): left.remove(y); c.add(y); st.append(y)
        out.append(c)
    return sorted(out, key=len, reverse=True)

def mirror(name, c):
    k = int(name[1]); dx = gen6w.DXS(k) if name[0] == 'A' else -gen6w.DXS(k)
    return ('B' if name[0] == 'A' else 'A') + name[1:], (c[0] + dx, Sy - c[1], Sz - c[2])

def join(d, name):
    B = d.bodies[name]; ps = pieces(B)
    if len(ps) == 1: return None, 'connected'
    main = ps[0]; base = set(E(d))
    goal = {n for p in ps[1:] for c in p for n in nb(c)} - set(B.cells)
    goal_of = {n: i for i, p in enumerate(ps[1:]) for c in p for n in nb(c)}
    seen = set(B.cells); q = deque()
    for c in main:
        if B.cells[c][0] != 'G': continue
        for n in nb(c):
            if n not in seen: seen.add(n); q.append([n])
    while q:
        if time.time() - t0 > BUD: return None, 'budget'
        p = q.popleft()
        d2 = copy.deepcopy(d)
        for c in p:
            d2.glue(name, c); m, c2 = mirror(name, c); d2.glue(m, c2)
        if set(E(d2)) - base: continue
        if p[-1] in goal: return d2, f'path {len(p)}'
        if len(p) >= ML: continue
        for n in nb(p[-1]):
            if n not in seen: seen.add(n); q.append(p + [n])
    return None, 'no path'

for name in ('A0', 'A1', 'A2'):
    d2, why = join(d, name)
    print(name, 'pieces', len(pieces(d.bodies[name])), why, '%.1fs' % (time.time() - t0), flush=True)
    if d2 is not None: d = d2
pickle.dump(d, open(f'{tag}_nocon.pkl', 'wb'))
L = d.loads()
print({n: (len(B.cells), len(pieces(B))) for n, B in d.bodies.items()}, 'max load', max(v[0] + v[1] for v in L.values()),
      'errors', len(d.check()))
