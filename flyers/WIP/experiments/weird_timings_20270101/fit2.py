"""Third version of the prediction: regular rhythms (one run and one rest, over and over) and mixed ones apart. Says how far off it is for cycles that were left out. usage: python fit2.py MEASURED.jsonl.."""
import json, os, sys; import numpy as np
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')); import predict_pl
best = {}
for f in sys.argv[1:]:
    for l in open(f):
        r = json.loads(l)
        if r['pl'] and r['pl'] < 99: best[r['word']] = min(r['pl'], best.get(r['word'], 999))
best = {w: p for w, p in best.items() if min(predict_pl.look(w)[1]) >= 4}
def facts(w):
    runs, still = predict_pl.look(w); return dict(one=1, longest=max(runs), mixed=len(set(runs)) > 1 or len(set(still)) > 1, runs=len(set(runs)) > 1, runs_n=(len(set(runs)) > 1) * max(runs), rests=len(set(still)) > 1, many=len(runs) > 2 and (len(set(runs)) > 1 or len(set(still)) > 1), cycle=(len(set(runs)) > 1 or len(set(still)) > 1) * len(w) / 10)
def solve(names, some): return np.linalg.lstsq(np.array([[float(facts(w)[k]) for k in names] for w in some]), np.array([best[w] for w in some], float), rcond=None)[0]
def out(words, names):
    off = []
    for c in sorted({len(w) for w in words}):
        rest = [w for w in words if len(w) != c]; x = solve(names, rest); off += [best[w] - sum(a * float(facts(w)[k]) for a, k in zip(x, names)) for w in words if len(w) == c]
    off = np.abs(off); print(len(words), {k: round(float(v), 2) for k, v in zip(names, solve(names, words))}, f'off by {off.mean():.2f}, within 1: {np.mean(off <= 1):.0%}, within 2: {np.mean(off <= 2):.0%}, most {off.max():.1f}')
regular = [w for w in best if not facts(w)['mixed']]; mixed = [w for w in best if facts(w)['mixed']]
out(regular, ['one', 'longest'])
for names in (['one', 'longest'], ['one', 'longest', 'runs'], ['one', 'longest', 'runs', 'rests'], ['one', 'longest', 'runs', 'rests', 'many'], ['one', 'longest', 'runs', 'cycle'], ['one', 'longest', 'runs', 'rests', 'cycle'], ['one', 'longest', 'runs_n', 'rests', 'many']): out(mixed, names)
for w in sorted(regular, key=lambda w: (w.count('1'), len(w))): print(f"{w.count('1')}/{len(w)}:{predict_pl.look(w)[0]}:{best[w]}", end='  ')
