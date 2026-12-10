"""Embeddings of the six-tower screw's prism contact graph in the (y, z) grid, with lane columns: every edge {a, b}
is diagonal (homes at offset (1, 1): two common neighbours, one lane column per direction) or straight at distance
2 (one common neighbour holding both lanes, stacked in x).  Lane columns are not homes and belong to one edge.
Scored by (straight edges, lane columns touching a third home + touching homes).  Backtracking, < 5 s.
usage: python embed.py [N] [TOP]"""
import sys, time
t0 = time.time(); N = int(sys.argv[1]) if len(sys.argv) > 1 else 5; TOP = int(sys.argv[2]) if len(sys.argv) > 2 else 5
E = sorted({tuple(sorted((v, (v + k) % 6))) for v in range(6) for k in (2, 3)})
adj = lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1]) == 1
def nbs(a): return [(a[0] + 1, a[1]), (a[0] - 1, a[1]), (a[0], a[1] + 1), (a[0], a[1] - 1)]
cells = [(y, z) for y in range(N) for z in range(N)]
res = []
def rec(v, home, lanes, used, straight):
    if time.time() - t0 > 4.5: return
    if v == 6:
        third = sum(1 for (a, b), cs in lanes.items() for c in cs for w, h in home.items() if w not in (a, b) and adj(c, h))
        third += sum(1 for a in range(6) for b in range(a + 1, 6) if adj(home[a], home[b]))
        res.append((straight, third, dict(home), dict(lanes))); return
    for c in cells:
        if c in used: continue
        if v == 0 and c != (N // 2, N // 2): continue
        new = {}; u2 = set(used) | {c}; st = straight; ok = True
        for a, b in E:
            if b != v and a != v: continue
            o = a if b == v else b
            if o not in home: continue
            cs = [q for q in nbs(c) if adj(q, home[o]) and q not in u2]
            if not cs: ok = False; break
            new[(min(o, v), max(o, v))] = cs[:2]; u2 |= set(cs[:2]); st += len(cs) < 2
        if not ok or st > 3: continue
        home[v] = c; lanes.update(new)
        rec(v + 1, home, lanes, u2, st)
        del home[v]
        for k in new: del lanes[k]
rec(0, {}, {}, set(), 0)
res.sort(key=lambda r: (r[0], r[1]))
for r in res[:TOP]: print('straight', r[0], 'touches', r[1], 'homes', r[2])
print(len(res), 'layouts', '%.1fs' % (time.time() - t0))
