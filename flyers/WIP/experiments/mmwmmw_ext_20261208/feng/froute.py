"""Route a front-engine skeleton: glue for connectivity + carriers (tools/spacetime_route.py), power ignored here.
usage: python froute.py IN.pkl OUT.pkl [budget] [box: x0 x1 y0 y1 z0 z1] [--minload] [--maxload N]"""
import sys, pathlib, pickle, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime_route import route
a = [x for x in sys.argv[1:] if not x.startswith('--')]
d = pickle.load(open(a[0], 'rb'))
bud = float(a[2]) if len(a) > 2 else 4.0
bx = tuple(map(int, a[3:9])) if len(a) >= 9 else (-4, 5, -1, 4, -1, 4)
box = ((bx[0], bx[1]), (bx[2], bx[3]), (bx[4], bx[5]))
ml = int(sys.argv[sys.argv.index('--maxload') + 1]) if '--maxload' in sys.argv else None
t = time.time()
sol = route(d, {b: box for b in d.bodies}, budget=bud, ignore=('no_carrier', 'power'), conn='lazy',
            minload='--minload' in sys.argv, maxload=ml, verbose='-v' in sys.argv)
print('routed', sol is not None, 'time %.1f' % (time.time() - t))
if sol:
    for b, cells in sol.items():
        for c in cells: d.glue(b, c)
    from collections import Counter
    e = d.check(); print(Counter(x[0] for x in e)); d.report()
    pickle.dump(d, open(a[1], 'wb'))
