"""What every power block of a flyer feeds, and what every segment weighs: powermap.py FLYER [SEGMENT,SEGMENT]"""
import sys, collections, view as V, exact_layout as E, core as C
def fed(w, W):
    """{(segment, block): (kind, [piston index])}: pistons that this block alone powers in all roles, or in some ('?')."""
    some = V.pistons(w, W); cells = collections.defaultdict(dict); out = {}
    for s, k, y, z, x in w['cells']: cells[s][y, z, x] = C.KIND.get(k, k)
    for s in cells:
        for c, k in cells[s].items():
            if k != 'R' and k not in C.ALL: continue
            to, kind = C.source(k, c, lambda at: cells[s].get(at) == 'G'); its = []
            for i, (q, x, who, (y, z)) in enumerate(some):
                side = (to[0], to[1]) != (y, z)
                if abs(to[0] - y) + abs(to[1] - z) > 1: continue
                hit = [W.fires(kind, s, q, r, side, to[2] - x, shot) for r in q.roles for shot in r.shots]
                if any(hit): its.append((i, '' if all(hit) else '?'))
            out[s, c] = k, its
    return some, out
if __name__ == '__main__':
    w, W = V.world(sys.argv[1]); some, out = fed(w, W); only = set(map(int, sys.argv[2].split(','))) if sys.argv[2:] else None; twice = collections.Counter(i for _, its in out.values() for i, _ in its); size = collections.Counter(c[0] for c in w['cells'])
    for (s, c), (k, its) in sorted(out.items()):
        if only and s not in only: continue
        print(f"seg {s} ({size[s]} blocks) {k} at {c}: " + ', '.join(f"{'pull' if some[i][0].sticky else 'push'} of {some[i][0].victim} {[r.fire for r in some[i][0].roles]}{m}{'+' if twice[i] > 1 else ''}" for i, m in its))
