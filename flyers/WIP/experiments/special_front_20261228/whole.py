"""The same question in a whole flyer: whole.py EXE FLYER OUT. Writes one graph per way to give a segment of this flyer one or two pushes less, and to have those moves made by pulls of segments that are close to it. OUT/changes/*.t for contest.py; the graph itself is 0.t."""
import itertools, os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs
exe, flyer, out = os.path.abspath(sys.argv[1]), *sys.argv[2:4]; os.makedirs(f'{out}/changes', exist_ok=True)
space = graphs.Space(exe, 4, 12); graph = graphs.read(exe, flyer); words, made = space.inner(graph)
links = {v: {v} for v in range(len(words))}
for (v, _), (_, s) in made.items(): links[v].add(s); links[s].add(v)
near = lambda v: {c for a in links[v] for b in links[a] for c in links[b]} - {v}
texts = {graphs.text(graph): 'record'}
for v in range(len(words)):
    pushed = [t for (x, t), (kind, _) in made.items() if x == v and kind == 'push']
    ways = {t: [s for s in near(v) if t in space.by['pull'][words[s], words[v]]] for t in pushed}
    for count in (1, 2):
        for ticks in itertools.combinations(pushed, count):
            for who in itertools.product(*(ways[t] for t in ticks)):
                if count == 2 and not set(who) <= links[v] | set(who[:1]): continue  # at most one new partner
                new = dict(made); new.update({(v, t): ('pull', s) for t, s in zip(ticks, who)})
                g = space.graph((words, new))
                if graphs.whole(g) and graphs.estimate(exe, g): texts.setdefault(graphs.text(g), f'{v} {count} {who}')
burden = lambda t: graphs.estimate(exe, graphs.parse(t))['burden']
for i, (t, what) in enumerate([*list(texts.items())[:1], *sorted(list(texts.items())[1:], key=lambda one: burden(one[0]))]): open(f'{out}/changes/{i}.t', 'w').write(t); print(i, what, round(burden(t), 2))
