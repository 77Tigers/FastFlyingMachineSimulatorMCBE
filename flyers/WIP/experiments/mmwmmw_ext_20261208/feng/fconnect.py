"""Connect every body of a design greedily: join glue components by the shortest checker-clean path (BFS in a box,
power errors ignored).  usage: python fconnect.py IN.pkl OUT.pkl [maxlen] [--deadline S]"""
import sys, pathlib, pickle, copy, time
from collections import deque
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime import nb
def E(d): return {repr(e) for e in d.check() if e[0] != 'power'}
def comps(b):
    g = {c for c, k in b.cells.items() if k[0] == 'G'}; out = []
    while g:
        s = g.pop(); comp = {s}; q = [s]
        while q:
            c = q.pop()
            for n in nb(c):
                if n in g: g.remove(n); comp.add(n); q.append(n)
        out.append(comp)
    return sorted(out, key=len, reverse=True)
ALLOWED = None
def join(d, name, src, dst, base, maxlen, dl):
    b = d.bodies[name]; occ = set(b.cells); seen = set(occ); q = deque()
    goal = {n for c in dst for n in nb(c)} - occ
    for c in src:
        for n in nb(c):
            if n not in seen and (ALLOWED is None or ALLOWED(name, n)): seen.add(n); q.append([n])
    while q and time.time() < dl:
        p = q.popleft()
        d2 = copy.deepcopy(d)
        for c in p: d2.glue(name, c)
        if E(d2) - base: continue
        if p[-1] in goal: return d2, p
        if len(p) >= maxlen: continue
        for n in nb(p[-1]):
            if n not in seen and (ALLOWED is None or ALLOWED(name, n)): seen.add(n); q.append(p + [n])
    return None, None
if __name__ == '__main__':
    a = [x for x in sys.argv[1:] if not x.startswith('--')]
    if '--regions' in sys.argv:
        import feng3; ALLOWED = feng3.allowed
    d = pickle.load(open(a[0], 'rb')); ml = int(a[2]) if len(a) > 2 else 6
    dl = time.time() + (float(sys.argv[sys.argv.index('--deadline') + 1]) if '--deadline' in sys.argv else 4.5)
    ok = True
    only = sys.argv[sys.argv.index('--body') + 1].split(',') if '--body' in sys.argv else list(d.bodies)
    for name in only:
        while True:
            cs = comps(d.bodies[name])
            if len(cs) <= 1: break
            base = E(d)
            d2, p = join(d, name, cs[0], set().union(*cs[1:]), base, ml, dl)
            if d2 is None: print(name, 'stuck with', len(cs), 'components'); ok = False; break
            d = d2; print(name, 'joined with', len(p))
    print('connected', ok)
    from collections import Counter
    print(Counter(e[0] for e in d.check())); d.report()
    pickle.dump(d, open(a[1], 'wb'))
