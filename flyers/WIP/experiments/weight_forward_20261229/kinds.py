"""What kinds of backs there are and how light each got, of all builds here and in the database, for every speed: kinds.py SPEED:MOVES/CYCLE.. Kind: the length of the shortest loop of pushes, and how many segments are never pushed (roots)."""
import collections, glob, json, sys
for p in ('../../../../tools', '../../../data'): sys.path.insert(0, p)
import builds, next_step
def kind(a, n):
    q = collections.defaultdict(set); [q[s].add(v) for v, k, s in a if k == 'push']; short = 0
    for i in range(n):
        seen, now, d = set(), {i}, 0
        while now and (not short or d < short):
            d += 1; now = {y for x in now for y in q[x]} - seen; seen |= now
            if i in now: short = d; break
    return short, n - len({v for v, k, s in a if k == 'push'})
B = builds.Builds()
for one in sys.argv[1:]:
    speed, t = one.split(':'); m, c = map(int, t.split('/')); rows = [(a, l) for (w, a), l, _ in B.rows(float(speed)) if l]
    for f in glob.glob('out/*.jsonl'):
        for r in map(json.loads, open(f)):
            if isinstance(r, dict) and r.get('level') and 'a' in r and r.get('loads') and r['words'][0].count('1') == m and len(r['words'][0]) == c: rows.append(({(v, k, s): x for v, k, s, x in r['a']}, r['loads']))
    best = collections.defaultdict(list)
    for a, l in rows: best[kind(a, len(l))].append((next_step.level(l), len(l)))
    print(speed, 'bps,', len(rows), 'builds'); [print(f'   loop {k[0] or "none"}, roots {k[1]}: {len(x)} builds, lightest', [(round(y, 2), n) for y, n in sorted(x)[:3]]) for k, x in sorted(best.items(), key=lambda x: min(x[1])) if len(x) >= 100]
