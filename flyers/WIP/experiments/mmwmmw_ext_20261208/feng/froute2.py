"""Route in short runs: 'cand' step stores single-cell candidates (one run), 'route' step solves from them
(first feasible, lazy connectivity, warm start from the last answer).  Every run < 5 s.
usage: python froute2.py cand IN.pkl CAND.pkl [box x0 x1 y0 y1 z0 z1]
       python froute2.py route IN.pkl CAND.pkl OUT.pkl [budget] [--min] [--maxload N] [-v]"""
import sys, pathlib, pickle, time
HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[4] / 'tools'))
from spacetime_route import route, candidates
a = [x for x in sys.argv[1:] if not (x.startswith('--') or x == '-v')]
IG = ('no_carrier', 'power')
d = pickle.load(open(a[1], 'rb'))
t = time.time()
if a[0] == 'cand':
    bx = tuple(map(int, a[3:9])) if len(a) >= 9 else (-4, 5, -1, 7, -1, 7)
    box = ((bx[0], bx[1]), (bx[2], bx[3]), (bx[4], bx[5]))
    cand = {}
    for b in d.bodies: cand.update(candidates(d, b, box, ignore=IG))
    pickle.dump(cand, open(a[2], 'wb')); print('candidates', len(cand), 'time %.1f' % (time.time() - t))
else:
    cand = pickle.load(open(a[2], 'rb'))
    bud = float(a[4]) if len(a) > 4 else 4.0
    hint = None
    hp = pathlib.Path(a[3] + '.hint')
    if hp.exists(): hint = pickle.load(open(hp, 'rb'))
    ml = int(sys.argv[sys.argv.index('--maxload') + 1]) if '--maxload' in sys.argv else None
    mx = int(sys.argv[sys.argv.index('--maxadd') + 1]) if '--maxadd' in sys.argv else None
    if '--nohint' in sys.argv: hint = None
    sol = route(d, {}, budget=bud, ignore=IG, conn=('lazy' if '--lazy' in sys.argv else (False if '--noconn' in sys.argv else True)), cand=cand, first='--min' not in sys.argv,
                minload='--minload' in sys.argv, maxload=ml, hint=hint, maxadd=mx, verbose='-v' in sys.argv)
    print('routed', sol is not None, 'time %.1f' % (time.time() - t))
    if sol:
        pickle.dump(sol, open(hp, 'wb'))
        for b, cells in sol.items():
            for c in cells: d.glue(b, c)
        from collections import Counter
        e = d.check(); print(Counter(x[0] for x in e)); d.report()
        pickle.dump(d, open(a[3], 'wb'))
