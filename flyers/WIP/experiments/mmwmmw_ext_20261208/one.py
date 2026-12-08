"""One config: build kit for delta/variant/obs-col, allowed map, Steiner join, report. Must finish < 5 s."""
import sys, time, pickle
T = time.time()
sys.argv, args = sys.argv[:1], sys.argv[1:]
src = open('scan3.py').read().split("cands = []")[0]
exec(src)
from amap import allowed, steiner
delta = tuple(int(v) for v in args[0].split(',')); var = args[1]; oc = int(args[2])
t = build_kit(delta, var, oc)
e, d = errs(t, delta, 5)
print('kit cells', len(t), 'base errs', e[:3])
if not e:
    ok, tt = allowed(t, delta)
    out = steiner(t, ok)
    if out is None: print('no join', round(time.time() - T, 2))
    else:
        e, d = errs(out, delta, 7)
        print('cells', len(out), 'errs', e[:3], round(time.time() - T, 2))
        d.report()
        pickle.dump((delta, var, oc, out), open(f'out_{args[0]}_{var}_{oc}.pkl', 'wb'))
