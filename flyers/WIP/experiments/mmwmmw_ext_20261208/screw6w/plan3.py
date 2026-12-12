"""plan.py with covers of up to NSEG segments and carriers restricted to ring offsets OFFS (screw-symmetric plans):
which offset sets can close at all, and at what rider floor?  (The 2-segment plans of plan.py all use offset 2.)
usage: python plan3.py NSEG OFFS...   e.g.  python plan3.py 3 -1 0 1"""
import itertools, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from carry_table import segments
W0 = 'wmwmmm'
def rot(k): return W0[k % 6:] + W0[:k % 6]
WORDS = [rot(k) for k in range(6)]
NSEG = int(sys.argv[1]); OFFS = [int(a) % 6 for a in sys.argv[2:]]
def covers(f):
    pm = sorted(t for t in range(6) if t not in (f, (f + 1) % 6))
    segs = [(k, tuple(sl)) for k in OFFS for sl, touch in segments(f, WORDS[k]) if not (touch and WORDS[k][f] == 'm')]
    out = []
    for n in range(1, NSEG + 1):
        for c in itertools.combinations(segs, n):
            s = [t for k, sl in c for t in sl]
            if sorted(s) == pm: out.append(c)
    return out
moves = [t for t in range(6) if W0[t] == 'm']
opts = []
for t in moves:
    o = []
    for kind, f in [('pull', (t - 1) % 6)] + ([('push', t)] if W0[(t - 1) % 6] == 'w' else []):
        for c in covers(f): o.append((t, kind, f, c))
    opts.append(o)
print('options per move', [len(o) for o in opts])
best = None
for ch in itertools.product(*opts):
    R = [0] * 6   # riders of R_0 per slot: R_0 carries R_{-k}'s piston at slots sl shifted
    for t, kind, f, cov in ch:
        for k, sl in cov:
            for s in sl: R[(s + k) % 6] += 1   # R_k carries R_0's piston at s -> R_0 carries R_-k's at s + k (R_k at s = R_0 at s + k)
    mx = max(R)
    if best is None or mx < best[0]: best = (mx, ch, R)
if best:
    print('min max riders', best[0], 'R0 riders by slot', best[2])
    for t, kind, f, cov in best[1]: print('   ', f'R0@{t} {kind} f{f}', ' + '.join(f'R{k}{set(sl)}' for k, sl in cov))
else: print('no plan')
