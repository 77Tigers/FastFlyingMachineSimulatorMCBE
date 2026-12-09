"""Give a body its own drive: one piston per move slot (push fired t, or sticky fired t-1), then carriers and power
for each new piston from small additions (1-2 glue cells, an RB or an observer) to existing bodies.
Greedy, checker-driven (tools/spacetime.py).  Usage: python drive.py IN.pkl BODY [OUT.pkl] [--budget SEC]"""
import sys, pickle, pathlib, copy, time, itertools
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from spacetime import nb, sx, DIRS

def E(d):
    return {repr(e): e for e in d.check()}

def glue0(b):
    return {c for c, k in b.cells.items() if k[0] == 'G'}

def maxload(d):
    L = d.loads(); return max(o + r + f for (o, r, f, _) in L.values())

XMAX = int(sys.argv[sys.argv.index("--xmax") + 1]) if "--xmax" in sys.argv else 99
def piston_opts(d, H):
    b = d.bodies[H]
    for t in range(6):
        if not b.word[t]: continue
        opts = []
        for c0 in sorted(c for c in glue0(b) if c[0] <= XMAX):
            if not b.word[(t - 1) % 6]:
                opts.append((False, t, sx(b.pos(c0, t), -1), None))
            opts.append((True, (t - 1) % 6, sx(b.pos(c0, t or 6), 2), None))  # sticky at the start of f = t-1 (frozen f, f+1)
        for c0 in sorted(c for c in glue0(b) if c[0] <= XMAX):          # a new side cell of the body as the victim
            for dv in ((0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)):
                c1 = tuple(a + b_ for a, b_ in zip(c0, dv))
                if c1 in b.cells: continue
                if not b.word[(t - 1) % 6]:
                    opts.append((False, t, sx(b.pos(c1, t), -1), (c1,)))
                opts.append((True, (t - 1) % 6, sx(b.pos(c1, t or 6), 2), (c1,)))
                c2 = tuple(a + 2 * b_ for a, b_ in zip(c0, dv))                # two out, via a link cell
                if c2 not in b.cells:
                    opts.append((True, (t - 1) % 6, sx(b.pos(c2, t or 6), 2), (c1, c2)))
        yield t, opts

def own_errs(errs, name):
    return [e for e in errs.values() if name in repr(e)]

WIDTH = int(sys.argv[sys.argv.index('--width') + 1]) if '--width' in sys.argv else 4
PLEN = int(sys.argv[sys.argv.index('--plen') + 1]) if '--plen' in sys.argv else 2
def link_paths(b, c0, g):
    """paths [c0, ..] of free cells, at most PLEN long, whose last cell touches the body's glue (shortest first)."""
    if any(n in g for n in nb(c0)): return [[c0]]
    out, front = [], [[c0]]
    for _ in range(PLEN - 1):
        nxt = []
        for p in front:
            for c1 in nb(p[-1]):
                if c1 in b.cells or c1 in p: continue
                q = p + [c1]
                if any(n in g for n in nb(c1)): out.append(q)
                else: nxt.append(q)
        if out: return out
        front = nxt
    return out

def carrier_cands(d, name, t, errs):
    """single additions (glue path on a body moving at t) that give piston `name` a carrier at slot t without new errors."""
    P = {p.name: p for p in d.instantiate()}[name]
    out = []
    for q in nb(P.P[t]):
        if q[0] != P.P[t][0] and q != sx(P.P[t], -1): continue
        for b in d.bodies.values():
            if not b.word[t]: continue
            c0 = sx(q, -b.D[t])
            if c0 in b.cells: continue
            for path in link_paths(b, c0, glue0(b)):
                d2 = copy.deepcopy(d)
                for c in path: d2.glue(b.name, c)
                e2 = E(d2)
                if set(e2) - set(errs): continue
                if CAP < 99 and maxload(d2) > CAP: continue
                out.append(((b.name.startswith('X'), len(path), -len(set(errs) - set(e2))), b.name, path, d2))
    out.sort(key=lambda x: x[0])
    return out

