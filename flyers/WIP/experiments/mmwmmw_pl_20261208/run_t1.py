import sys, pathlib
from route import Router, cp_model
from tower1 import skeleton
import tower1
kw = eval(sys.argv[2]) if len(sys.argv) > 2 else {}
sk = skeleton(**kw)
r = Router(sk)
L = r.solve(time=float(sys.argv[1]), workers=14, log=False)
print('status', r.status, 'L', L, flush=True)
if L is not None:
    d = r.design()
    errs = d.check_all(limit=60)
    print('checker errors', len(errs))
    for e in errs[:20]: print(' ', e)
    d.report()
    out = pathlib.Path('out'); out.mkdir(exist_ok=True)
    tag = sys.argv[3] if len(sys.argv) > 3 else 't1'
    for t0 in range(6):
        d.to_flyer(t0, limit=L).save(out / f'{tag}_L{L}_s{t0}.flyer')
    import pickle
    pickle.dump(d, open(out / f'{tag}_L{L}.pkl', 'wb'))
