"""Segment a flyer into glue bodies at tick 0 (same-material face-connected slime / honey + redstone blocks and
observers stuck to exactly one of them), for the tower-front experiment.  usage: python engine.py FLYER"""
import sys, collections
sys.path.insert(0, '../../../../..')
from fastflyer import Flyer, Kind
NB = [(1, 0, 0), (-1, 0, 0), (0, 1, 0), (0, -1, 0), (0, 0, 1), (0, 0, -1)]
def bodies(path):
    f = Flyer.load(path); bl = dict(f.blocks())
    glue = {p: b.kind for p, b in bl.items() if b.kind in (Kind.SLIME, Kind.HONEY)}
    seen, comps = set(), []
    for p in sorted(glue):
        if p in seen: continue
        comp, todo = {p}, [p]; seen.add(p)
        while todo:
            q = todo.pop()
            for d in NB:
                r = tuple(a + b for a, b in zip(q, d))
                if r in glue and r not in seen and glue[r] == glue[p]: seen.add(r); comp.add(r); todo.append(r)
        comps.append((glue[p], comp))
    owner = {c: i for i, (_, comp) in enumerate(comps) for c in comp}
    extra = collections.defaultdict(list); loose = []
    for p, b in bl.items():
        if b.kind in (Kind.SLIME, Kind.HONEY): continue
        adj = {owner[tuple(a + b2 for a, b2 in zip(p, d))] for d in NB if tuple(a + b2 for a, b2 in zip(p, d)) in owner}
        if b.kind != Kind.PISTON and len(adj) == 1: extra[adj.pop()].append((p, b))
        else: loose.append((p, b, adj))
    return f, bl, comps, extra, loose
if __name__ == '__main__':
    f, bl, comps, extra, loose = bodies(sys.argv[1])
    for i, (k, comp) in enumerate(comps):
        xs = [c[0] for c in comp]; ys = [c[1] for c in comp]; zs = [c[2] for c in comp]
        print(i, k.name, len(comp), '+', [(p, b.kind.name) for p, b in extra[i]], 'x', min(xs), max(xs), 'y', min(ys), max(ys), 'z', min(zs), max(zs))
    print('loose', collections.Counter(b.kind.name for p, b, a in loose))
    print([ (p, b.kind.name, a) for p, b, a in loose if b.kind != Kind.PISTON])
