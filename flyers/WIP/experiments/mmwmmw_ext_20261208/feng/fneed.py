"""Which (piston, slot) carrier needs of a skeleton have no single-cell candidate in the box (and which bodies could)."""
import sys, pathlib, pickle, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime_route import candidates
d = pickle.load(open(sys.argv[1], 'rb'))
box = tuple(tuple(map(int, sys.argv[i:i + 2])) for i in (2, 4, 6)) if len(sys.argv) > 7 else ((-4, 5), (-1, 7), (-1, 7))
t = time.time()
need = sorted({(e[2], e[1]) for e in d.check() if e[0] == 'no_carrier'})
cov = {}
for b in d.bodies:
    for (bb, p), got in candidates(d, b, box, ignore=('no_carrier', 'power')).items():
        for g in got: cov.setdefault(g, set()).add(bb)
miss = [n for n in need if n not in cov]
print('needs', len(need), 'uncovered', len(miss), 'time %.1f' % (time.time() - t))
for n in miss: print('  ', n)
