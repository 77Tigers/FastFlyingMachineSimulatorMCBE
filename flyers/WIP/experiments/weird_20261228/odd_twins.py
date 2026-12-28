"""Twins whose roots have an odd word: odd_twins.py EXE OUT MINUTES JOBS [--long 4,5,6,7] [--far 5]   (3.33 bps)
As in one_half.py the root .1.111 is pulled by the three segments in front of it, but what Q did (the fourth pull of the root, the first move of segment 1) comes from the other twin, which is half a cycle later."""
import itertools, helix, classes, copies; from helix import graphs
def twins(S, long, far):
    N = {w[::2]: i for i, w in enumerate(S.words)}; words = [N['010111']] + [N[w] for w in (['111100', '110011', '001111'] * 9)[:long]]; push, pull = S.by['push'], S.by['pull']; made = {}
    for i in range(1, long + 1):
        for t in push[words[i - 1], words[i]]: made[i, t] = 'push', (0, i - 1)
    for i in range(1, long):
        t = min(pull[words[i + 1], words[i]], default=None)
        if t is not None: made[i, t] = 'pull', (0, i + 1)
    todo = [(v, t) for v in (0, 1) for t in S.moves(words[v]) if (v, t) not in made]
    ways = [[('pull', (b, s)) for b in (0, 1) for s in range(1, min(long, far) + 1) if (b, s) != (0, v) and t in pull[S.later(words[s], 6 * b), words[v]]] for v, t in todo]
    for who in itertools.product(*ways): yield f'odd twins of {long + 1}: ' + ' '.join(f'{v}.{t}<{b}.{s}' for (v, t), (_, (b, s)) in zip(todo, who)), S.unfold(2, 6, (words, {**made, **dict(zip(todo, who))}))
if __name__ == '__main__':
    arg, add = helix.options(__doc__); add('--long', type=helix.many, default=[4, 5, 6, 7]); add('--far', type=int, default=5)
    a = arg.parse_args(); a.exe = helix.os.path.abspath(a.exe); S = copies.Copies(a.exe, 4, 12); helix.run(a, 'odd twins', [(n, S.graph(x)) for l in a.long for n, x in twins(S, l, a.far)])
