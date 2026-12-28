"""How much should a root give? bare_root.py MOVES/CYCLE: all graphs in the database with one root that is pulled by as many segments as it has moves, by how many moves the root gives, to how many segments; the lightest flyers, and how heavy the root and the heaviest other segment are in the lightest one."""
import collections, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path += [os.path.join(ROOT, 'tools'), os.path.join(ROOT, 'flyers/data')]; import builds, next_step
m, c = map(int, sys.argv[1].split('/')); best = {}
for (w, a), l, _ in builds.Builds().rows(round(10 * m / c, 2)):
    k = repr((w, sorted(a.items(), key=repr))); y = next_step.level(l)
    if len(l) == len(w) and (k not in best or y < best[k][0]): best[k] = y, l, a
num = lambda n: n if isinstance(n, (int, float)) else len(n); by = collections.defaultdict(list)
for y, l, a in best.values():
    pushed = {v for (v, kind, s) in a if kind == 'push'}; R = [v for v in range(len(l)) if v not in pushed]
    if len(R) != 1: continue
    r = R[0]
    if sum(v == r for v, _, s in a) != m: continue
    gives = [(kind, num(n), sum(1 for (v2, k2, s2) in a if v2 == v and k2 == kind) > 1) for (v, kind, s), n in a.items() if s == r]
    by[sum(n for _, n, _ in gives), len(gives), any(x for *_, x in gives)].append((round(y, 2), l[r], max(x for i, x in enumerate(l) if i != r)))
print('moves that the root gives, to how many, does another segment share one of those tasks: graphs, lightest (level, root, heaviest other)')
for k, v in sorted(by.items()): v.sort(); print(k, len(v), v[:3], 'lightest root in flyers within 1 of that:', min(x[1] for x in v if x[0] < v[0][0] + 1))
