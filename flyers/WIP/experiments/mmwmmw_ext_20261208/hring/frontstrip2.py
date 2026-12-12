"""Front strip, 2-fold symmetric.  Like frontstrip.py: every PL19 ring body keeps only its cells x <= 1 (9 cells), and
front helper bodies take over the stickies' carriers (u2..u5) and their power.  Here every addition is made together
with its image under the ring's 2-fold symmetry (X_i <-> X_i+3, (x,y,z) -> (x,5-y,2-z), materials S <-> H), so only
the stickies of X0, X1, X2 are worked on.
Steps per sticky: (1) a 1-cell body of word rot(wmwmmm, f-1) carrying u2..u4; (2) for each slot still missing, a cell
on a helper body, a new 1-cell body, or a new 2-cell body; then (3) power: an RB on a helper (drive.fix_power) or a
new 1-cell RB body.
usage: python frontstrip2.py OUT.pkl [--ringcap N] [--budget S] [--keep 'X1:2,1,2;X3:3,5,2'] (ring cells x >= 2 kept, with images) [--base DESIGN.pkl] (default ../ptp/pl19_six.pkl; e.g. v1_s3.pkl = n4_26) [--noring] [--rbstrip [--rbkeep X0,X1]] (ring RBs off too except on the named bodies and images, pistons powered by helpers) [--detach] (kept cells moved to 1-cell front bodies k_X*)"""
import sys, pickle, copy, itertools, time, re
import v1add
from v1 import HERE, wrot
from v1add import cand_cells, errset
from spacetime import nb, sx
import drive
t0 = time.time()
BUDGET = float(sys.argv[sys.argv.index('--budget') + 1]) if '--budget' in sys.argv else 4.5
RINGCAP = int(sys.argv[sys.argv.index('--ringcap') + 1]) if '--ringcap' in sys.argv else None
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
TOWER = {''.join('w' if (t - w) % 6 in (0, 1) else 'm' for t in range(6)) for w in range(6)}
WORDS = [w for w in (''.join(x) for x in itertools.product('mw', repeat=6)) if w.count('m') == 4 and w not in TOWER]
RINGW = {'mmwmmw'[k:] + 'mmwmmw'[:k] for k in range(3)}
if '--noring' in sys.argv: WORDS = [w for w in WORDS if w not in RINGW]   # no new helper of the ring's word class
def img(c): return (c[0], 5 - c[1], 2 - c[2])
IMGD = {0: 0, 1: 1, 2: 3, 3: 2, 4: 5, 5: 4}
def iname(n): return re.sub(r'X(\d)', lambda g: 'X%d' % ((int(g.group(1)) + 3) % 6), n)
SWAP = {'S': 'H', 'H': 'S'}

def apply(d, ops):
    """ops: list of ('body', name, word, mat) / ('glue', name, cell) / ('rb', name, cell); applied with their images."""
    d = copy.deepcopy(d)
    for op in ops:
        for k in (0, 1):
            if op[0] == 'body':
                n = op[1] if k == 0 else iname(op[1])
                d.body(n, op[2], op[3] if k == 0 else SWAP[op[3]])
            else:
                n = op[1] if k == 0 else iname(op[1]); c = op[2] if k == 0 else img(op[2])
                if op[0] == 'glue': d.glue(n, c)
                else: d.rb(n, c)
    return d

def miss(d, pn): return sorted(e[1] for e in d.check() if e[0] == 'no_carrier' and e[2] == pn)
def ok(d2, base, pn, t=None):
    if errset(d2) - base: return False
    if t is not None and (t in miss(d2, pn) or t in miss(d2, iname(pn))): return False
    if RINGCAP is not None and drive.maxload(d2) > RINGCAP: return False
    return True

BASE = sys.argv[sys.argv.index('--base') + 1] if '--base' in sys.argv else str(HERE.parent / 'ptp' / 'pl19_six.pkl')
d = pickle.load(open(BASE, 'rb'))
KEEP = set()
if '--keep' in sys.argv:
    for x in filter(None, sys.argv[sys.argv.index('--keep') + 1].split(';')):
        n, c = x.split(':'); c = tuple(int(v) for v in c.split(',')); KEEP |= {(n, c), (iname(n), img(c))}
for b in d.bodies.values():
    if not b.name.startswith('X'): continue
    for c in [c for c in b.cells if c[0] >= 2 and (b.name, c) not in KEEP]: del b.cells[c]
    RBKEEP = sys.argv[sys.argv.index('--rbkeep') + 1].split(',') if '--rbkeep' in sys.argv else []
    if '--rbstrip' in sys.argv and b.name not in RBKEEP + [iname(n) for n in RBKEEP]:   # the ring's rear RB goes too
        for c in [c for c, v in b.cells.items() if v[0] != 'G']: del b.cells[c]
