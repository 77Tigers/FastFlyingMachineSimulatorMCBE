"""Coordinate descent on a routed open chain (cx.py / cxr.py): rip bodies B1,B2.. to their cores and re-route them with
the rest fixed.  Saves cx{N}_r.pkl if clean, connected and (max load of the ripped bodies, cells) improves.
python cxrip.py N B1,B2 [CAP]   env MINLOAD, MAXLOAD, V, ACCEPT"""
import sys, os, time, json, collections, pickle, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent / 'ptp'))
from gen2 import build, comps, route
T0 = time.time()
N = int(sys.argv[1]); bs = sys.argv[2].split(','); cap = int(sys.argv[3]) if len(sys.argv) > 3 else 30
geom, TWW, cand = pickle.load(open(f'cx{N}_cand.pkl', 'rb'))
d = pickle.load(open(f'cx{N}_r.pkl', 'rb'))
core = build(geom)
def mload(d, bb):
    L = d.loads(); return max(v[0] + v[1] for (b, t), v in L.items() if b in bb)
before = (mload(d, bs), sum(len(d.bodies[b].cells) for b in bs)); old = {b: dict(d.bodies[b].cells) for b in bs}
for b in bs:
    if b.startswith('T'):   # keep one seed cell (the first glue cell) of a tower
        seed = sorted(old[b])[0]; d.bodies[b].cells = {seed: ('G',)}
    else: d.bodies[b].cells = dict(core.bodies[b].cells)
sub = {k: v for k, v in cand.items() if k[0] in bs and k[1] not in d.bodies[k[0]].cells}
ML = int(os.environ.get('MAXLOAD', 0)) or None
sol = route(d, {}, budget=max(0.5, 4.8 - (time.time() - T0)), conn=bs, cand=sub, caps={b: cap for b in bs}, verbose=bool(os.environ.get('V')),
            hint={b: [c for c in old[b] if c not in d.bodies[b].cells] for b in bs}, minload=bool(os.environ.get('MINLOAD')), maxload=ML)
if not sol: print('no route %.1fs' % (time.time() - T0)); sys.exit()
after = (mload(d, bs), sum(len(d.bodies[b].cells) for b in bs)); cc = comps(d)
ok = not d.check() and all(v == 1 for v in cc.values())
print(bs, 'load,cells', before, '->', after, 'ok', ok, {b: len(d.bodies[b].cells) for b in d.bodies}, '%.1fs' % (time.time() - T0))
if ok and (after < before or os.environ.get('ACCEPT')):
    pickle.dump(d, open(f'cx{N}_r.pkl', 'wb')); L = d.loads()
    print('saved; loads', {b: max(v[0] + v[1] for k, v in L.items() if k[0] == b) for b in d.bodies})
