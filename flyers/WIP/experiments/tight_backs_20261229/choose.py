"""Does a rule with clusters pick lighter graphs? choose.py ASKED.jsonl: 1. whole sets that were all built (strain_20261228/out/sets_*.jsonl: 12 changes of one graph, or 12 designs): how much lighter than the middle of its set is the graph that a rule picks, against `burden` (sum3 + half the strain), which breed.py uses.
2. Only the graphs that look light (the best fifth by burden in each log): what does each number still tell about the level that was built?"""
import collections, glob, json, os, sys; import numpy as np
import clusters
HERE = os.path.dirname(os.path.abspath(__file__)); D = {}
for f in sorted(glob.glob(f'{HERE}/../strain_20261228/out/sets_*.jsonl')):
    g = collections.defaultdict(list)
    for r in map(json.loads, open(f)):
        if r['level'] is None: continue
        A = [(int(a[1]), a[2], int(a[3]), int(a[4])) for a in (l.split() for l in r['text'].splitlines()) if a[0] == 'arrow']; g[r['set']].append(dict(clusters.features(r['said'], A, r['strain']), y=r['level'], burden=r['burden']))
    D[os.path.basename(f)[5:-6]] = [s for s in g.values() if len(s) >= 4]
def picks(S, rule): return np.array([np.median([r['y'] for r in s]) - np.mean([r['y'] for r in s if rule(r) <= min(map(rule, s)) + 1e-9]) for s in S])
rules = {'burden': lambda r: r['burden']}
for k in ('links3', 'links1.6', 'knot3', 'knot1.6'):
    rules[k] = lambda r, k=k: r[k]; rules[f'{k} + half the strain'] = lambda r, k=k: r[k] + .5 * r['strain']
    for c in (.25, .5, 1): rules[f'burden + {c} {k}'] = lambda r, k=k, c=c: r['burden'] + c * r[k]
for k in ('cluster0', 'cluster1', 'loop1', 'inside0', 'rings1'):
    for c in (.1, .3): rules[f'burden + {c} {k}'] = lambda r, k=k, c=c: r['burden'] + c * r[k]
print(f"{'gain over burden':28}", *[f'{k:>14}' for k in D], '       all'); old = {k: picks(S, rules['burden']) for k, S in D.items()}; print(f"{'(burden itself)':28}", *[f'{o.mean():14.2f}' for o in old.values()]); print(f"{'(the lightest itself)':28}", *[f'{picks(S, lambda r: r["y"]).mean():14.2f}' for S in D.values()])
for n, rule in rules.items():
    d = [picks(S, rule) - old[k] for k, S in D.items()]; a = np.concatenate(d); print(f'{n:28}', *[f'{x.mean():+7.2f}+-{x.std() / len(x) ** .5:.2f}' for x in d], f'{a.mean():+7.3f}+-{a.std() / len(a) ** .5:.3f}')
seen, by = set(), collections.defaultdict(list)
for r in map(json.loads, open(sys.argv[1])):
    k = (r['speed'], r['source'], r['shape'])
    if k in seen or not r['same']: continue
    seen.add(k); by[k[:2]].append(dict(clusters.features(r['loads'], r['arrows'], r['strain']), y=np.median([l for _, l in r['built']]), burden=r['burden']))
print('\nonly the best fifth by burden of each log: correlation with the level, after burden and size are taken off')
for speed in (3.0, 3.33):
    rows = collections.defaultdict(list)
    for (v, _), R in by.items():
        if v != speed or len(R) < 150: continue
        R = sorted(R, key=lambda r: r['burden'])[:len(R) // 5]; B = np.array([[r['burden'], r['size'], r['level'], 1] for r in R]); off = lambda z: z - B @ np.linalg.lstsq(B, z, rcond=None)[0]; y = off(np.array([r['y'] for r in R]))
        for k in ('links3', 'links1.6', 'knot3', 'knot1.6', 'count1', 'cluster0', 'cluster1', 'inside1', 'loop1', 'rings1', 'three', 'four'):
            x = off(np.array([r[k] for r in R], float))
            if x.std() > 1e-9: rows[k].append((len(R), np.corrcoef(x, y)[0, 1]))
    print(speed, 'bps:', '  '.join(f"{k} {sum(n * c for n, c in v) / sum(n for n, _ in v):+.2f} (more in {sum(c > 0 for _, c in v)} of {len(v)} logs)" for k, v in rows.items()))
