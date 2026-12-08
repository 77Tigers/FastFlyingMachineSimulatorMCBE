"""lazy connectivity: route without the flow model, cut disconnected glue components, repeat.
python lazy.py LAYOUT L_fix T_iter MAX_ITERS"""
import sys, pickle, pathlib, subprocess, collections, time
import layouts
from route2 import Router2, nb
name, Lfix, T, iters = sys.argv[1], int(sys.argv[2]), float(sys.argv[3]), int(sys.argv[4])
FEAS = len(sys.argv) > 5 and sys.argv[5] == 'feas'
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
cuts, rcuts, hint = [], [], None
cutfile = pathlib.Path('out') / f'{name}_L{Lfix}_cuts.pkl'
if cutfile.exists(): cuts, rcuts = pickle.load(open(cutfile, 'rb')); print('loaded cuts', len(cuts), len(rcuts), flush=True)
t0 = time.time()
for it in range(iters):
    spec = getattr(layouts, name)(); spec['off'] = ['connect']; spec['cuts'] = cuts; spec['rcuts'] = rcuts
    r = Router2(spec)
    r.feasibility = FEAS
    L = r.solve(time=T, workers=15, L_fix=Lfix, hint=hint)
    if L is None:
        print(it, r.status, flush=True); break
    s = r.sol
    hint = {k: s.Value(v) for k, v in r.G.items()}
    new = 0
    for b in r.B:
        glue = {c for c in r.cells[b] if s.Value(r.G[b, c])}
        root = r.B[b].get('root')
        if root is None:
            root = next(a['c'] for a in r.alts if a['body'] == b and a['role'] == 'Pa' and s.Value(a['U']))
        root = tuple(root)
        seen, comps = set(), []
        for c in glue:
            if c in seen: continue
            comp, st = set(), [c]
            seen.add(c)
            while st:
                x = st.pop(); comp.add(x)
                for q in nb(x):
                    if q in glue and q not in seen: seen.add(q); st.append(q)
            comps.append(comp)
        R = next(cp for cp in comps if root in cp)
        NR = sorted({q for c in R for q in nb(c) if q in r.cells[b] and q not in R})
        for comp in comps:
            if root in comp: continue
            N = {q for c in comp for q in nb(c) if q in r.cells[b] and q not in comp}
            cuts.append((b, sorted(comp), sorted(N))); new += 1
            # root-boundary cut; for a free root the cut also holds when Pa's contact lies outside R
            rcuts.append((b, sorted(comp), NR, sorted(R))); new += 1
    pickle.dump((cuts, rcuts), open(cutfile, 'wb'))
    pickle.dump(r.design(), open(pathlib.Path('out') / f'{name}_L{Lfix}_last.pkl', 'wb'))
    print(it, 'L', L, 'cells', sum(s.Value(v) for v in r.IT.values()), 'new cuts', new, 'total', len(cuts), f'{time.time()-t0:.0f}s', flush=True)
    if new == 0:
        d = r.design()
        errs = d.check(); print('checker errors', len(errs), errs[:6])
        d.report()
        out = pathlib.Path('out'); out.mkdir(exist_ok=True)
        pickle.dump(d, open(out / f'{name}_L{L}.pkl', 'wb'))
        for t0_ in range(6):
            fp = out / f'{name}_L{L}_s{t0_}.flyer'
            d.to_flyer(t0_, limit=L).save(fp)
            res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
            print('sim', t0_, res.stdout.strip().replace('\n', ' | ')[:240], flush=True)
        break
