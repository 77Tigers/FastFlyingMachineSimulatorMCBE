"""Backs that reach back as little as possible, with words of any kind, for any speed: compact.py EXE OUT MINUTES JOBS --speed M/C [--long 6] [--odd 3] [--least 2] [--top 200] [--per 6]
one_half.py found by thinking that a root with an odd word needs nobody far away at 3.33 bps. This asks the same for all words: a root of any word, a chain (the first ODD segments of any word that is pushed LEAST moves or more by the one before,
then all moves in a row), and beside it none or one odd segment on any of the first places. A move that is left goes to who costs least: a new partner costs 1, a partner that already has two .5 more, a block too far or too near .3.
The TOP cheapest are built, but at most PER of one way (classes.way with the word of the root)."""
import collections, helix, classes; from helix import graphs
def dress(S, nodes):
    push, pull = S.by['push'], S.by['pull']; depth, kids, friends, made, todo, total = [], collections.defaultdict(list), [set() for _ in nodes], {}, [], 0
    for i, (_, p) in enumerate(nodes):
        depth.append(0 if p is None else depth[p] + 1)
        if p is not None: kids[p].append(i); friends[i].add(p); friends[p].add(i)
    for v, (w, p) in enumerate(nodes):
        pushed = push[nodes[p][0], w] if p is not None else (); back = {t: s for s in kids[v] for t in S.moves(w) if t in pull[nodes[s][0], w]}; first = min(back, default=None)
        for t in S.moves(w):
            if t in back and (t == first or t not in pushed): made[v, t] = 'pull', back[t]
            elif t in pushed: made[v, t] = 'push', p
            else: todo.append((v, t))
    for v, t in todo:
        def cost(how, s): ahead = (depth[s] - depth[v]) * (1 if how == 'pull' else -1); return (0 if s in friends[v] else 1 + .5 * max(0, len(friends[s]) - 1)) + .3 * max(0, ahead - 2) + .6 * max(0, 1 - ahead)
        can = [(cost(how, s), how, s) for s in range(len(nodes)) if s != v for how in ('pull', 'push') if t in S.by[how][nodes[s][0], nodes[v][0]]]
        if not can: return None
        c, how, s = min(can); total += c; made[v, t] = how, s; friends[v].add(s); friends[s].add(v)
    return ([w for w, _ in nodes], made), total + sum(max(0, len(f) - 3) for f in friends)
def trees(S, long, odd, least):
    push = S.by['push']; words = range(len(S.words)); after = {w: [x for x in words if len(push[w, x]) >= least] for w in words}; norm = lambda w: min(w[i:] + w[:i] for i in range(0, len(w), 2))
    def full(w): return max((x for x in S.plain), key=lambda x: len(push[w, x]))
    def chains(w, n): return [()] if not n else [(x, *more) for x in after[w] for more in chains(x, n - 1)]
    for r in (i for i, w in enumerate(S.words) if w == norm(w)):
        for head in chains(r, odd):
            row = [r, *head]
            while len(row) <= long: row.append(full(row[-1]))
            if any(not push[a, b] for a, b in zip(row, row[1:])): continue
            main = [(w, i - 1 if i else None) for i, w in enumerate(row)]; yield main
            for at in range(min(long, 5)):
                for q in after[row[at]]: yield main + [(q, at)]
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--long', type=helix.many, default=[6]); add('--odd', type=int, default=3); add('--least', type=int, default=2); add('--top', type=int, default=200); add('--per', type=int, default=6); add('--show', action='store_true'); add('--roots', type=int, help='only graphs with so many segments that nobody pushes')
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); S = graphs.Space(a.exe, *map(int, a.speed.split('/'))); all_ = []
    for long in a.long:
        for nodes in trees(S, long, a.odd, a.least):
            made = dress(S, nodes)
            if made: all_.append((round(made[1], 2), len(all_), made[0]))
    all_.sort(key=lambda x: x[:2]); print(len(all_), 'graphs', flush=True); some, count = [], collections.Counter()
    for cost, _, inner in all_:
        g = S.graph(inner)
        if not graphs.whole(g) or a.roots not in (None, classes.way(*g)[0]): continue
        way = str(classes.way(*g)) + ' ' + g[0][0][::2]
        if count[way] < a.per: count[way] += 1; some.append((f'{way} cost {cost}', g))
        if len(some) == a.top: break
    if a.show: [print(n) for n, _ in some]
    else: helix.run(a, 'compact', some)
