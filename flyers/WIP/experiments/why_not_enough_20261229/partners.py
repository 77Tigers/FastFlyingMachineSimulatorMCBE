"""Do graphs whose segments have few partners get lighter? partners.py: from the database of builds, per speed, the lightest level per graph of those that were built with about the same steps from nothing; correlation within graphs of one size."""
import collections, json, math, os, statistics as st, sys
import compare, next_step
sys.path.append(os.path.join(compare.ROOT, 'flyers', 'data')); import builds
db = builds.Builds().db
for speed in (2.5, 3.0, 3.33, 3.57):
    by = {}
    for g, n, a, l, steps in db.execute("select graphs.id, segments, arrows, loads, steps from builds join graphs on graphs.id = graph where words != '' and abs(speed - ?) < .006 and steps between 8000 and 20000 and parent is null", (speed,)):
        y = next_step.level(json.loads(l)); by.setdefault(g, (n, a, []))[2].append(y)
    size = collections.defaultdict(list)
    for n, a, v in by.values():
        near = collections.defaultdict(set)
        for x, _, s, _ in json.loads(a): near[x].add(s); near[s].add(x)
        p = [len(near[i]) for i in range(n)]; size[n].append((st.mean(v), sum(k >= 3 for k in p), sum(k >= 4 for k in p), max(p)))
    out = []
    for n, r in size.items():
        if len(r) < 40: continue
        c = [st.correlation([x[0] for x in r], [x[k] for x in r]) if len({x[k] for x in r}) > 1 else None for k in (1, 2, 3)]; out.append((n, len(r), c))
    print(speed, 'bps,', len(by), 'graphs')
    for k, name in enumerate(('segments with 3 or more partners', 'with 4 or more', 'most partners')):
        v = [(m, c[k]) for _, m, c in out if c[k] is not None]
        if v: print(f'   {name:34} correlation with the level {sum(m * c for m, c in v) / sum(m for m, _ in v):+.2f}, heavier with more in {sum(c > 0 for _, c in v)} of {len(v)} sizes')
    n = max(out, key=lambda o: o[1])[0] if out else None
    if n:
        t = collections.defaultdict(list); [t[x[1]].append(x[0]) for x in size[n]]; print(f'   {n} segments, by how many have 3 or more partners:', ' '.join(f'{k}: {st.median(v):.1f} ({len(v)})' for k, v in sorted(t.items()) if len(v) >= 10))
