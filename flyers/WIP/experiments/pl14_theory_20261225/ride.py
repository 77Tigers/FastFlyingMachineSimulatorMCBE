"""Which pistons ride with a segment at each of its moves: ride.py FLYER SEGMENT..  (for real: with all blocks that carry them; * = another segment carries it too at that move)"""
import sys, collections, view as V
w, W = V.world(sys.argv[1]); some = V.pistons(w, W); cells = [(s, 'glue' if k == 'Glue' else 'solid', y, z, x) for s, k, y, z, x in w['cells']]
for s in map(int, sys.argv[2:]):
    print('segment', s, 'blocks', sum(c[0] == s for c in cells))
    for t in sorted(W.segments[s].on):
        seen = collections.defaultdict(set)
        for i, (q, x, who, (y, z)) in enumerate(some):
            for r in q.roles:
                if t not in r.track.on: continue
                by = {(f, k, cy - y, cz - z, cx - x) for f, k, cy, cz, cx in cells if abs(cy - y) + abs(cz - z) <= 1 and t in W.carried(k, f, r, (cy, cz) != (y, z), cx - x)}
                if any(b[0] == s for b in by): seen[q.victim, 'pull' if q.sticky else 'push', r.fire].add((i, '*' if any(b[0] != s for b in by) else '', tuple(sorted(b[1:] for b in by if b[0] == s))))
        print(f'  t{t}: {len(seen)}', '; '.join(f'{k} {v} fires {f}{"*" if any(a[1] for a in got) else ""}' for (v, k, f), got in sorted(seen.items())))
