"""How far away are the segments that can pull a back, for every rhythm of the back: rhythm.py EXE. Only timing, no blocks. Depth: push steps from a back. The others may have any rhythm; a step counts from MOST pushes of the 4 on (2: the other two are pulls). For one back alone, two equal copies any time apart, and two different backs."""
import itertools, os, sys
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
space = graphs.Space(os.path.abspath(sys.argv[1]), 4, 12); W = range(len(space.words)); pull, push = space.by['pull'], space.by['push']
turns = lambda w: {space.words[w][-t:] + space.words[w][:-t] for t in range(12)}
kinds = {}
for w in W: kinds.setdefault(min(turns(w)), w)
print(len(W), 'words,', len(kinds), 'rhythms')
times = lambda w: [t for t in range(12) if space.words[w][t] == '1']


def depths(back, most):
    deep, now = {back: 0}, [back]
    while now:
        new = {v for s in now for v in W if v not in deep and len(push[s, v]) >= most}
        for v in new: deep[v] = deep[now[0]] + 1
        now = sorted(new)
    return deep


def cost(back, fronts):
    """Depths of the nearest pullers, one for every move, each pull by any of them; None if some move has none."""
    out = []
    for t in sorted({t for x in W for t in pull[x, back]}):
        can = [d[x] for d, own in fronts for x in d if t in pull[x, back] and not (own and d[x] == 0)]
        if can: out.append(min(can))
    return sorted(out) if len(out) == 4 else None


print('most moves of one segment that one other can pull / push, per rhythm of the pulled one:')
for name, w in kinds.items(): print(' ', name, max(len(pull[x, w]) for x in W), '/', max(len(push[x, w]) for x in W))
for most in (4, 3, 2, 1):
    D = {w: depths(w, most) for w in W}
    print(f'steps of {most} or more pushes')
    for name, w in kinds.items():
        alone = cost(w, [(D[w], True)])
        two = {}
        for u in W:
            c = cost(w, [(D[w], True), (D[u], False)]); back = cost(u, [(D[u], True), (D[w], False)])
            if c and back: two[u] = (max(c + back), sum(c + back), c, back)
        copy = [two[u] for u in two if space.words[u] in turns(w)]
        print(f'  back {name}: alone {alone}; with an equal copy {min(copy)[2] if copy else None}; with any other back', *(min(two.items(), key=lambda x: x[1])[1][2:] if two else [None]))

print('two equal copies, every back pushes two segments, and those four make the four pulls of each back; ways, with the ticks between the copies and the pushes to each segment')
later = lambda w, t: next(x for x in W if space.words[x] == space.words[w][-t % 12:] + space.words[w][:-t % 12]) if t % 12 else w
def matched(b, four):
    ts = sorted({t for x in W for t in pull[x, b]})
    return any(all(t in pull[x, b] for t, x in zip(ts, p)) for p in itertools.permutations(four))
for name, w in kinds.items():
    for k in (1, 2):
        ways = {}
        for by in range(2, 12, 2):
            for a, b in itertools.combinations_with_replacement(W, 2):
                if min(len(push[w, a]), len(push[w, b])) >= k and matched(w, (a, b, later(a, by), later(b, by))) and matched(later(w, by), (a, b, later(a, by), later(b, by))): ways.setdefault(by, []).append((space.words[a], space.words[b]))
        print(' ', name, f'{k}+{k} pushes:', {by: len(v) for by, v in ways.items()} or 'impossible', next(iter(ways.values()))[:2] if ways else '')
