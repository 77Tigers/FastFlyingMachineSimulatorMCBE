"""Route an open chain built by cx.py: phase 1 without connectivity (min load), phase 2 connected within R of phase 1.
python cxr.py N [R] [CAP]   env NB (phase-1 budget), MINLOAD, MAXLOAD, FIRST, LAZY, V, TCAP (tower cell cap)"""
import sys, os, time, json, collections, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptp'))
from gen2 import build, comps, man, route
T0 = time.time()
N = int(sys.argv[1]); R = int(sys.argv[2]) if len(sys.argv) > 2 else 2; cap = int(sys.argv[3]) if len(sys.argv) > 3 else 30
geom, TWW, cand = pickle.load(open(f'cx{N}_cand.pkl', 'rb'))
TMAT = json.loads(os.environ.get('TMAT', '{"TA": "H", "TB": "H"}'))
def design():
    d = build(geom)
    for t, w in TWW.items(): d.body(t, w, TMAT[t])
    return d
d = design()
ML = int(os.environ.get('MAXLOAD', 0)) or None
sol = route(d, {}, budget=float(os.environ.get('NB', 2.0)), conn=False, cand=cand, verbose=bool(os.environ.get('V')),
            minload=bool(os.environ.get('MINLOAD')), maxload=ML)
if not sol: print('nocon none', '%.1fs' % (time.time() - T0)); sys.exit()
L = d.loads()
print('nocon', {b: len(B.cells) for b, B in d.bodies.items()}, 'load', {b: max(v[0] + v[1] for k, v in L.items() if k[0] == b) for b in d.bodies}, '%.1fs' % (time.time() - T0), flush=True)
if os.environ.get('NOCON'): pickle.dump(d, open(f'cx{N}_nocon.pkl', 'wb')); sys.exit()
sub = {(b, c): v for (b, c), v in cand.items() if min([man(c, q) for q in list(sol[b]) + list(d.bodies[b].cells)] or [99]) <= R}
d2 = design()
# towers have no fixed cell: seed each with its phase-1 cell nearest the tail
for t in TWW:
    if sol[t]:
        d2.bodies[t].cells[sol[t][0]] = ('G',); sub = {k: v for k, v in sub.items() if k != (t, sol[t][0])}
TC = int(os.environ.get('TCAP', 30))
sol2 = route(d2, {}, budget=max(0.5, 4.8 - (time.time() - T0)), conn='lazy' if os.environ.get('LAZY') else True, cand=sub,
             caps={b: (TC if b.startswith('T') else cap) for b in d2.bodies}, verbose=bool(os.environ.get('V')), hint=sol,
             first=bool(os.environ.get('FIRST')), minload=bool(os.environ.get('MINLOAD')), maxload=ML)
if not sol2: print('route none', '%.1fs' % (time.time() - T0)); sys.exit()
L = d2.loads(); cc = comps(d2)
print('route', {b: len(B.cells) for b, B in d2.bodies.items()}, 'load', {b: max(v[0] + v[1] for k, v in L.items() if k[0] == b) for b in d2.bodies},
      collections.Counter(x[0] for x in d2.check()), 'comps', cc, '%.1fs' % (time.time() - T0))
pickle.dump(d2, open(f'cx{N}_r.pkl', 'wb'))
