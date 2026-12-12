"""For BODY slot T: options whose carrier fix fails; show the piston's cells at the missing slots and what is around."""
import pickle, copy, time, sys
import drive as D
from spacetime import nb, sx
d = pickle.load(open(sys.argv[1], 'rb')); H = sys.argv[2]; T = int(sys.argv[3])
base = D.E(d)
def occ_at(d, t):
    o = {}
    for n, b in d.bodies.items():
        for c, k in b.cells.items(): o[b.pos(c, t)] = n + ':' + k[0]
    for p in d.instantiate(): o[p.P[t]] = 'pist:' + p.name; o[sx(p.P[t], p.face) if False else p.P[t]] = 'pist:' + p.name
    return o
for opt in dict(D.piston_opts(d, H))[T]:
    sticky, f, pos, extra = opt
    d2 = copy.deepcopy(d)
    for x in extra or (): d2.glue(H, x)
    if set(D.E(d2)) - set(base): continue
    d2.piston('Z', sticky, f, pos, H); e = D.E(d2)
    if [x for k, x in e.items() if k not in base and not (x[0] in ('no_carrier', 'power') and x[2] == 'Z')]: continue
    if D.fix_carriers(d2, 'Z', time.time() + 1) is not None: continue
    miss = sorted(x[1] for x in e.values() if x[0] == 'no_carrier' and x[2] == 'Z')
    print('opt', opt, 'miss', miss)
    P = {p.name: p for p in d2.instantiate()}['Z']
    for t in miss:
        o = occ_at(d2, t); pt = P.P[t]
        print('  t', t, 'pos', pt, ' nbrs:', [(q, o.get(q, '.'), [n for n, b in d.bodies.items() if b.word[t] and any(sx(q2, -b.D[t]) in b.cells for q2 in nb(q))]) for q in nb(pt) if q[0] == pt[0] or q == sx(pt, -1)])
