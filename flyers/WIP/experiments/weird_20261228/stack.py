"""A ring at the back in which nobody does everything: stack.py EXE OUT MINUTES JOBS --speed 4/12 [--rings 3,6] [--long 3,4,5] [--pulls 1,2,3] [--far 3] [--chains 1,3]
N segments, each 4 ticks earlier than the one before, so the last one is in time for the first again. Each one gets some of its moves from pullers in front (always the same rule for all of them) and the rest as pushes from the ring
segment before it. In front of every ring segment (or of every third.. one: --chains) is a plain ladder of LONG segments. In tilings a loop segment that is pulled twice is 1 PL lighter than one that is pulled once."""
import itertools, helix; from helix import graphs
def stacks(space, n, long, pulls, far, step):
    m, c = space.m, space.cycle; first = '10' * m + '0' * (c - 2 * m); later = lambda by: first[-(by % c):] + first[:-(by % c)] if by % c else first
    names = {v: k for k, v in enumerate([(i, 0) for i in range(n)] + [(i, k) for i in range(0, n, step) for k in range(1, long + 1)])}; words = {v: space.number[later(-4 * (v[0] + v[1]))] for v in names}; moves = space.moves(words[0, 0])
    for which in itertools.combinations(range(m), pulls):
        ways = [[(d, k) for d in range(n) for k in range(1, min(far, long) + 1) if moves[j] in space.by['pull'][later_word(space, first, -4 * (d + k)), words[0, 0]]] for j in which]
        for who in itertools.product(*ways):
            made = {}; ok = True
            for i in range(n):
                for j in range(m):
                    t = (moves[j] - 4 * i) % c; v = ((i + who[which.index(j)][0]) % n, who[which.index(j)][1]) if j in which else None
                    if v and v not in names: ok = False
                    made[names[i, 0], t] = ('pull', names.get(v)) if v else ('push', names[(i - 1) % n, 0])
            if not ok: continue
            for (i, k), v in names.items():
                if not k: continue
                front = names.get((i, k + 1)); back = min(space.by['pull'][words[i, k + 1], words[i, k]], default=None) if front is not None else None
                for t in space.moves(words[i, k]): made[v, t] = ('pull', front) if t == back else ('push', names[i, k - 1])
            yield ' '.join(f'{j + 1}:{d}.{k}' for j, (d, k) in zip(which, who)), (tuple(words.values()), made)
def later_word(space, first, by): by %= space.cycle; return space.number[first[-by:] + first[:-by] if by else first]
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--rings', type=helix.many, default=[3, 6]); add('--long', type=helix.many, default=[3, 4, 5]); add('--pulls', type=helix.many, default=[1, 2, 3]); add('--far', type=int, default=3); add('--chains', type=helix.many, default=[1, 3])
    a = arg.parse_args(); m, c = map(int, a.speed.split('/')); a.exe = helix.os.path.abspath(a.exe); space = graphs.Space(a.exe, m, c)
    helix.run(a, 'stack', [(f'ring {n}, ladders of {long} at every {s}., pulled {who}', space.graph(g)) for n in a.rings if 4 * n % c == 0 for long in a.long for s in a.chains if n % s == 0 and s < n for p in a.pulls for who, g in stacks(space, n, long, p, a.far, s)])
