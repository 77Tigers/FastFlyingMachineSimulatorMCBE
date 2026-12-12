"""two-phase routing: phase 1 picks lanes with some groups off, phase 2 fixes lanes and routes fully.
python phase.py LAYOUT OFF1(comma) T1 T2 [rounds]"""
import sys, pickle, pathlib, subprocess
import layouts
from route2 import Router2
name, off1, T1, T2 = sys.argv[1], [x for x in sys.argv[2].split(',') if x], float(sys.argv[3]), float(sys.argv[4])
rounds = int(sys.argv[5]) if len(sys.argv) > 5 else 5
nogoods = []
exe = pathlib.Path(__file__).resolve().parents[4] / 'target' / 'release' / 'fastflyer-research'
for rd in range(rounds):
    spec = getattr(layouts, name)(); spec['off'] = off1
    r1 = Router2(spec)
    for ng in nogoods:
        lits = [a['U'] for a in r1.alts if (a['body'], a['role'], a['c']) in ng]
        r1.m.AddBoolOr([l.Not() for l in lits])
    L1 = r1.solve(time=T1)
    print('round', rd, 'phase1', r1.status, L1, flush=True)
    if L1 is None: break
    lanes = {(a['body'], a['role']): a['c'] for a in r1.alts if r1.sol.Value(a['U'])}
    print(' lanes', lanes, flush=True)
    spec = getattr(layouts, name)()
    for (b, role), c in lanes.items():
        f, _ = spec['bodies'][b]['roles'][role]
        spec['bodies'][b]['roles'][role] = (f, [c])
    r2 = Router2(spec)
    L2 = r2.solve(time=T2)
    print(' phase2', r2.status, L2, flush=True)
    if L2 is None:
        nogoods.append(set((b, role, c) for (b, role), c in lanes.items()))
        continue
    d = r2.design()
    errs = d.check(); print(' checker errors', len(errs), errs[:5])
    d.report()
    out = pathlib.Path('out'); out.mkdir(exist_ok=True)
    pickle.dump((d, lanes), open(out / f'{name}_L{L2}.pkl', 'wb'))
    for t0 in range(6):
        fp = out / f'{name}_L{L2}_s{t0}.flyer'
        d.to_flyer(t0, limit=L2).save(fp)
        res = subprocess.run([str(exe), 'measure', str(fp), '600'], capture_output=True, text=True)
        print(' sim', t0, res.stdout.strip().replace('\n', ' | ')[:200], flush=True)
    break
