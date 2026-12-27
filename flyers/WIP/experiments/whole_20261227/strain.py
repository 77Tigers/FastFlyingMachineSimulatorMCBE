"""How much the links of a graph pull it apart. A push needs its source BACK blocks behind the victim at that moment, a pull AHEAD in front (middles of the segments); with all moves of all segments known that is a set of wishes x[s] - x[v] = d, and the strain is what is left over at the best places. strain.py MOVES/CYCLE FLYER..  fits BACK and AHEAD and prints the leftovers; from Python: strain(S, words, made)."""
import collections, json, sys
import numpy as np
from thin import graphs, EXE, partners
WISH = dict(push=-2.5, pull=2.5)
def places(S, words):
    """Per segment how far it is at each tick, from the middle of its own cycle."""
    out = []
    for w in words:
        on = [ch == '1' for ch in S.words[w]]; at = np.cumsum([0] + on[:-1]).astype(float); at -= np.arange(len(on)) * S.m / S.cycle; out.append(at - at.mean() )
    return out
def wishes(S, words, made, wish=None):
    """(source, victim, how far the source should be ahead in the frame that moves along)."""
    P = _table(S); wish = wish or WISH; return [(s, v, wish[k] - (P[words[s]][t] - P[words[v]][t])) for (v, t), (k, s) in made.items()]
def _table(S):
    if not hasattr(S, 'at'): S.at = places(S, range(len(S.words)))
    return S.at
def strain(S, words, made, wish=None, each=False):
    n = len(words); W = wishes(S, words, made, wish); A = np.zeros((len(W) + 1, n)); b = np.zeros(len(W) + 1)
    for i, (s, v, d) in enumerate(W): A[i, s], A[i, v], b[i] = 1, -1, d
    A[-1, 0] = 1; x = np.linalg.lstsq(A, b, rcond=None)[0]; r = (A @ x - b)[:-1]; per = np.zeros(n)
    for (s, v, _), q in zip(W, r): per[s] += q * q; per[v] += q * q
    return (float((r ** 2).sum()), per, x) if each else float((r ** 2).sum())
if __name__ == '__main__':
    from offsets import middles
    S = graphs.Space(EXE, *map(int, sys.argv[1].split('/'))); got = collections.defaultdict(list); left = []
    for f in sys.argv[2:]:
        g = graphs.read(EXE, f); i = S.inner(g)
        if not i: continue
        words, made = i; w = json.loads(__import__('subprocess').run([EXE, 'world', f], capture_output=True, text=True).stdout); xs = collections.defaultdict(list); [xs[c[0]].append(c[4]) for c in w['cells']]; at0 = [sum(xs[s]) / len(xs[s]) for s in range(len(words))]
        moved = lambda s, t: S.words[words[s]][:t].count('1')
        for (v, t), (k, s) in made.items(): got[k].append(at0[s] + moved(s, t) - at0[v] - moved(v, t))
    for k in got: v = np.array(got[k]); print(k, 'source ahead at that moment: middle', round(float(np.median(v)), 2), 'spread', round(float(v.std()), 2), 'n', len(v), dict(sorted(collections.Counter(np.round(v).astype(int).tolist()).items())))
