"""Can the 12-ring carry its own open duties?  relbase12.pkl (13 cells per body, loads 16-18) leaves 24 single-slot
sticky carries open, and every duty slot is a light slot of some class with spare (X0: 2 at slots 1, 4; X1: 1 at
2, 5; X2: 1 at 0, 3).  For each open duty of X0 / X1 (orbit representatives) try one new glue cell on a ring body
beside the sticky at that slot start (with its three rot90 images), then, since a 14th cell costs 1 load in every
slot, one glue cell of the same body to drop (with images).  Keep a swap that removes the duty, adds no checker
error and keeps every load <= 18.  usage: [ONLY=X0Qb@0,..] python ringself12.py
(one or two duties per run keeps it < 5 s)"""
import sys, pickle, pathlib, time, copy
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[5] / 'tools'))
import spacetime
from spacetime import nb, sx
t0 = time.time()
d = pickle.load(open('relbase12.pkl', 'rb'))
rot = lambda c: (c[0], c[2] - 5, 6 - c[1])
def imgs(n, c):
    i = int(n[1:]); out = []
    for j in range(4):
        out.append((f'X{(i - 3 * j) % 12}', c)); c = rot(c)
    return out
def maxload(d):
    return max(o + r for (o, r, f, rs) in d.loads().values())
def apply(d, n, c, add):
    for m, q in imgs(n, c):
        if add: d.bodies[m].cells[q] = ('G',)
        else: del d.bodies[m].cells[q]
base = d.check(); bk = {repr(e) for e in base}
duties = [(e[2], e[1], e[3]) for e in base if e[0] == 'no_carrier' and e[2][1:-2] in ('0', '1')]
import os
if os.environ.get('ONLY'): duties = [x for x in duties if f'{x[0]}@{x[1]}' in os.environ['ONLY'].split(',')]
pist = {p.name: p for p in d.pistons}
occ = lambda d, t: {(c[0] + b.D[t], c[1], c[2]) for b in d.bodies.values() for c in b.cells}
found = []
for s, t, pos in duties:
    p = pist[s]; hits = []
    for n in [f'X{i}' for i in range(12)]:
        B = d.bodies[n]
        if not B.word[t]: continue
        for q in nb(pos):
            if q == sx(pos, p.face): continue
            c = (q[0] - B.D[t], q[1], q[2])
            if any(c in d.bodies[m].cells or q2 in d.bodies[m].cells for m, q2 in imgs(n, c)): continue
            try: apply(d, n, c, True)
            except KeyError: continue
            e = d.check(); new = [x for x in e if repr(x) not in bk]
            gone = [x for x in base if x not in e]
            if not new and any(x[0] == 'no_carrier' and x[2] == s for x in gone):
                ml = maxload(d)
                rem = []
                for r, v in list(B.cells.items()):
                    if v[0] != 'G' or r == c: continue
                    try: apply(d, n, r, False)
                    except KeyError: continue
                    e2 = d.check(); new2 = [x for x in e2 if repr(x) not in bk]
                    if not new2: rem.append((r, maxload(d)))
                    apply(d, n, r, True)
                hits.append((n, c, ml, len(gone), rem))
            apply(d, n, c, False)
    print(f'{s}@{t}', 'NONE' if not hits else ' | '.join(f'{n}{c} load{ml} fixes{g} drop{sorted(rem, key=lambda x: x[1])[:2]}' for n, c, ml, g, rem in hits), flush=True)
    found.append((s, t, hits))
print(f'{time.time() - t0:.1f}s')
pickle.dump(found, open('ringself12_hits.pkl', 'wb'))
