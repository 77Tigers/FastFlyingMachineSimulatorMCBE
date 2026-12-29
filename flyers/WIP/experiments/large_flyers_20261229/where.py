"""Where are builds of a large graph too heavy? where.py EXE FLYER STEPS SEEDS JOBS: builds the graph of a flyer that exists from nothing, and shows per segment how often it is above the push limit of that flyer, and whether the heavy ones come independently (then a flyer with all light is just bad luck that adds up). Builds stay in out/where."""
import collections, concurrent.futures, json, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs, next_step
exe, flyer, steps, seeds, jobs = os.path.abspath(sys.argv[1]), sys.argv[2], *map(int, sys.argv[3:6])
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out', 'where'); os.makedirs(out, exist_ok=True)
graph, loads = graphs.look(exe, flyer); n, limit = len(loads), max(loads); name = os.path.basename(flyer)[:-6]
print(n, 'segments, the flyer that exists:', round(next_step.level(loads), 2), loads)
def one(seed):
    l = graphs.build(exe, graph, steps, seed, f'{out}/{name}_{steps}_{seed}', builders=1)
    return seed, l
with concurrent.futures.ThreadPoolExecutor(jobs) as pool: rows = [r for r in pool.map(one, range(seeds)) if r[1]]
with open(f'{out}/{name}_{steps}.json', 'w') as f: json.dump(dict(graph=graphs.text(graph), old=loads, rows=rows), f)
over = [sum(l[v] > limit for _, l in rows) for v in range(n)]
par = {v: s for v, k, s in graph[1] if k == 'push'}
def deep(v, seen=()): return 0 if v not in par or v in seen else 1 + deep(par[v], (*seen, v))
kids = collections.Counter(par.values()); partners = [len({s for v, _, s in graph[1] if v == x} | {v for v, _, s in graph[1] if s == x}) for x in range(n)]
print(f'of {len(rows)} builds, segments above {limit}:', sorted((sum(x > limit for x in l), max(l)) for _, l in rows))
for v in sorted(range(n), key=lambda v: -over[v]):
    if over[v]: print(f'  segment {v:2} depth {deep(v):2} partners {partners[v]} pushes {kids[v]}: too heavy in {over[v]}, the flyer that exists has {loads[v]}, lightest here {min(l[v] for _, l in rows)}')
p = 1
for v in range(n): p *= 1 - over[v] / len(rows)
print('segments never too heavy:', sum(not o for o in over), '| if they were independent, chance of a build with all light:', round(p, 5))