P = {p.name: p for p in d.instantiate()}
STICKY = sorted(n for n, p in P.items() if p.sticky and n[1] in '012')
k = 0
def finish(d, pn, quiet=True):
    """cover the slots pn still misses, one at a time; None if one cannot be covered."""
    global k
    for _ in range(4):
        ms = miss(d, pn)
        if not ms: return d
        base = errset(d); best = None
        t = ms[0]; pp = {q.name: q for q in d.instantiate()}[pn]
        Q = [q for q in nb(pp.P[t]) if q[0] == pp.P[t][0] or q == sx(pp.P[t], -1)]
        tries = []
        for q in Q:
            for b in sorted(d.bodies.values(), key=lambda b: b.name.startswith('X')):
                if not b.word[t] or (b.name.startswith('X') and RINGCAP is None): continue
                if b.name[2:3] in '345' and b.name.startswith('X'): continue
                c0 = sx(q, -b.D[t])
                if c0 not in b.cells and iname(b.name) in d.bodies: tries.append([('glue', b.name, c0)])
        for q in Q:
            for w in WORDS:
                if w[t] != 'm': continue
                c0 = sx(q, -w[:t].count('m'))
                for m in 'SH':
                    k += 1; n = f'g{k}_{pn}'; tries.append([('body', n, W(w), m), ('glue', n, c0)])
        if TWO:
            for q in Q:
                for w in WORDS:
                    if w[t] != 'm': continue
                    c0 = sx(q, -w[:t].count('m'))
                    for c1 in nb(c0):
                        for m in 'SH':
                            k += 1; n = f'g{k}_{pn}'; tries.append([('body', n, W(w), m), ('glue', n, c0), ('glue', n, c1)])
        for ops in tries:
            if time.time() - t0 > BUDGET: break
            d2 = apply(d, ops)
            if ok(d2, base, pn, t): best = d2; break
        if best is None:
            if not quiet: print(pn, 'carrier FAILED at', t, 'tries', len(tries))
            return None
        d = best
    return d if not miss(d, pn) else None

TWO = False
for pn in STICKY:
    p = P[pn]; base = errset(d); got = None
    opts = [None] + [(c0, m) for c0 in cand_cells(d, p) for m in 'SH']
    for o in opts[1:] + opts[:1]:
        d1 = d if o is None else apply(d, [('body', 'f_' + pn, W(wrot(p.f)), o[1]), ('glue', 'f_' + pn, o[0])])
        if o is not None and not ok(d1, base, pn): continue
        got = finish(d1, pn)
        if got is not None: break
    if got is None:
        TWO = True; got = finish(d, pn, quiet=False); TWO = False
    if got is not None: d = got
    print(pn, 'f', p.f, 'missing', miss(d, pn), miss(d, iname(pn)), 'time %.1f' % (time.time() - t0))
drive.CAP = 99
POWER = sorted(n for n in P if n[1] in '012') if '--rbstrip' in sys.argv else STICKY
for pn in POWER:
    if not any(e[0] == 'power' and e[2] in (pn, iname(pn)) for e in d.check()): continue
    base = errset(d); p = {q.name: q for q in d.instantiate()}[pn]; f = p.f; pos = p.P[f]
    tries = []
    for q in nb(pos):
        if q == sx(pos, p.face): continue
        for b in sorted(d.bodies.values(), key=lambda b: b.name.startswith('X')):
            if b.name.startswith('X'): continue
            c0 = sx(q, -b.D[f])
            if c0 not in b.cells and iname(b.name) in d.bodies: tries.append([('rb', b.name, c0)])
        for w in WORDS + sorted(TOWER):
            c0 = sx(q, -w[:f].count('m'))
            for m in 'SH':
                k += 1; n = f'r{k}_{pn}'; tries.append([('body', n, W(w), m), ('rb', n, c0)])
    best = None
    for ops in tries:
        if time.time() - t0 > BUDGET + 0.5: break
        d2 = apply(d, ops)
        if not (errset(d2) - base) and not any(e[0] == 'power' and e[2] in (pn, iname(pn)) for e in d2.check()):
            best = d2; break
    if best is None: print(pn, 'power FAILED')
    else: d = best
if '--detach' in sys.argv:
    # the kept ring cells become 1-cell front bodies of the ring body's word (they only carry a sticky at one slot)
    for n, c in sorted(KEEP):
        b = d.bodies[n]; del b.cells[c]; d.body('k_' + n, b.word, b.mat); d.glue('k_' + n, c)
from collections import Counter
print(Counter(e[0] for e in d.check()), 'time %.1f' % (time.time() - t0))
for e in d.check(): print('  ', e)
d.report()
pickle.dump(d, open(sys.argv[1], 'wb'))
