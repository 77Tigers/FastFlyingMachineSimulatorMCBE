"""Carriers only (no connectivity) for the screw: spacetime_route.route over the cached candidates, minload.
usage: python route6t.py SRC.pkl OUT.pkl [--budget 4.3] [--cap N]"""
import sys, pickle, time, pathlib, collections
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime_route import route
import spacetime_join as J
t0 = time.time(); a = sys.argv; src, out = a[1], a[2]
BUD = float(a[a.index('--budget') + 1]) if '--budget' in a else 4.3
d = pickle.load(open(src, 'rb')); cand = pickle.load(open(f'{src[:-4]}_cand.pkl', 'rb'))
cand = {k: v for k, v in cand.items() if v}   # only cells that carry something
sol = route(d, {}, budget=max(0.5, BUD - (time.time() - t0)), conn=False, cand=cand, minload=True, verbose=False,
            **({'maxload': int(a[a.index('--cap') + 1])} if '--cap' in a else {}))
if not sol: print('no solution', '%.1fs' % (time.time() - t0)); sys.exit()
cells, ml, ne = J.summary(d)
print(cells, 'maxload', ml, collections.Counter(x[0] for x in d.check()), '%.1fs' % (time.time() - t0))
pickle.dump(d, open(out, 'wb'))
