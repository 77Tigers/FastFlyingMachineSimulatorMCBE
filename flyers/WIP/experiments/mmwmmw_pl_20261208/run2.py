"""driver: python run2.py LAYOUT SECONDS [L_fix]  -> out/LAYOUT_L*.{pkl,flyer}, checker + sim summary"""
import sys, pathlib, pickle, subprocess, json
from route2 import Router2, word, hopper_roles, box_cells
import layouts

name = sys.argv[1]; secs = float(sys.argv[2]); Lfix = int(sys.argv[3]) if len(sys.argv) > 3 else None
spec = getattr(layouts, name)()
r = Router2(spec)
L = r.solve(time=secs, workers=15, L_fix=Lfix)
print('status', r.status, 'L', L, flush=True)
if L is None: sys.exit(0)
d = r.design()
errs = d.check()
print('checker errors', len(errs))
for e in errs[:20]: print(' ', e)
d.report()
for b in d.bodies.values(): print(b.name, len(b.cells), sorted(b.cells.items()))
for p in d.pistons: print(p.name, p.f, p.P)
out = pathlib.Path('out'); out.mkdir(exist_ok=True)
pickle.dump(d, open(out / f'{name}_L{L}.pkl', 'wb'))
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
for t0 in range(6):
    fp = out / f'{name}_L{L}_s{t0}.flyer'
    d.to_flyer(t0, limit=L).save(fp)
    res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
    print(t0, res.stdout.strip().replace('\n', ' | ')[:300], flush=True)
