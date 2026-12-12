"""Front strip: every PL19 ring body keeps only its rear half and core (cells x <= 1: 9 cells); its stickies lose their
carriers (own K@+2, the successor's sticky pads) and their RB.  Front helpers take over: per sticky a 1-cell body
of word rot(wmwmmm, f-1) (one contact for u2-u4), then fix1-style single cells / new 1-cell bodies (no mmmmww-class
words) for what is left, then power (drive.fix_power: an RB or observer on a front body).
usage: python frontstrip.py OUT.pkl"""
import sys, pickle, copy, itertools, time
import v1add
from v1 import HERE, wrot
from v1add import cand_cells, errset
from spacetime import nb, sx
import drive
t0 = time.time()
W = lambda s: tuple(1 if c == 'm' else 0 for c in s)
d = pickle.load(open(HERE.parent / 'ptp' / 'pl19_six.pkl', 'rb'))
for b in d.bodies.values():
    for c in [c for c in b.cells if c[0] >= 2]: del b.cells[c]
TOWER = {''.join('w' if (t - w) % 6 in (0, 1) else 'm' for t in range(6)) for w in range(6)}
WORDS = [w for w in (''.join(x) for x in itertools.product('mw', repeat=6)) if w.count('m') == 4 and w not in TOWER]
RINGCAP = int(sys.argv[sys.argv.index('--ringcap') + 1]) if '--ringcap' in sys.argv else None
def miss(d, pn): return sorted(e[1] for e in d.check() if e[0] == 'no_carrier' and e[2] == pn)
P = {p.name: p for p in d.instantiate()}
k = 0
for pn in sorted(n for n, p in P.items() if p.sticky):
    p = P[pn]
    base = errset(d)
    # 1) one cell of word rot(wmwmmm, f-1) beside the sticky, carrying it at u2-u4
    done = False
    for c0 in cand_cells(d, p):
        for m in 'SH':
            d2 = copy.deepcopy(d); n = 'f_' + pn; d2.body(n, W(wrot(p.f)), m); d2.glue(n, c0)
            e = errset(d2)
            if e - base: continue
            if len(miss(d2, pn)) <= 1: d, done = d2, True; break
        if done: break
    # 2) the rest: single cells on front bodies or new 1-cell bodies
    for _ in range(4):
        ms = miss(d, pn)
        if not ms: break
        base = errset(d); best = None
        t = ms[0]; pp = {q.name: q for q in d.instantiate()}[pn]
        for q in nb(pp.P[t]):
            if q[0] != pp.P[t][0] and q != sx(pp.P[t], -1): continue
            for b in sorted(d.bodies.values(), key=lambda b: b.name.startswith('X')):
                if not b.word[t] or (b.name.startswith('X') and RINGCAP is None): continue
                c0 = sx(q, -b.D[t])
                if c0 in b.cells: continue
                d2 = copy.deepcopy(d); d2.glue(b.name, c0)
                if not (errset(d2) - base) and t not in miss(d2, pn) and (not b.name.startswith('X') or drive.maxload(d2) <= RINGCAP): best = d2; break
            if best: break
            for w in WORDS:
                if w[t] != 'm': continue
                c0 = sx(q, -w[:t].count('m'))
                for m in 'SH':
                    k += 1; n = f'g{k}_{pn}'
                    d2 = copy.deepcopy(d); d2.body(n, W(w), m); d2.glue(n, c0)
                    if not (errset(d2) - base) and t not in miss(d2, pn): best = d2; break
                if best: break
            if best: break
        if best is None:
            # 2-cell new body: carrier cell at q plus one glue neighbour
            for q in nb(pp.P[t]):
                if q[0] != pp.P[t][0] and q != sx(pp.P[t], -1): continue
                for w in WORDS + sorted(TOWER):
                    if w[t] != 'm': continue
                    c0 = sx(q, -w[:t].count('m'))
                    for c1 in nb(c0):
                        for m in 'SH':
                            k += 1; n = f'g{k}_{pn}'
                            d2 = copy.deepcopy(d); d2.body(n, W(w), m); d2.glue(n, c0, c1)
                            if not (errset(d2) - base) and t not in miss(d2, pn): best = d2; break
                        if best: break
                    if best: break
                if best: break
        if best is None: print(pn, 'carrier FAILED at', t); break
        d = best
    print(pn, 'f', p.f, 'missing', miss(d, pn), 'time %.1f' % (time.time() - t0))
# power
drive.CAP = 99
for pn in sorted(n for n, p in P.items() if p.sticky):
    if not any(e[0] == 'power' and e[2] == pn for e in d.check()): continue
    d2 = drive.fix_power(d, pn, time.time() + 2)
    if d2 is None:
        # a new 1-cell RB body beside the sticky at its fire slot (or RB + one glue cell)
        p = {q.name: q for q in d.instantiate()}[pn]; f = p.f; pos = p.P[f]; base = errset(d)
        for q in nb(pos):
            if q == sx(pos, p.face) or d2 is not None: continue
            for w in WORDS + sorted(TOWER) + ['mmmmmm']:
                c0 = sx(q, -w[:f].count('m'))
                for extra in [None] + list(nb(c0)):
                    for m in 'SH':
                        k += 1; n = f'r{k}_{pn}'
                        d3 = copy.deepcopy(d); d3.body(n, W(w), m); d3.rb(n, c0)
                        if extra: d3.glue(n, extra)
                        e = errset(d3)
                        if not (e - base) and not any(x[0] == 'power' and x[2] == pn for x in d3.check()): d2 = d3; break
                    if d2 is not None: break
                if d2 is not None: break
    if d2 is None: print(pn, 'power FAILED')
    else: d = d2
from collections import Counter
print(Counter(e[0] for e in d.check()), 'time %.1f' % (time.time() - t0))
d.report()
pickle.dump(d, open(sys.argv[1], 'wb'))
