import sys, time
from amap import *
from scan_delta import kit
from join import errs
for a in sys.argv[1:]:
    delta = tuple(int(v) for v in a.split(','))
    t = kit(delta)
    e, d = errs(t, delta, 5)
    if e: print(delta, 'base errs', e[:2]); continue
    ok, tt = allowed(t, delta)
    out = steiner(t, ok)
    if out is None: print(delta, 'no join', round(tt, 2)); continue
    e, d = errs(out, delta, 7)
    print(delta, 'cells', len(out), 'errs', len(e), 't', round(tt, 2), flush=True)
