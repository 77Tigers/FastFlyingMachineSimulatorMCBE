"""power scan on the re-timed PL22 record (rec.py, sources removed): RB / observer cells per body that fix power
errors without new hard errors.  Cells: next to a piston at its fire slot.  Capped at 4.5 s."""
import time
import rec
from spacetime import nb, sx
t0 = time.time()
d, d0 = rec.retimed(keep_sources=False)
key = repr
base = d.check(); bk = {key(e) for e in base if e[0] != 'no_carrier'}
pwe = [e for e in base if e[0] == 'power']
print('base hard', [e for e in base if e[0] not in ('no_carrier', 'power')])
cells = set()
for p in d.pistons:
    for q in nb(p.P[p.f]):
        for b in d.bodies.values(): cells.add(sx(q, -b.D[p.f]))
occ = lambda p: any(p in b.cells for b in d.bodies.values())
out = []
for bn, b in d.bodies.items():
    for c in sorted(cells):
        if occ(c): continue
        for kind in [('R',)] + [('O', i) for i in range(6)]:
            b.cells[c] = kind
            e = d.check(); del b.cells[c]
            ek = {key(x) for x in e if x[0] != 'no_carrier'}
            fixed = sorted(x[2] for x in pwe if key(x) not in ek)
            if fixed and not (ek - bk): out.append((len(fixed), bn, c, kind, fixed))
        if time.time() - t0 > 4.5: break
    print(bn, '%.1fs' % (time.time() - t0))
out.sort(key=lambda o: -o[0])
for o in out[:40]: print(o)
