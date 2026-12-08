"""master/sub search: master = route2 without connectivity (min cells at load <= Lm); sub = lanes fixed, lazy
connectivity cuts at load <= Ls.  Failed lane sets become no-goods.
python bend.py LAYOUT Lm Ls TM TS ROUNDS"""
import sys, pickle, pathlib, subprocess, time
import layouts
from route2 import Router2, nb
name, Lm, Ls, TM, TS, rounds = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5]), int(sys.argv[6])
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
nogoods = []
t00 = time.time()

def components(r, s, b, root):
    glue = {c for c in r.cells[b] if s.Value(r.G[b, c])}
    seen, comps = set(), []
    for c in glue:
        if c in seen: continue
        comp, st = set(), [c]; seen.add(c)
        while st:
            x = st.pop(); comp.add(x)
            for q in nb(x):
                if q in glue and q not in seen: seen.add(q); st.append(q)
        comps.append(comp)
    return comps

for rd in range(rounds):
    spec = getattr(layouts, name)(); spec['off'] = ['connect']
    r = Router2(spec)
    for ng in nogoods:
        lits = [a['U'] for a in r.alts if (a['body'], a['role'], a['kind'], a['c']) in ng]
        r.m.AddBoolOr([l.Not() for l in lits])
    L = r.solve(time=TM, workers=16, L_fix=Lm)
    if L is None: print('master', r.status, flush=True); break
    chosen = {(a['body'], a['role'], a['kind'], a['c']) for a in r.alts if r.sol.Value(a['U'])}
    print(f'round {rd} master L {L} cells {sum(r.sol.Value(v) for v in r.IT.values())} {time.time()-t00:.0f}s', flush=True)
    # sub: fix lanes, lazy cuts
    cuts, rcuts, hint, ok = [], [], {k: r.sol.Value(v) for k, v in r.G.items()}, False
    for it in range(60):
        spec2 = getattr(layouts, name)()
        for b, v in spec2['bodies'].items():
            for role in list(v['roles']):
                kinds = [k for (bb, rr, k, c) in chosen if bb == b and rr == role]
                cs = [c for (bb, rr, k, c) in chosen if bb == b and rr == role]
                f = v['roles'][role][0]
                v['roles'][role] = (f, cs, tuple(kinds))
                if kinds[0] == 'pull': v.setdefault('pull_cands', {})[role] = cs
            v['root'] = next(c for (bb, rr, k, c) in chosen if bb == b and rr == 'Pb')
        spec2['off'] = ['connect']; spec2['cuts'] = cuts; spec2['rcuts'] = rcuts
        r2 = Router2(spec2); r2.feasibility = False
        L2 = r2.solve(time=TS, workers=16, L_fix=Ls, hint=hint)
        if L2 is None: print(f'  sub it {it} {r2.status}', flush=True); break
        s = r2.sol; hint = {k: s.Value(v) for k, v in r2.G.items()}
        new = 0
        for b in r2.B:
            root = tuple(r2.B[b]['root'])
            comps = components(r2, s, b, root)
            R = next(cp for cp in comps if root in cp)
            NR = sorted({q for c in R for q in nb(c) if q in r2.cells[b] and q not in R})
            for comp in comps:
                if root in comp: continue
                N = {q for c in comp for q in nb(c) if q in r2.cells[b] and q not in comp}
                cuts.append((b, sorted(comp), sorted(N))); rcuts.append((b, sorted(comp), NR, sorted(R))); new += 1
        if new == 0:
            d = r2.design(); errs = d.check()
            print(f'  FOUND sub it {it}: checker errors {len(errs)}', errs[:4], flush=True)
            mx = d.report()
            out = pathlib.Path('out'); pickle.dump(d, open(out / f'{name}_bend_L{mx}.pkl', 'wb'))
            for t0 in range(6):
                fp = out / f'{name}_bend_L{mx}_s{t0}.flyer'; d.to_flyer(t0, limit=mx).save(fp)
                res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
                print('  sim', t0, ' '.join(w for w in res.stdout.split() if w.startswith(('distance', 'extension_failures'))), flush=True)
            ok = True; break
    if ok: break
    nogoods.append(chosen)
