"""The roots of all four PL14 records push one segment three times and weigh 14: 5 glue, 3 connecting glue, no power, 6 pistons. With pushes for two segments (2 + 1) a root can do without the connecting glue (split.py). shared_root.py EXE FLYER OUT MOST: writes the MOST graphs of least burden in which one of the pushes of the root goes to another segment and somebody close pulls the first one instead. For contest.py; 0.t is the graph itself."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs
exe, flyer, out, most = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3], int(sys.argv[4]); os.makedirs(out, exist_ok=True)
space = graphs.Space(exe, 4, 12); graph = graphs.read(exe, flyer); words, made = space.inner(graph)
links = {v: {v} for v in range(len(words))}
for (v, _), (_, s) in made.items(): links[v].add(s); links[s].add(v)
near = lambda v: {c for a in links[v] for b in links[a] for c in links[b]} - {v}
root = next(v for v in range(len(words)) if all(kind == 'pull' for (x, _), (kind, _) in made.items() if x == v))
found = {}
for (first, t), (kind, s) in made.items():
    if s != root or kind != 'push': continue
    for helper in near(first) - {root}:
        if t not in space.by['pull'][words[helper], words[first]]: continue
        for other in range(len(words)):
            for u in space.by['push'][words[root], words[other]] if other not in (root, first) else ():
                new = dict(made); new[first, t] = 'pull', helper; new[other, u] = 'push', root
                if (other, u) not in made: continue
                g = space.graph((words, new))
                if graphs.whole(g) and (said := graphs.estimate(exe, g)): found[graphs.text(g)] = said['burden'], f'{first} pulled by {helper}, {other} pushed by the root instead of {made[other, u]}'
open(f'{out}/0.t', 'w').write(graphs.text(graph)); print(0, 'record', graphs.estimate(exe, graph)['burden'])
for i, (t, (y, what)) in enumerate(sorted(found.items(), key=lambda one: one[1])[:most], 1): open(f'{out}/{i}.t', 'w').write(t); print(i, what, round(y, 2))
print(len(found), 'in all', file=sys.stderr)
