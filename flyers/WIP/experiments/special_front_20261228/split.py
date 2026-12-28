"""How light can the root be that gives its pushes to one or to several segments, with any help from outside? split.py OUTDIR writes split_*.t for contest.py. In the name: the pushes per segment, and how many of those segments pull the root back once."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs
w = '101010100000'; later = lambda by: w[-(by % 12):] + w[:-(by % 12)] if by % 12 else w
for shares in ((1,), (2,), (3,), (1, 1), (2, 1), (1, 1, 1), (2, 2), (3, 1), (1, 1, 1, 1)):
    for back in (0, 1):
        words, arrows = [later(0)] + [later(-4)] * len(shares), {}
        def pull(v, start, k):
            arrows[v, 'pull', len(words)] = 1; words.append(later(start + 2 * k + 2))
        for v, n in enumerate(shares, 1):
            arrows[v, 'push', 0] = n
            for k in range(4 - n): pull(v, -4, 3 - k)
        for k in range(4 - back): pull(0, 0, k)
        if back: arrows[0, 'pull', 1] = 1
        open(f'{sys.argv[1]}/split_{"_".join(map(str, shares))}_back{back}.t', 'w').write(graphs.text((words, arrows)))
