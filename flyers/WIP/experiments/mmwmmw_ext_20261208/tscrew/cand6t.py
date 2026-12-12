"""Carrier candidates (spacetime_route.candidates) of one body in x-chunks, merged into SRC_cand.pkl.  Each run < 5 s.
usage: python cand6t.py SRC.pkl BODY PART NPARTS [--margin 2]"""
import sys, pickle, time, pathlib, os
ROOT = pathlib.Path(__file__).resolve().parents[5]
sys.path.insert(0, str(ROOT / 'tools'))
from spacetime_route import candidates
t0 = time.time(); a = sys.argv; src, b, pi, pn = a[1], a[2], int(a[3]), int(a[4])
m = int(a[a.index('--margin') + 1]) if '--margin' in a else 2
d = pickle.load(open(src, 'rb'))
pts = [c for B in d.bodies.values() for c in B.cells] + [p.P[t] for p in d.pistons for t in range(6)]
box = [(min(c[i] for c in pts) - m, max(c[i] for c in pts) + m) for i in range(3)]
xs = list(range(box[0][0], box[0][1] + 1)); xs = xs[pi * len(xs) // pn:(pi + 1) * len(xs) // pn]
out = f'{src[:-4]}_cand.pkl'
cand = pickle.load(open(out, 'rb')) if os.path.exists(out) else {}
c = candidates(d, b, ((xs[0], xs[-1]), box[1], box[2]))
cand.update(c); pickle.dump(cand, open(out, 'wb'))
print(b, pi, pn, 'x', xs[0], xs[-1], 'new', len(c), 'useful', sum(1 for v in c.values() if v), 'total', len(cand), '%.1fs' % (time.time() - t0))
