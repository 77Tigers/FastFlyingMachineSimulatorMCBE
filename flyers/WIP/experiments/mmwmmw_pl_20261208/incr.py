"""incremental connectivity: connect_only grows group by group, each solve hinted with the previous solution.
python incr.py LAYOUT L T groups(A1+B1,A0+B0,A2+B2) [nosym]"""
import sys, pickle, pathlib, subprocess, time
import layouts
from route2 import Router2
name, Lfix, T = sys.argv[1], int(sys.argv[2]), float(sys.argv[3])
groups = [g.split('+') for g in sys.argv[4].split(',')]
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
conn, hint, t0 = [], None, time.time()
for g in groups:
    conn += g
    spec = getattr(layouts, name)(); spec['connect_only'] = list(conn)
    if 'nosym' in sys.argv: spec.pop('sym', None)
    r = Router2(spec)
    r.feasibility = 'feas' in sys.argv
    if hint:
        for k, v in hint.items():
            if k in r.R: r.m.AddHint(r.R[k], v)
    L = r.solve(time=T, workers=16, L_fix=Lfix, hint=hint and {k: v for k, v in hint.items() if k in r.G})
    print('connected', conn, r.status, L, f'{time.time()-t0:.0f}s', flush=True)
    if L is None: sys.exit()
    d = r.design(); d.report()
    hint = {k: r.sol.Value(v) for k, v in r.G.items()}
    hint.update({k: r.sol.Value(v) for k, v in r.R.items() if not isinstance(v, int)})
d = r.design(); errs = d.check(); print('checker errors', len(errs), errs[:5]); mx = d.report()
pickle.dump(d, open(f'out/{name}_incr_L{mx}.pkl', 'wb'))
for t in range(6):
    fp = pathlib.Path('out') / f'{name}_incr_L{mx}_s{t}.flyer'; d.to_flyer(t, limit=mx).save(fp)
    res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
    print('sim', t, ' '.join(w for w in res.stdout.split() if w.startswith(('distance', 'extension_failures'))), flush=True)
