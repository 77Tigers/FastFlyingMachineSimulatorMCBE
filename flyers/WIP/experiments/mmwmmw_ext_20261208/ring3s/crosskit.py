"""Pad kit of one cross plate V (class v, core at origin): for the E body (class v+2, carries f+2, f+3) and the
C body (class v+1, carries f+4, f+5) list every single cell that carries something, as
   cell -> pistons@slots, in the carrier's slot-0 frame (same frame as V's).
python crosskit.py v [mat_V mat_E mat_C]"""
import sys, time
from cross import victim, word
from spacetime_route import candidates
t0 = time.time()
v = int(sys.argv[1]); mats = sys.argv[2:5] if len(sys.argv) > 4 else ['S', 'H', 'H']
d = victim(v, 0, 0, 0, 2, mat=mats[0], ps=0, rbs=[(-1, 0, 0), (3, 0, 0)])
d.body('E', word(v + 2), mats[1]); d.body('C', word(v + 1), mats[2])
box = ((-6, 6), (-3, 3), (-3, 3))
for role in 'EC':
    c = candidates(d, role, box)
    print('== role', role)
    rows = sorted(((p, sorted(s)) for (b, p), s in c.items() if s), key=lambda r: (r[0][1], r[0][2], r[0][0]))
    for p, s in rows: print('  ', p, ' '.join('%s@%d' % (n[1:], t) for n, t in s))
print('%.1fs' % (time.time() - t0))
