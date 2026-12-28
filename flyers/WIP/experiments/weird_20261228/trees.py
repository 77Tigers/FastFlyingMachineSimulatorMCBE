"""All small trees with segments that do not make their moves in a row, near the back: trees.py EXE OUT MINUTES JOBS --speed 4/12 [--long 8] [--odd 4] [--least 3] [--top 300] [--ways N]
The root is of any kind of word. A chain of LONG segments: each of the first ODD ones may have any word that the one before pushes for LEAST moves or more, the others are pushed for all. Beside it a branch of 0 to 2 segments at any of the first places.
Who pulls what nobody pushes: `Space.dress`. The TOP cheapest by that, then as in helix.py. --ways: at most N graphs of each way to get all start times (classes.py), so that not all are of the same kind."""
import collections, itertools, helix, classes; from helix import graphs
def trees(space, long, odd, least):
    push = space.by['push']; words = range(len(space.words)); after = {w: [x for x in words if len(push[w, x]) >= least] for w in words}; full = {w: next(x for x in words if len(push[w, x]) == space.m or (len(push[w, x]) == space.m - 1 and x in space.plain and not any(len(push[w, y]) == space.m for y in words))) for w in words if any(x in space.plain and len(push[w, x]) >= space.m - 1 for x in words)}
    norm = lambda w: min(w[i:] + w[:i] for i in range(0, len(w), 2)); roots = [i for i, w in enumerate(space.words) if w == norm(w)]
    def chains(w, n): return [()] if not n else [(x, *more) for x in after[w] for more in chains(x, n - 1)]
    for r in roots:
        for head in chains(r, odd):
            row = [r, *head]
            while len(row) <= long and row[-1] in full: row.append(full[row[-1]])
            if len(row) <= long: continue
            main = [(w, i - 1 if i else None) for i, w in enumerate(row)]; yield main
            for at in range(odd + 1):
                for n in (1, 2):
                    for side in chains(row[at], n):
                        if side[0] == row[at + 1]and n == 1: continue
                        yield main + [(w, at if not i else len(main) + i - 1) for i, w in enumerate(side)]
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--long', type=helix.many, default=[8]); add('--odd', type=int, default=4); add('--least', type=int, default=3); add('--top', type=int, default=300); add('--ways', type=int, default=10 ** 9)
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); space = graphs.Space(a.exe, *map(int, a.speed.split('/'))); all_ = []
    for long in a.long:
        for nodes in trees(space, long, a.odd, a.least):
            made = space.dress(nodes); made = made and (space.unfold(1, 0, made[0]), made[1])
            if made: all_.append((made[1], len(all_), made[0]))
    all_.sort(key=lambda x: x[:2]); print(len(all_), 'trees', flush=True); some, count = [], collections.Counter()
    for cost, _, inner in all_:
        g = space.graph(inner); way = classes.way(*g)
        if count[way] < a.ways: count[way] += 1; some.append((f'{way} cost {cost:.1f}', g))
        if len(some) == a.top: break
    helix.run(a, 'trees', some)
