"""How light can the root and the first segment of a front be with any help? Only these two are moved from inside: the root pushes the other one P times, whose other moves are pulls from outside; `b`: it pulls the root back once, `o`: all four pulls of the root come from outside. Writes OUT/bound_*.t for contest.py."""
import os, sys
ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..']); sys.path.append(os.path.join(ROOT, 'tools'))
import graphs
w = '101010100000'; later = lambda by: w[-(by % 12):] + w[:-(by % 12)] if by % 12 else w
for back in (True, False):
    for pushes in range(5):
        words, arrows = [later(0)], {}
        if pushes or back: words.append(later(-4))
        if pushes: arrows[1, 'push', 0] = pushes
        def pull(v, start, k):  # of move k, by a segment of its own
            arrows[v, 'pull', len(words)] = 1; words.append(later(start + 2 * k + 2))
        for k in range(3 if back else 4): pull(0, 0, k)
        if back and pushes: arrows[0, 'pull', 1] = 1
        elif back: continue
        if pushes:
            for k in range(4 - pushes): pull(1, -4, 3 - k)
        open(f'{sys.argv[1]}/bound_{"b" if back else "o"}{pushes}.t', 'w').write(graphs.text((words, arrows)))
