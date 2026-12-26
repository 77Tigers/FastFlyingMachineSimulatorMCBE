"""Loops of a graph as rings in space: how does each go round its own middle, seen from the front? rings.py FINISHED.jsonl
In a loop of 5 alone the largest step round the axis (in half turns) tells the builds that got stuck from all others. Is it so for the loops in large flyers, does it change after round 3, and does it tell how a flyer ends?"""
import os, sys
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
from shapes import *
from choices import inside
from hidden import guess


def loops(text, longest=6):
    """The loops of partners (by push or pull, whoever brings the piston) that no shorter way crosses."""
    to = collections.defaultdict(set)
    for v, k, s in t.graphs.parse(text)[1]:
        to[s].add(v); to[v].add(s)
    found = {}
    def go(path):
        for v in to[path[-1]]:
            if v == path[0] and len(path) > 2: found[frozenset(path)] = tuple(path)
            elif v > path[0] and v not in path and len(path) < longest: go(path + [v])
    for s in list(to): go([s])
    chord = lambda p: any(b in to[a] and (p.index(b) - p.index(a)) % len(p) not in (1, len(p) - 1) for a in p for b in p if a != b)
    return [p for p in found.values() if not chord(p)]
def tiles(text):
    """The shortest loops that all others can be put together from: no loop that is only the outline of others."""
    basis, out = {}, []
    for p in sorted(loops(text), key=lambda p: (len(p), sorted(p))):
        v = {frozenset((p[k], p[(k + 1) % len(p)])) for k in range(len(p))}
        while v and (top := max(v, key=sorted)) in basis: v = v ^ basis[top]
        if v: basis[max(v, key=sorted)] = v; out.append(p)
    return out
def ring(r, loop):
    """Largest step round the middle in half turns, turns in all (which way: the sign), and how large it is."""
    c = collections.defaultdict(list)
    for v, s, y, z, x in r['pistons']:
        if s in loop and v in loop:
            i, j = loop.index(s), loop.index(v)
            if (j - i) % len(loop) in (1, len(loop) - 1): c[i if (j - i) % len(loop) == 1 else j].append((y, z))
    m = np.array([np.mean(c[k], 0) for k in range(len(loop))]); m = m - m.mean(0); a = np.arctan2(m[:, 1], m[:, 0]); d = (np.roll(a, -1) - a + np.pi) % (2 * np.pi) - np.pi
    return np.abs(d).max() / np.pi, round(d.sum() / 2 / np.pi), float(np.sqrt((m ** 2).sum(1).mean()))


if __name__ == '__main__':
    rows = [r for r in t.graphs.rows_of(sys.argv[1]) if r['flies']]
    for text in dict.fromkeys(r['text'] for r in rows):
        own = [r for r in rows if r['text'] == text]; L = loops(text); y, W = (np.array([end(r[k]['loads']) for r in own]) for k in ('last', 'early'))
        print(own[0]['moves'], 'in a row,', len(own[0]['last']['loads']), 'segments, loops of', sorted(map(len, L)))
        if not L: continue
        A, B = (np.array([[ring(r[k], p) for p in L] for r in own]) for k in ('early', 'last')); rest = y - np.polyval(np.polyfit(W, y, 1), W); corr = lambda a, b: np.corrcoef(a, b)[0, 1] if a.std() > 0 else 0.
        sign = [M[:, :, 1].copy() for M in (A, B)]; A[:, :, 1], B[:, :, 1] = abs(A[:, :, 1]), abs(B[:, :, 1])
        for i, p in enumerate(L if len(sys.argv) > 2 else []):
            print(f'   loop of {len(p)}: turns after round 3', dict(sorted(collections.Counter(A[:, i, 1].astype(int)).items())), 'at the end', dict(sorted(collections.Counter(B[:, i, 1].astype(int)).items())), f'the same in {np.mean(A[:, i, 1] == B[:, i, 1]):.0%}',
                  '| end weight by turns', ' '.join(f'{int(k)}: {y[A[:, i, 1] == k].mean():.2f}+-{y[A[:, i, 1] == k].std() / max(1, (A[:, i, 1] == k).sum() - 1) ** .5:.2f}' for k in sorted(set(A[:, i, 1]))), f'| largest step with the end {corr(A[:, i, 0], y):+.2f}, beside the weight {corr(A[:, i, 0], rest):+.2f}; size {corr(A[:, i, 2], y):+.2f}, {corr(A[:, i, 2], rest):+.2f}')
        # Which way round each ring goes, against the first: the mirror image is the same flyer.
        ways = [[tuple((r * next((x for x in r if x), 1)).astype(int)) for r in M] for M in sign]; seen = collections.Counter(ways[0]); 
        rng = np.random.default_rng(0); codes = np.array([list(seen).index(w) for w in ways[0]])
        def ratio(v): inside_ = sum(((v[codes == k] - v[codes == k].mean()) ** 2).sum() for k in range(len(seen))); return 1 - inside_ / ((v - v.mean()) ** 2).sum()
        luck = [ratio(rng.permutation(y)) for _ in range(500)]
        print(f'   ways round: {len(seen)} of {3 ** len(L)} at round 3, the same at the end in {np.mean([a == b for a, b in zip(*ways)]):.0%} (two flyers share it in {sum(n * (n - 1) for n in seen.values()) / len(y) / (len(y) - 1):.0%}); says {ratio(y):.0%} of the end weight, luck {np.mean(luck):.0%} +- {np.std(luck):.0%}; beside the weight {ratio(rest):.0%}')
        for k, n in seen.most_common(4): print('      ', k, n, f'{y[codes == list(seen).index(k)].mean():.2f} +- {y[codes == list(seen).index(k)].std() / n ** .5:.2f}')
        X = np.c_[A[:, :, 0], A[:, :, 2]]; print(f'   left out: weight {guess(W[:, None], y):+.2f}, with the rings {guess(np.c_[W, X], y):+.2f}')
