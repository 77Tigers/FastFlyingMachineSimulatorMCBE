"""Pair scan for split plates: V (class v, core at origin) and W (class v+k, k = 1: W is V's C carrier, k = 2: E),
W's core shifted by (dx, dy, dz) and optionally rotated (LANES rotated by r quarter turns).  For every placement
with no hard error between the two cores, count V's carrier needs (piston, slot) that W's core already covers
('free pads') and the needs W can still cover with one extra cell.  python pair.py v k [r]   (< 5 s)"""
import sys, time
from split import plate, LANES
from spacetime_route import candidates
t0 = time.time()
v, k = int(sys.argv[1]), int(sys.argv[2]); r = int(sys.argv[3]) if len(sys.argv) > 3 else 0
rot = lambda l: (-l[1], l[0])
lanes = list(LANES)
for _ in range(r): lanes = [rot(l) for l in lanes]
def hard(e): return [x for x in e if x[0] != 'no_carrier']
BR = bool(__import__('os').environ.get('BR'))
d0 = plate(v, bridge=BR); base = d0.check()
need = {(x[2], x[1]) for x in base if x[0] == 'no_carrier' and x[2].startswith('V')}
role = 'C' if k == 1 else 'E'
want = {('V' + n, t) for n in ('Pa', 'Pb', 'Qa', 'Qb') for t in range(6)}
res = []
for dx in range(-7, 8):
    for dy in range(-3, 4):
        for dz in range(-3, 4):
            if abs(dy) + abs(dz) < 2: continue
            d = plate(v, bridge=BR); plate(v + k, 0, d=d, name='W', mat='H', off=(dx, dy, dz), lanes=lanes, bridge=BR)
            e = d.check()
            if hard(e): continue
            nc = {(x[2], x[1]) for x in e if x[0] == 'no_carrier' and x[2].startswith('V')}
            free = need - nc
            res.append((len(free), dx, dy, dz, sorted(free)))
    if time.time() - t0 > 4.6: print('time cap at dx', dx); break
res.sort(key=lambda t: -t[0])
print(len(res), 'clean placements; v', v, 'role', role, 'lanes', lanes, 'bridge', BR)
for t in res[:25]: print(t[:4], ' '.join('%s@%d' % (n[1:], s) for n, s in t[4]))
