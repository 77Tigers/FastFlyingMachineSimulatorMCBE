"""How many segments should pull a root (a segment that is never pushed)? roots.py MOVES/CYCLE: over all builds in the database, by the number of segments that pull it and of its partners: how light the flyers get, and the root itself.
Per graph its lightest flyer; no means, only the lightest and how many reach a level."""
import collections, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import builds, next_step
m, c = map(int, sys.argv[1].split('/')); best = {}
for (w, a), l, _ in builds.Builds().rows(round(10 * m / c, 2)):
    k = repr((w, sorted(a.items(), key=repr))); y = next_step.level(l)
    if len(l) == len(w) and (k not in best or y < best[k][0]): best[k] = y, l, a
by = collections.defaultdict(list); alone = collections.defaultdict(list); push = []
for y, l, a in best.values():
    pulls, partners, pushed = collections.defaultdict(dict), collections.defaultdict(set), set()
    for (v, kind, s), n in a.items():
        partners[v].add(s); partners[s].add(v)
        if kind == 'pull': pulls[v][s] = n
        else: pushed.add(v)
    R = [v for v in range(len(l)) if v not in pushed]
    if not R: push.append(y)
    by[len(R), tuple(sorted(tuple(sorted(map(int_, pulls[r].values()), reverse=True)) for r in R))].append(y) if (int_ := lambda n: n if isinstance(n, (int, float)) else len(n)) else 0
    for r in R: alone[len(pulls[r]), len(partners[r])].append((l[r], y))
print(len(best), 'graphs;', len(push), 'without a root, lightest', sorted(round(y, 2) for y in push)[:3])
for k, v in sorted(by.items(), key=lambda x: min(x[1]))[:16]: v.sort(); print(k[0], 'roots, moves per puller', k[1], len(v), 'graphs, lightest', [round(y, 2) for y in v[:4]])
print('one root: pullers, partners in all: how heavy it is itself (weight: how often), only in graphs within 1.5 of the lightest')
low = min(y for y, *_ in best.values())
for k, v in sorted(alone.items()): x = collections.Counter(r for r, y in v if y < low + 1.5); x and print(k, dict(sorted(x.items())))
