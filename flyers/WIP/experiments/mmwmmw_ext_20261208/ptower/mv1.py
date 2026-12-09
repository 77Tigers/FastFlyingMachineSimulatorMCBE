"""Move one record RB / observer role onto another record body: python mv1.py DROP HOSTBODY [R|O]
Tries every free cell beside HOSTBODY's glue (slot-0 frame) as an RB (or observer, any facing); prints clean ones."""
import sys, time
from pt1 import *
T0 = time.time()
drop = sys.argv[1].split(','); hb = sys.argv[2]; kinds = sys.argv[3] if len(sys.argv) > 3 else 'RO'
d, gone = base(drop); e0 = d.check(); print('lost', [x[:3] for x in e0])
B = d.bodies[hb]
occ0 = set()
for b in d.bodies.values(): occ0 |= set(b.cells)
cands = {q for c, k in B.cells.items() if k[0] == 'G' for q in nb(c)} - occ0
ok = []
for q in sorted(cands):
    opts = ([('R',)] if 'R' in kinds else []) + ([('O', i) for i in range(6)] if 'O' in kinds else [])
    for k in opts:
        B.cells[q] = k
        e = d.check()
        if not e: ok.append((q, k))
        del B.cells[q]
print(hb, 'clean', ok, '%.1fs' % (time.time() - T0))
