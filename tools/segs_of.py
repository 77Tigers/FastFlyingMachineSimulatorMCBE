"""Carry segments used in a routed ring pickle: per piston, per move slot u = t - f (2..5), the carrier bodies as
O (owner), S (successor), R (predecessor) or other; plus riders per body per slot.  python segs_of.py PKL"""
import pickle, sys, os, collections
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from spacetime import nb
d = pickle.load(open(sys.argv[1], 'rb')); P = d.instantiate(); NB = len(d.bodies)
car = collections.defaultdict(set); load = collections.defaultdict(int)
for t in range(6):
    occ, _ = d.state(P, t)
    for bn, b in d.bodies.items():
        if not b.word[t]: continue
        seen = set()
        for p0, kind in b.cells.items():
            if kind[0] != 'G': continue
            for q in nb(b.pos(p0, t)):
                o = occ.get(q)
                if o and o[0] == 'P' and d.moves(o, t) and o[1] != bn: car[(o[1], t)].add(bn); seen.add(o[1])
        load[(bn, t)] = len(seen)
def rel(owner, c):
    k = (int(c[1:]) - int(owner[1:])) % NB
    return {0: 'O', 1: 'S', NB - 1: 'R'}.get(k, f'+{k}')
for p in P:
    own = p.name[:-2]
    print(p.name, ' '.join(f"u{u}:" + ''.join(sorted(rel(own, c) for c in car[(p.name, (p.f + u) % 6)])) for u in range(2, 6)))
for bn in sorted(d.bodies, key=lambda s: int(s[1:])):
    print(bn, [load[(bn, t)] if d.bodies[bn].word[t] else '-' for t in range(6)], len(d.bodies[bn].cells))
