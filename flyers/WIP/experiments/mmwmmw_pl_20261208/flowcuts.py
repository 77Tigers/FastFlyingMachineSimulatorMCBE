"""full flow connectivity + accumulated lazy cuts (strengthening), feasibility at L_fix.
python flowcuts.py LAYOUT L_fix SECONDS [cutfile]"""
import sys, pickle, pathlib, subprocess
import layouts
from route2 import Router2
name, Lfix, T = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
cutfile = pathlib.Path(sys.argv[4]) if len(sys.argv) > 4 else pathlib.Path('out') / f'{name}_L{Lfix}_cuts.pkl'
spec = getattr(layouts, name)()
if cutfile.exists():
    spec['cuts'], spec['rcuts'] = pickle.load(open(cutfile, 'rb')); print('cuts', len(spec['cuts']), flush=True)
r = Router2(spec); r.feasibility = True
L = r.solve(time=T, workers=16, L_fix=Lfix)
print('status', r.status, L, flush=True)
if L is not None:
    d = r.design(); errs = d.check(); print('checker errors', len(errs), errs[:6]); mx = d.report()
    out = pathlib.Path('out'); pickle.dump(d, open(out / f'{name}_flow_L{mx}.pkl', 'wb'))
    exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
    for t0 in range(6):
        fp = out / f'{name}_flow_L{mx}_s{t0}.flyer'; d.to_flyer(t0, limit=mx).save(fp)
        res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
        print('sim', t0, ' '.join(w for w in res.stdout.split() if w.startswith(('distance', 'extension_failures'))), flush=True)
