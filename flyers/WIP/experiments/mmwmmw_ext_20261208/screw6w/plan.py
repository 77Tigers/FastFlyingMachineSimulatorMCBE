"""Slot plan for a 6-body screw of the wmwmmm class (R_k = rot(wmwmmm, k), R_k at t = R_0 at t + k).
Every move of R_0 is a pull (sticky fired t-1) or, where allowed, a push; each piston takes a 2-segment cover from
tools/carry_table.py; the plan is screw-symmetric (R_k's pistons are R_0's shifted by -k slots and +k bodies).
Prints the plans with the smallest max riders."""
import itertools, sys, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
from carry_table import segments
W0 = 'wmwmmm'
def rot(k): return W0[k % 6:] + W0[:k % 6]
WORDS = [rot(k) for k in range(6)]
def covers(f, sticky):
    """2-segment exact covers: list of ((k, slots), (k, slots))."""
    pm = [t for t in range(6) if t not in (f, (f + 1) % 6)]
    segs = []
    for k in range(6):
        for sl, touch in segments(f, WORDS[k]):
            if not (touch and WORDS[k][f] == 'm'): segs.append((k, tuple(sl)))
    out = []
    for a, b in itertools.combinations(segs, 2):
        if sorted(a[1] + b[1]) == sorted(pm) and not set(a[1]) & set(b[1]): out.append((a, b))
    return out
moves = [t for t in range(6) if W0[t] == 'm']
opts = []
for t in moves:
    o = []
    for kind, f in [('pull', (t - 1) % 6)] + ([('push', t)] if W0[(t - 1) % 6] == 'w' else []):
        for c in covers(f, kind == 'pull'): o.append((t, kind, f, c))
    opts.append(o)
res = []
for ch in itertools.product(*opts):
    R = {}
    for t, kind, f, cov in ch:
        for k, sl in cov:
            # R_0's piston carried by R_k at slots sl -> body R_j carries R_{j-k}'s piston at slots sl - (j-k)
            for j in range(6):
                for s in sl:
                    s2 = (s - (j - k)) % 6
                    R[(j, s2)] = R.get((j, s2), 0) + 1
    # by symmetry all bodies are equal; report R_0's slots
    r0 = {s: v for (j, s), v in R.items() if j == 0}
    res.append((max(R.values()), sum(1 for t, kind, f, cov in ch for k, sl in cov if k == 0), ch, r0))
res.sort(key=lambda r: (r[0], -r[1]))
for mx, own, ch, r0 in res[:8]:
    print('max', mx, 'own segs', own, 'R0 riders', dict(sorted(r0.items())))
    for t, kind, f, cov in ch: print('   ', f'R0@{t} {kind} f{f}', ' + '.join(f'R{k}{set(sl)}' for k, sl in cov))
print(len(res), 'plans')
# interaction graph: carrier offsets used (mod 6, as +-)
from collections import Counter
cnt = Counter()
for mx, own, ch, r0 in res:
    offs = frozenset(min(k % 6, (-k) % 6) for t, kind, f, cov in ch for k, sl in cov)
    cnt[(mx, tuple(sorted(offs)))] += 1
for k, v in sorted(cnt.items()): print('max riders', k[0], 'offsets', k[1], v)
