"""Which start times can one partner give several moves to another? partners.py EXE SPEED: for every word of a victim, the words that pull it more than once, and those that pull AND push it, with the ticks."""
import os, sys; ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools')); import graphs
exe, speed = os.path.abspath(sys.argv[1]), sys.argv[2]; m, c = map(int, speed.split('/')); S = graphs.Space(exe, m, c); norm = lambda w: min(w[i:] + w[:i] for i in range(0, c, 2)); print(len(S.words), 'words,', len({norm(w) for w in S.words}), 'different ones')
for v in [i for i, w in enumerate(S.words) if w == norm(w)]:
    print('victim', S.words[v][::2], 'moves at', S.moves(v))
    for kind in 'pull', 'push':
        rows = [(len(t), S.words[s][::2], sorted(t)) for (s, x), t in S.by[kind].items() if x == v]; print('  ', kind, *[f'{w}:{",".join(map(str, t))}' for n, w, t in sorted(rows, reverse=True)[:14]])
