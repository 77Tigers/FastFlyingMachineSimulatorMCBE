"""Is it worth giving some of the builds another way? mix.py EXE WAY [WAY..]: from the builds in out/compare.jsonl, the lightest of 2, 4, .. builds that all go the usual way against half of them each way (over all choices of seeds), per graph and over all."""
import collections, itertools, json, math, statistics as st, sys; sys.path.append('../../../../tools'); import next_step
exe, ways = sys.argv[1], sys.argv[2:]; got = collections.defaultdict(dict)
for r in map(json.loads, open('out/compare.jsonl')):
    if r['exe'] == exe and r['loads']: got[r['graph'], r['way']][r['seed']] = float(next_step.level(r['loads']))
best = lambda sets: st.mean(min(s) for s in sets)
for way in ways:
    for k in (1, 2):
        d = {}
        for g in sorted({g for g, _ in got}):
            a, b = list(got[g, 'now'].values()), list(got[g, way].values())
            if len(a) >= 2 * k and len(b) >= k: d[g] = best(x + y for x in itertools.combinations(a, k) for y in itertools.combinations(b, k)) - best(itertools.combinations(a, 2 * k))
        v = list(d.values()); print(f'{way}: lightest of {2 * k}, half of them this way: {st.mean(v):+.3f} +- {st.stdev(v) / math.sqrt(len(v)):.3f} over {len(v)} graphs, lighter {sum(x < -.02 for x in v)}, heavier {sum(x > .02 for x in v)};', ', '.join(f'{g[:22]} {x:+.2f}' for g, x in sorted(d.items(), key=lambda x: x[1]) if abs(x) > .2))
