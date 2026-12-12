"""Link table for bridged split plates: V (class v, lanes LANES, core at origin) and its ring successor W (class
v+1, lanes rotated r quarter turns, core at offset s).  For every clean placement store which of V's needs W covers
(W = V's C carrier) and which of W's needs V covers (V = W's E carrier).  One (v, r) per run (< 5 s):
python links.py v r   -> links_v_r.json"""
import sys, time, json
from split import plate, LANES
from spacetime import nb, sx
t0 = time.time()
v, r = int(sys.argv[1]), int(sys.argv[2])
rot = lambda l: (-l[1], l[0])
lanes = list(LANES)
for _ in range(r): lanes = [rot(l) for l in lanes]
def need(d, b):
    return {(x[2][len(b):], x[1]) for x in d.check() if x[0] == 'no_carrier' and x[2].startswith(b)}
dv = plate(v, name='V', bridge=True); NV = need(dv, 'V')
dw = plate(v + 1, name='W', lanes=lanes, bridge=True); NW = need(dw, 'W')
out = []
for dx in range(-6, 7):
    for dy in range(-4, 5):
        for dz in range(-4, 5):
            if abs(dy) + abs(dz) < 2: continue
            d = plate(v, name='V', bridge=True)
            plate(v + 1, 0, d=d, name='W', mat='H', off=(dx, dy, dz), lanes=lanes, bridge=True)
            e = d.check()
            if any(x[0] != 'no_carrier' for x in e): continue
            nv = {(x[2][1:], x[1]) for x in e if x[0] == 'no_carrier' and x[2].startswith('V')}
            nw = {(x[2][1:], x[1]) for x in e if x[0] == 'no_carrier' and x[2].startswith('W')}
            cv, cw = sorted(NV - nv), sorted(NW - nw)
            # geometric pad cost for the rest: carrier cell next to the piston (or behind it) while the carrier
            # moves, cost = Manhattan distance to the carrier's glue (1 = a pad glued straight on)
            def local(carrier, c):
                if carrier == 'V': return list(c)
                x, y, z = c[0] - dx, c[1] - dy, c[2] - dz
                for _ in range(r): y, z = z, -y          # inverse of the quarter turn (y, z) -> (-z, y)
                return [x, y, z]
            def cost(victim, carrier, left):
                B = d.bodies[carrier]; G = [c for c, k in B.cells.items() if k[0] == 'G']
                occ = set()
                for bb in d.bodies.values(): occ |= set(bb.cells)
                res = {}
                for p in d.pistons:
                    if p.victim != victim: continue
                    for t in range(6):
                        key = (p.name[1:], t)
                        if key not in left or not B.word[t]: continue
                        opts = []
                        for q in nb(p.P[t]) + [sx(p.P[t], -1)]:
                            c = sx(q, -B.D[t])
                            if c in occ: continue
                            opts.append(local(carrier, c) + [min(sum(abs(a - b) for a, b in zip(c, g)) for g in G)])
                        res['%s@%d' % key] = opts
                return res
            kv = cost('V', 'W', nv); kw = cost('W', 'V', nw)
            out.append({'s': [dx, dy, dz], 'r': r, 'cv': cv, 'cw': cw, 'kv': kv, 'kw': kw})
json.dump({'v': v, 'r': r, 'NV': sorted(NV), 'NW': sorted(NW), 'links': out}, open('links_%d_%d.json' % (v, r), 'w'))
print(v, r, 'needs', len(NV), len(NW), 'useful links', len(out), 'best', max((len(o['cv']) + len(o['cw']) for o in out), default=0), '%.1fs' % (time.time() - t0))
