"""Is a flyer flat or folded? folds.py FINISHED.jsonl..
Two loops of partners that share a side (two segments that are partners) are like two tiles with a common edge. Seen from the front they lie beside each other (flat) or one is folded over onto the other. Nothing depends on the clock, on numbers of segments or on which mirror image it is."""
import math, os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from rings import *


def edges(L):
    """Pairs of loops with a common side: (i, j, +1 if both go along it in the same direction)."""
    side = lambda p: {(p[k], p[(k + 1) % len(p)]) for k in range(len(p))}
    out = []
    for i in range(len(L)):
        for j in range(i):
            for a, b in side(L[i]):
                if (a, b) in side(L[j]): out.append((i, j, 1))
                elif (b, a) in side(L[j]): out.append((i, j, -1))
    return out
def folds(r, L, E):
    """Per common side 1 if folded, 0 if flat, and a half if a loop does not go round at all."""
    s = [ring(r, p)[1] for p in L]; return [(1 + np.sign(s[i] * s[j]) * same) / 2 for i, j, same in E]


if __name__ == '__main__':
    rows = [r for p in sys.argv[1:] for r in t.graphs.rows_of(p) if r['flies']]; z = []
    for text in dict.fromkeys(r['text'] for r in rows):
        own = [r for r in rows if r['text'] == text]; L = tiles(text); E = edges(L); y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early'))
        A, B = (np.array([folds(r[k], L, E) for r in own]) for k in ('early', 'last')); a, b = A.sum(1), B.sum(1); c = lambda u, v: np.corrcoef(u, v)[0, 1]; rest = y - np.polyval(np.polyfit(W, y, 1), W); z.append(c(a, y) * math.sqrt(len(y)))
        print(own[0]['moves'], 'in a row,', len(own), 'flyers, loops', [len(p) for p in L], f'{len(E)} common sides, folded {a.mean():.1f} after round 3, {b.mean():.1f} at the end, go together {c(a, b):+.2f}; with the end weight {c(a, y):+.2f} (at the end {c(b, y):+.2f}), beside the weight {c(a, rest):+.2f}, luck {len(y) ** -.5:.2f}')
        for n in sorted(set(np.floor(a))): k = np.floor(a) == n; print(f'      {int(n)} folds: {k.sum():3d} flyers end at {y[k].mean():.2f}' + (f' +- {y[k].std(ddof=1) / k.sum() ** .5:.2f}' if k.sum() > 1 else ''), end='')
        print(); [print(f'      sides of {L[i]} and {L[j]}: folded {A[:, k].mean():.0%}, with the end {c(A[:, k], y) if A[:, k].std() else 0:+.2f}') for k, (i, j, _) in enumerate(E)]
