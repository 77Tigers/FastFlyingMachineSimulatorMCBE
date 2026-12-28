"""Puts the front with 1 push per ladder (fronts/one_push_pl13.t) into whole flyers: swap.py EXE OUT FLYER... For every two segments half a cycle apart that push a chain each: when those chains help nobody but the segment that pushes them, with one pull, both chains go and the front comes instead. Writes OUT/*.t: the graph of each flyer (NAME_0.t) and the swapped ones; the front's own back segments become the two that pushed the chains."""
import itertools, os, sys
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.join(HERE, *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs
exe, out = os.path.abspath(sys.argv[1]), sys.argv[2]; os.makedirs(out, exist_ok=True); space = graphs.Space(exe, 4, 12)
bw, ba = graphs.parse(open(f'{HERE}/fronts/one_push_pl13.t').read()); unit = 5  # 0 and 5 are its back segments
for flyer in sys.argv[3:]:
    name = os.path.basename(flyer)[:-6]; graph, loads = graphs.look(exe, flyer); words, arrows = graph
    if len(words[0]) != 12 or words[0].count('1') != 4: continue
    open(f'{out}/{name}_0.t', 'w').write(graphs.text(graph)); number = 0; free = []
    for v, c in {(s, x) for (x, kind, s) in arrows if kind == 'push'}:
        chain, more = set(), {c}
        while more: chain |= more; more = {x for (x, k, s) in arrows if k == 'push' and s in chain} - chain
        away = [(x, k, n) for (x, k, s), n in arrows.items() if s in chain and x not in chain]
        into = {s for (x, k, s) in arrows if x in chain and s not in chain}
        if v not in chain and away == [(v, 'pull', 1)] and into == {v}: free.append((v, c, chain))
    for (v, a, one), (w, b, two) in itertools.permutations(free, 2):
        if v >= w or one & two or v in two or w in one or words[w] != words[v][6:] + words[v][:6]: continue
        turn = next((t for t in range(0, 12, 2) if bw[0][t:] + bw[0][:t] == words[v]), None)
        if turn is None: continue
        keep = [s for s in range(len(words)) if s not in one | two]; new = {s: i for i, s in enumerate(keep)}; n = len(keep)
        to = {0: new[v], unit: new[w], **{s: n + i for i, s in enumerate(x for x in range(2 * unit) if x % unit)}}
        g = [words[s] for s in keep] + [bw[x][turn:] + bw[x][:turn] for x in range(2 * unit) if x % unit]
        made = {(new[x], k, new[s]): c for (x, k, s), c in arrows.items() if x in new and s in new}
        for (x, k, s), c in ba.items():
            if s < 2 * unit: made[to[x], k, to[s]] = made.get((to[x], k, to[s]), 0) + c
        if not graphs.estimate(exe, (g, made)): continue
        number += 1; open(f'{out}/{name}_{number}.t', 'w').write(graphs.text((g, made))); print(f'{name}_{number}: chains of {len(one)} at {v} (load {loads[v]}) and of {len(two)} at {w} (load {loads[w]}); {len(words)} -> {len(g)} segments')
    print(name, 'loads', sorted(loads, reverse=True), len(free), 'free chains,', number, 'swaps')
