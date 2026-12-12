import sys, time
from join import *
def kit(delta):
    o1 = victim_rel(delta, 1); om = victim_rel(delta, -1)
    at = lambda o, dx, col: (o[0] + dx, o[1] + col[0], o[2] + col[1])
    t = dict(CORE)
    t.update({at(o1, -3, (1, 0)): G, at(o1, -3, (0, 1)): G, at(o1, 2, (1, 1)): G, at(o1, 3, (-1, 0)): OBS(2)})
    t.update({at(om, -1, (1, 1)): G, at(om, 3, (0, 0)): G})
    return t
if __name__ == '__main__':
    T = time.time()
    res = []
    cands = [tuple(int(v) for v in a.split(',')) for a in sys.argv[1:]]
    for delta in cands:
        t = kit(delta)
        if len(t) < 10: continue
        out, e = join(t, delta, budget=1.5)
        if out:
            e2, d = errs(out, delta)
            L = d.loads(); mx = 0
            res.append((len(out), delta))
            print(delta, 'cells', len(out), 'errs', len(e2), flush=True)
        else:
            print(delta, 'fail', e[:2], flush=True)
    print('time', time.time() - T)
