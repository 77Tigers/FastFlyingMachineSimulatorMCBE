"""A flyer at 3.33 bps with only ONE half of the start times and no loop (see classes.py): one_half.py EXE OUT MINUTES JOBS [--long 4,5,6,7,8] ...
The root starts mm.mm-wise: its word is .1.111 and not 4 moves in a row, so it wants pullers of the same half for three of its moves. For the last one, and for the first move of the segment in front of it, ONE odd segment Q is enough: 111.1.,
pushed 3 times by segment 3 and once by another one of the plain chain. No second root, no bridge in the chain."""
import itertools, helix, classes; from helix import graphs
def halves(S, long, far):
    N = {w[::2]: i for i, w in enumerate(S.words)}; words = [N['010111']] + [N[w] for w in (['111100', '110011', '001111'] * 9)[:long]]; push, pull = S.by['push'], S.by['pull']
    for at in range(3, long + 1, 3):  # who pushes Q three times
        q = long + 1; all_ = words + [N['111010']]; made = {(q, t): ('push', at) for t in push[all_[at], all_[q]]}
        for i in range(1, long + 1):
            for t in push[all_[i - 1], all_[i]]: made[i, t] = 'push', i - 1
        for i in range(1, long):
            t = min(pull[all_[i + 1], all_[i]], default=None)
            if t is not None: made[i, t] = 'pull', i + 1
        todo = [(v, t) for v in (0, 1, q) for t in S.moves(all_[v]) if (v, t) not in made]
        ways = [[(how, s) for how in ('pull', 'push') for s in range(1, long + 2) if s != v and (how == 'pull' or v == q) and s <= at + far and t in S.by[how][all_[s], all_[v]]] for v, t in todo]
        for who in itertools.product(*ways): yield f'{long} long, Q on {at}, ' + ' '.join(f'{v}.{t}:{how}{s}' for (v, t), (how, s) in zip(todo, who)), (tuple(all_), {**made, **dict(zip(todo, who))})
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--long', type=helix.many, default=[4, 5, 6, 7, 8]); add('--far', type=int, default=3)
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); S = graphs.Space(a.exe, 4, 12); helix.run(a, 'one half', [(classes.way(*(g := S.graph(x)))[2] + ' ' + n, g) for l in a.long for n, x in halves(S, l, a.far)])
