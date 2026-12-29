"""What do the changes of breed.py do that make a graph lighter? which.py LOG..: every move that another segment makes now, seen from the parent: is the new one further forward (more than 1 block), beside or behind; is it a partner already; was the old one one of the heaviest. Per kind how often the graph got lighter (single changes, and in how many of all)."""
import collections, json, statistics as st, sys
import forward
by = collections.defaultdict(list)
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)):
        if not r['parent'] or r['level'] is None: continue
        words, old = r['parent']; new = {(v, t): (h, s) for v, t, h, s in r['inner'][1]}; oldm = {(v, t): (h, s) for v, t, h, s in old}; x = forward.places((words, oldm), 1); d = r['level'] - r['before']; n = len(words)
        near = collections.defaultdict(set); [(near[v].add(s), near[s].add(v)) for (v, _), (_, s) in oldm.items()]
        if len(r['inner'][0]) != n: by['a segment more' if len(r['inner'][0]) > n else 'a segment less'].append(d); continue
        diff = [(k, oldm[k], new[k]) for k in oldm if new[k] != oldm[k]]; tags = set()
        for (v, t), (h0, s0), (h, s) in diff:
            where = 'forward' if x[s] > x[s0] + 1 else 'behind' if x[s] < x[s0] - 1 else 'beside'; tags.add((where, h, 'partner' if s in near[v] else 'new partner'))
        by[f'{min(len(diff), 4)}{"+" if len(diff) >= 4 else ""} moves'].append(d)
        if len({t[0] for t in tags}) == 1: by['all ' + next(iter(tags))[0]].append(d)
        else: by['mixed'].append(d)
        if len(tags) == 1: by[' '.join(next(iter(tags)))].append(d)
for k, d in sorted(by.items(), key=lambda b: -sum(x < 0 for x in b[1]) / len(b[1])):
    if len(d) >= 8: print(f'{k:34} {len(d):5}  change {st.mean(d):+.2f}  lighter {100 * sum(x < -1e-9 for x in d) / len(d):3.0f}%  much lighter (0.5) {100 * sum(x < -.499 for x in d) / len(d):3.0f}%')
