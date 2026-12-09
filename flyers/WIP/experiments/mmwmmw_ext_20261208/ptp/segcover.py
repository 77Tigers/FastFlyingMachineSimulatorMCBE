"""Generic carry segments for mmwmmw rings: piston with victim class v fires at f (frozen f, f+1); carrier class
k = v + rel moves at slots != k mod 3.  Contact intervals end at slots where exactly one of them moves."""
import itertools, sys
def moves_body(k, s): return s % 3 != k % 3
def segs(v, f, rel):
    k = v + rel
    pm = lambda u: u % 6 not in (0, 1)
    cm = lambda u: moves_body(k, f + u)
    X = [u for u in range(6) if pm(u) != cm(u)]
    out = []
    for i, x in enumerate(X):
        nxt = X[(i + 1) % len(X)]
        iv = []; u = (x + 1) % 6
        while True:
            iv.append(u)
            if u == nxt: break
            u = (u + 1) % 6
        c = tuple(u for u in iv if pm(u) and cm(u))
        if c: out.append(c)
    return out
def kinds(fires):
    """fires: list of (name, fire offset from victim class c) per body; returns options per piston type."""
    res = {}
    for name, df in fires:
        opts = []
        for rel in (0, 1, -1):
            for sg in segs(0, df, rel): opts.append((rel, sg))
        res[name] = (df, opts)
    return res
def best(fires, show=8):
    K = kinds(fires); allc = {}
    for name, (df, opts) in K.items():
        cv = []
        for r in range(1, 5):
            for c in itertools.combinations(opts, r):
                cov = [u for _, s in c for u in s]
                if set(cov) == {2, 3, 4, 5}: cv.append(c)
        allc[name] = cv
        print(name, 'fire c+%d' % df, 'segments', opts)
    names = list(allc); out = []
    for combo in itertools.product(*[allc[n] for n in names]):
        load = [0] * 6
        for n, c in zip(names, combo):
            df = K[n][0]
            for rel, sg in c:
                # body class 0 carries piston of victim class -rel (shift so carrier is class 0)
                for u in sg: load[(df - rel + u) % 6] += 1
        mv = [s for s in range(6) if s % 3 != 0]
        out.append((max(load[s] for s in mv), [load[s] for s in mv], combo))
    out.sort(key=lambda r: r[0])
    for r in out[:show]: print(r[0], r[1], r[2])
    print('min max riders', out[0][0], 'of', len(out))
print('push-then-pull (pusher a, sticky b fire c+1; runs at c+1 and c+4)')
best([('Pa', 1), ('Pb', 1), ('Qa', 4), ('Qb', 4)], 4)
print('\npush-push (A at c+1 and c+4, B at c+2 and c+5)')
best([('A1', 1), ('B1', 2), ('A2', 4), ('B2', 5)], 12)

def loadof(spec):
    load = [0] * 6
    for df, c in spec:
        for rel, sg in c:
            for u in sg: load[(df - rel + u) % 6] += 1
    return [load[s] for s in range(6) if s % 3 != 0]
A = ((0, (3, 4)), (1, (2,)), (1, (4, 5))); B = ((0, (2, 3)), (0, (5,)), (1, (3, 4)))
print('\npush-push owner+succ only:', loadof([(1, A), (2, B), (4, A), (5, B)]))
A2 = ((0, (3, 4)), (1, (2,)), (1, (4, 5)))
print('push-then-pull owner+succ only:', loadof([(1, A2), (1, A2), (4, A2), (4, A2)]))
# owner-only riders per slot (cost-free carriers in own K column)
for nm, sp in (('pp A', [(1, ((0, (3, 4)),)), (4, ((0, (3, 4)),))]), ('pp B', [(2, ((0, (2, 3)), (0, (5,)))), (5, ((0, (2, 3)), (0, (5,))))])):
    print(nm, 'owner part', loadof(sp))
