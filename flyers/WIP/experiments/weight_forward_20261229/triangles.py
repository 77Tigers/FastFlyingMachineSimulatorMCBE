"""How light a triangle of pushes gets, of all builds at 3.33 bps (here and in the database): the lightest level with and without a triangle, and the loads of the three together."""
import collections, glob, json, sys
for p in ('../../../../tools', '../../../data'): sys.path.insert(0, p)
import builds, next_step
rows = [(a, l) for (w, a), l, _ in builds.Builds().rows(3.33) if l]
for f in glob.glob('out/*.jsonl'):
    for r in map(json.loads, open(f)):
        if isinstance(r, dict) and r.get('level') and 'a' in r and r.get('loads') and r['words'][0].count('1') == 4 and len(r['words'][0]) == 12: rows.append(({(v, k, s): c for v, k, s, c in r['a']}, r['loads']))
best = {True: [], False: []}; sums, kinds = collections.Counter(), {}
for a, l in rows:
    p = {(s, v) for (v, k, s) in a if k == 'push'}; q = collections.defaultdict(set)
    for s, v in p: q[s].add(v)
    tri = {frozenset((x, y, z)) for x in list(q) for y in q[x] for z in q.get(y, ()) if x in q.get(z, ())and len({x, y, z}) == 3}; best[bool(tri)].append((next_step.level(l), len(l)))
    for t in tri: s = sum(l[i] for i in t); sums[s] += 1; kinds.setdefault(s, sorted(l[i] for i in t))
for t in best: print('with a triangle' if t else 'without', len(best[t]), 'builds, lightest', [(round(y, 2), n) for y, n in sorted(best[t])[:12]])
print('the three together:', sorted(sums.items())[:8], [kinds[s] for s in sorted(kinds)[:3]])
