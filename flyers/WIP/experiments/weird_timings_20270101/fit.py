"""What makes a rhythm light? Fits the PL of repeating middles on simple properties of a rhythm, and says how far off that is for cycles that were left out of the fit. usage: python fit.py MEASURED.jsonl.."""
import collections, json, sys, itertools
import numpy as np
best = {}
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l)
        if r['pl'] and r['pl'] < 99: best[r['word']] = min(r['pl'], best.get(r['word'], 99))
def look(w):
    """The runs (moves right after each other) and the rests between them in ticks that nobody moves."""
    i = [k for k, b in enumerate(w) if b == '1']; gaps = [(b - a) % len(w) or len(w) for a, b in zip(i, i[1:] + i[:1])]; k = next((k for k, g in enumerate(gaps) if g > 2), 0); gaps = gaps[k + 1:] + gaps[:k + 1]; runs, rests, n = [], [], 1
    for g in gaps:
        if g == 2: n += 1
        else: runs.append(n); rests.append(g - 2); n = 1
    return runs, rests
def facts(w):
    runs, rests = look(w); full = all(r >= 4 for r in rests); n = max(runs); c, m = len(w), w.count('1')
    return dict(one=1, longest=n, uneven=max(runs) != min(runs), uneven_n=(max(runs) != min(runs)) * n, spare=min(1, sum(r - 4 for r in rests)) , mixed_rests=len(set(rests)) > 1, shifts=len(runs) > 2), full
words = [w for w in best if facts(w)[1]]; print(len(words), 'rhythms with full rests only;', len(best) - len(words), 'with half rests')
def solve(names, some):
    A = np.array([[float(facts(w)[0][k]) for k in names] for w in some]); y = np.array([best[w] for w in some], float); return np.linalg.lstsq(A, y, rcond=None)[0]
for names in (['one', 'longest'], ['one', 'longest', 'uneven_n'], ['one', 'longest', 'uneven_n', 'spare'], ['one', 'longest', 'uneven_n', 'mixed_rests'], ['one', 'longest', 'uneven_n', 'mixed_rests', 'shifts']):
    off = []
    for c in sorted({len(w) for w in words}):
        rest = [w for w in words if len(w) != c]; x = solve(names, rest); off += [best[w] - sum(a * float(facts(w)[0][k]) for a, k in zip(x, names)) for w in words if len(w) == c]
    off = np.abs(off); print({k: round(float(v), 2) for k, v in zip(names, solve(names, words))}, f'| cycles left out: off by {off.mean():.2f} on average, within 1: {np.mean(off <= 1):.0%}, within 2: {np.mean(off <= 2):.0%}')