def fix_carriers(d, name, deadline, depth=0):
    """DFS over the missing carrier slots: each step adds one glue path, never a new error."""
    if time.time() > deadline or depth > 6: return None
    errs = E(d)
    miss = sorted(e[1] for e in errs.values() if e[0] == 'no_carrier' and e[2] == name)
    if not miss: return d
    t = miss[0]
    for _, bn, path, d2 in carrier_cands(d, name, t, errs)[:WIDTH]:
        r = fix_carriers(d2, name, deadline, depth + 1)
        if r is not None: return r
        if time.time() > deadline: return None
    return None

def fix_power(d, name, deadline):
    errs = E(d)
    pe = [e for e in errs.values() if e[0] == 'power' and e[2] == name]
    if not pe: return d
    P = {p.name: p for p in d.instantiate()}[name]
    f = P.f; pos = P.P[f]; front = sx(pos, P.face)
    best = None
    for q in nb(pos):
        if q == front: continue
        dirn = DIRS.index(tuple(a - b for a, b in zip(pos, q)))
        for b in d.bodies.values():
            c0 = sx(q, -b.D[f])
            if c0 in b.cells: continue
            g = glue0(b)
            links = [p[1:] or None for p in link_paths(b, c0, g)]
            for kind, link in itertools.product(('R', ('O', dirn)), links):
                d2 = copy.deepcopy(d)
                for c in link or (): d2.glue(b.name, c)
                if kind == 'R': d2.rb(b.name, c0)
                else: d2.obs(b.name, c0, kind[1])
                e2 = E(d2)
                if set(e2) - set(errs): continue
                if any(e[0] == 'power' and e[2] == name for e in e2.values()): continue
                if CAP < 99 and maxload(d2) > CAP: continue
                sc = (b.name.startswith('X'), link is not None, kind != 'R')
                if best is None or sc < best[0]: best = (sc, d2)
            if time.time() > deadline: return best[1] if best else None
    return best[1] if best else None

VERB = '-v' in sys.argv
ORDER = sys.argv[sys.argv.index('--order') + 1] if '--order' in sys.argv else ''
CAP = int(sys.argv[sys.argv.index('--cap') + 1]) if '--cap' in sys.argv else 99

def try_opt(d, H, t, opt, dl):
    sticky, f, pos, extra = opt
    name = f'{H}_{"s" if sticky else "p"}{t}'
    base = E(d)
    d2 = copy.deepcopy(d)
    if extra:
        for c in extra: d2.glue(H, c)
        if set(E(d2)) - set(base): return None
    d2.piston(name, sticky, f, pos, H)
    errs = E(d2)
    own = own_errs(errs, name)
    if [e for e in own if e[0] not in ('no_carrier', 'power')]: return None
    if set(errs) - set(base) - {repr(e) for e in own}: return None
    d3 = fix_carriers(d2, name, dl)
    if d3 is None: return None
    d4 = fix_power(d3, name, dl)
    if VERB: print('  ', t, opt, 'ok' if d4 else 'power fail')
    if d4 is not None and CAP < 99 and maxload(d4) > CAP: return None
    return d4

def drive(d, H, budget=5.0):
    t0 = time.time(); dl = t0 + budget
    slots = [t for t in range(6) if d.bodies[H].word[t]]
    if ORDER: slots = [int(c) for c in ORDER]
    log = []
    def rec(d, k):
        if k == len(slots): return d
        t = slots[k]
        for opt in dict(piston_opts(d, H))[t]:
            if time.time() > dl: return None
            d2 = try_opt(d, H, t, opt, dl)
            if d2 is None: continue
            r = rec(d2, k + 1)
            if r is not None: log.append((t, opt)); return r
        return None
    r = rec(d, 0)
    return (r if r is not None else d), log[::-1], r is not None

if __name__ == '__main__':
    d = pickle.load(open(sys.argv[1], 'rb'))
    H = sys.argv[2]
    budget = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 5.0
    t = time.time()
    d, log, ok = drive(d, H, budget)
    for l in log: print(l)
    print('ok', ok, 'time %.1f' % (time.time() - t), 'errors', len(d.check()))
    if ok:
        d.report()
        if len(sys.argv) > 3 and not sys.argv[3].startswith('--'): pickle.dump(d, open(sys.argv[3], 'wb'))
