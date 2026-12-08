"""block-coordinate routing: free one group of bodies (with flow connectivity), fix the rest to a start design.
python coord.py LAYOUT START.pkl L_fix T ROUNDS [groups like A0+B0,A1+B1,A2+B2]"""
import sys, pickle, pathlib, subprocess, time
import layouts
from route2 import Router2, nb
name, start, Lfix, T, rounds = sys.argv[1], sys.argv[2], int(sys.argv[3]), float(sys.argv[4]), int(sys.argv[5])
d = pickle.load(open(start, 'rb'))
groups = [g.split('+') for g in sys.argv[6].split(',')] if len(sys.argv) > 6 else [[b] for b in d.bodies]
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'

def ncomp(cells):
    gs = {c for c, k in cells.items() if k[0] == 'G'}
    seen, n = set(), 0
    for c0 in gs:
        if c0 in seen: continue
        n += 1; seen.add(c0); st = [c0]
        while st:
            x = st.pop()
            for q in nb(x):
                if q in gs and q not in seen: seen.add(q); st.append(q)
    return n

def fix_body(r, b, cells):
    m = r.m
    for c in r.cells[b]:
        k = cells.get(c, ('',))
        m.Add(r.G[b, c] == (1 if k[0] == 'G' else 0))
        if (b, c) in r.R: m.Add(r.R[b, c] == (1 if k[0] == 'R' else 0))
        for dd in r.obs_dirs:
            if (b, c, dd) in r.O: m.Add(r.O[b, c, dd] == (1 if k[0] == 'O' and k[1] == dd else 0))

t0 = time.time()
for rd in range(rounds):
    comps = {b: ncomp(d.bodies[b].cells) for b in d.bodies}
    print('round', rd, 'components', comps, flush=True)
    todo = [g for g in groups if any(comps[b] > 1 for b in g)] or []
    if not todo: break
    for g in todo + [x for x in groups if x not in todo]:
        spec = getattr(layouts, name)(); spec['connect_only'] = g
        r = Router2(spec)
        for b in d.bodies:
            if b not in g: fix_body(r, b, d.bodies[b].cells)
        hint = {(b, c): (1 if d.bodies[b].cells.get(c, ('',))[0] == 'G' else 0) for (b, c) in r.G if b in g}
        L = r.solve(time=T, workers=16, L_fix=Lfix, hint=hint)
        print('  free', g, r.status, L, f'{time.time()-t0:.0f}s', flush=True)
        if L is None: continue
        d = r.design()
        comps = {b: ncomp(d.bodies[b].cells) for b in d.bodies}
        print('   components', comps, flush=True)
        if all(v == 1 for v in comps.values()): break
    pickle.dump(d, open(f'out/{name}_coord_last.pkl', 'wb'))
    if all(ncomp(d.bodies[b].cells) == 1 for b in d.bodies):
        errs = d.check(); print('checker errors', len(errs), errs[:5]); mx = d.report()
        pickle.dump(d, open(f'out/{name}_coord_L{mx}.pkl', 'wb'))
        for t in range(6):
            fp = pathlib.Path('out') / f'{name}_coord_L{mx}_s{t}.flyer'; d.to_flyer(t, limit=mx).save(fp)
            res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
            print('sim', t, ' '.join(w for w in res.stdout.split() if w.startswith(('distance', 'extension_failures'))), flush=True)
        break
