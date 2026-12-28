"""Where a flyer is heavy, by what a segment does: over many light flyers of logs, the load by (partners, moves given, moves pulled): cuts.py MOVES/CYCLE MOST_ABOVE LOG..   Uses flyers up to MOST_ABOVE levels above the best."""
import collections, sys; from thin import graphs, EXE, partners; from evolve import then
S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); rows = [r for f in sys.argv[3:] for r in graphs.rows_of(f) if r.get('loads')]; best = min(then(r['loads'])[0] for r in rows); d = collections.defaultdict(collections.Counter); seen = set()
for r in rows:
    k = (r['text'], tuple(r['loads']))
    if then(r['loads'])[0] > best + float(sys.argv[2]) or k in seen: continue
    seen.add(k); w, m = S.inner(graphs.parse(r['text'])); p = partners(len(w), m); g = collections.Counter(s for _, s in m.values()); q = collections.Counter(v for (v, _), (kind, _) in m.items() if kind == 'pull')
    for v in range(len(w)): d[len(p[v]), g[v], q[v]][r['loads'][v]] += 1
print(len(seen), 'flyers; lightest and usual load by partners, given, pulled')
for k in sorted(d): c = d[k]; n = sum(c.values()); s = sorted(c.elements()); print(k, 'n', n, 'lightest', s[0], 'middle', s[n // 2], dict(sorted(c.items())))
