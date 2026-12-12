"""flow-connectivity route of LAYOUT hinted with a flyer's glue (+ saved lazy cuts if present).
python hintflow.py LAYOUT FLYER L_fix T [cutsfile]"""
import sys, pickle, pathlib, subprocess
import layouts
from route2 import Router2
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[4] / 'tools'))
from flyer_to_spacetime import design_from_flyer
name, fl, Lfix, T = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4])
spec = getattr(layouts, name)()
if len(sys.argv) > 5: spec['cuts'], spec['rcuts'] = pickle.load(open(sys.argv[5], 'rb'))
r = Router2(spec)
d0 = design_from_flyer(fl, 6)[0]
hint = {}
for (b, c), v in r.G.items():
    hint[b, c] = 1 if d0.bodies[b].cells.get(c, ('',))[0] == 'G' else 0
for (b, c), v in r.R.items(): r.m.AddHint(v, 1 if d0.bodies[b].cells.get(c, ('',))[0] == 'R' else 0)
L = r.solve(time=T, workers=16, L_fix=Lfix, hint=hint)
print(r.status, L, flush=True)
if L is None: sys.exit()
d = r.design(); errs = d.check(); print('checker errors', len(errs), errs[:5]); mx = d.report()
out = pathlib.Path('out'); pickle.dump(d, open(out / f'{name}_hf_L{mx}.pkl', 'wb'))
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
for t0 in range(6):
    fp = out / f'{name}_hf_L{mx}_s{t0}.flyer'; d.to_flyer(t0, limit=mx).save(fp)
    res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
    print('sim', t0, res.stdout.strip().replace('\n', ' | ')[:240], flush=True)
