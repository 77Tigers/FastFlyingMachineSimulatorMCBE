"""A back for the good fronts, in steps: backfor.py PULLS EXE OUT MINUTES JOBS --speed 4/12 START.. : tools/breed.py for flyers of which every back segment (nobody pushes it) gives at most 2 pushes, and gets only PULLS of its 4 pulls from the flyer itself, the others from outside; 4 is a whole flyer. Everything but what is outside counts.
`backfor.py pairs EXE FOLDER SEEDS..` makes of those a second pair of ladders on the same two back segments, beside the first.
Of the pulls those are left to the outside that come from furthest ahead. START: graphs of whole flyers, for example of `backfor.py seeds EXE FOLDER`: the two fronts with ladders of several lengths, whose back segments are pulled by any of their segments."""
import os, random, sys
mode = sys.argv.pop(1); sys.argv.insert(1, '2')  # the rule of few.py
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import few, graphs
whole = graphs.build  # before bricks puts its own there
import bricks, breed
bricks.TOTAL, HERE = 10 ** 6, os.path.dirname(os.path.abspath(__file__))


class Back(bricks.Bricks):
    def piece(self, graph):
        words, made = self.inner(graph); names, made = list(graph[0]), dict(made)
        backs, depth, more = few.given(made), {}, 0
        pushed = {v: s for (v, _), (kind, s) in made.items() if kind == 'push'}
        def deep(v, seen=()): return 0 if v not in pushed or v in seen else 1 + deep(pushed[v], (*seen, v))
        backs = {v for v in range(len(names)) if v not in pushed}
        for v in backs:
            pulls = sorted((deep(s), t) for (x, t), (_, s) in made.items() if x == v)
            for _, t in pulls[PULLS:]:
                made[v, t] = 'pull', len(names); names.append(next(self.words[x] for x in self.plain if t in self.by['pull'][x, words[v]]))
        arrows = {}
        for (v, _), (kind, s) in made.items(): arrows[v, kind, s] = arrows.get((v, kind, s), 0) + 1
        return (names, arrows), set()


def build(exe, graph, steps, seed, path, **how):
    if PULLS == 4: return whole(exe, graph, steps, seed, path, **how)
    # Of 8 seeds the builder looks for symmetric flyers with the first four, and in a piece for ladders of equal segments with two of those.
    return bricks.build(exe, graph, steps, seed // 8 * 8 + 2 + seed % 2 if seed % 8 < 4 else seed, path, **how)


def turned(word, by): return word[by % len(word):] + word[:by % len(word)]


def seeds(exe, out):
    os.makedirs(out, exist_ok=True); space, rng, number = graphs.Space(os.path.abspath(exe), 4, 12), random.Random(1), 0
    for core in (f'{HERE}/fronts/one_push_pl13.t', f'{HERE}/../../../extension_bank/n4/n4_40/graph.t'):
        words, arrows = graphs.parse(open(core).read()); two = 1 + max(v for v, _, _ in arrows); unit = two // 2
        for long in range(unit, 12):
            to = lambda s: s // unit * long + s % unit
            for _ in range(8):
                made = {(to(v), k, to(s)): n for (v, k, s), n in arrows.items() if s < two}; w = [words[0]] * (2 * long)
                for b in (0, 1):
                    for i in range(long):
                        w[b * long + i] = next(space.words[x] for x in space.plain if space.words[x] == turned(words[b * unit], 4 * i))
                        if i >= unit: made[b * long + i, 'push', b * long + i - 1] = 4
                    if long > unit:
                        for i in range(unit - 1, long - 1): made[b * long + i, 'push', b * long + i - 1] = 3; made[b * long + i, 'pull', b * long + i + 1] = 1
                near = [(c, i) for c in (0, 1) for i in range(1, long)]
                for _ in range(200):
                    who = rng.choices(near, [1.5 ** -i for _, i in near], k=3); g = dict(made)
                    for b in (0, 1):
                        for c, i in who: key = b * long, 'pull', (b + c) % 2 * long + i; g[key] = g.get(key, 0) + 1
                    if space.inner((w, g)): number += 1; open(f'{out}/{number}.t', 'w').write(graphs.text((w, g))); break
    print(number, 'graphs')


def pairs(exe, out, files):
    os.makedirs(out, exist_ok=True); space, rng, number = graphs.Space(os.path.abspath(exe), 4, 12), random.Random(1), 0
    for file in files:
        words, arrows = graphs.parse(open(file).read()); n, half = len(words), len(words) // 2
        if half > 6: continue  # up to 22 segments
        move = lambda s: s if s % half == 0 else n + s - 1 - (s > half)  # the back segments stay
        made = {a: k for a, k in arrows.items()}
        for (v, kind, s), k in arrows.items():
            if v % half: made[move(v), kind, move(s)] = k
        for (v, kind, s) in [a for a in arrows if a[0] % half == 0]:  # every pull of the back by one of the two pairs
            if rng.random() < .5: k = made.pop((v, kind, s)); made[v, kind, move(s)] = k
        both = words + [words[s] for s in range(n) if s % half]
        done = space.inner((both, made))
        if done and few.fine(done[1]): number += 1; open(f'{out}/{number}.t', 'w').write(graphs.text((both, made)))
    print(number, 'graphs')


if mode == 'piece':  # backfor.py piece PULLS EXE LOG FLYER OUT.t: the graph with what is outside, for check.py
    PULLS = int(sys.argv[1]); row = next(r for r in graphs.rows_of(sys.argv[3]) if r['flyer'] == sys.argv[4])
    open(sys.argv[5], 'w').write(graphs.text(Back(os.path.abspath(sys.argv[2]), 4, 12).piece(graphs.parse(row['text']))[0]))
elif mode == 'pairs': pairs(sys.argv[1], sys.argv[2], sys.argv[3:])
elif mode == 'seeds': seeds(sys.argv[1], sys.argv[2])
else:
    PULLS = int(mode); graphs.Space = Back; graphs.build = build; bricks.Bricks = Back
    breed.main()
