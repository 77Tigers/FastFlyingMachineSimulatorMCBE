"""Does 'every block that is too heavy goes away with its own chance' describe what polishing does? block_chances.py PAIRS.jsonl..   (lines {how, before, after})
For every flyer and every whole push limit g from 1 to 3 below its own: did it reach g? Against the number of blocks n above g: the model says p^n, with one p for each graph and treatment (learned from the other flyers of it, and a little from all graphs). Compared, by the mean log loss in bits, with
the share of flyers of that graph that made this step of PL, which knows nothing of the loads."""
import collections, json, sys
import numpy as np
R = [r for f in sys.argv[1:] for r in map(json.loads, open(f))]; G = collections.defaultdict(list); above = lambda l, g: sum(max(0, x - g) for x in l)
for r in R: G[r['how']].append(r)
grid = np.linspace(.02, .995, 80); bits = {'one chance per block': [], 'only the graph': [], 'nothing known': []}; table = collections.defaultdict(list)
def cases(L): return [(above(r['before'], max(r['before']) - k), k, max(r['after']) <= max(r['before']) - k) for r in L for k in (1, 2, 3)]
every = cases(R); prior = np.array([sum(np.log(p ** n if ok else 1 - p ** n + 1e-9) for n, _, ok in every[::7]) for p in grid]); prior = (prior - prior.max()) / len(every[::7]) * 3  # worth 3 cases
base = {k: np.mean([ok for _, j, ok in every if j == k]) for k in (1, 2, 3)}
for how, L in G.items():
    if len(L) < 12: continue
    for i, r in enumerate(L):
        rest = cases(L[:i] + L[i + 1:]); ll = prior + np.array([sum(np.log(p ** n if ok else 1 - p ** n + 1e-9) for n, _, ok in rest) for p in grid]); w = np.exp(ll - ll.max()); w /= w.sum()
        for n, k, ok in cases([r]):
            q = float(w @ grid ** n); a = [o for _, j, o in rest if j == k]; share = (sum(a) + 2 * base[k]) / (len(a) + 2)
            for name, x in (('one chance per block', q), ('only the graph', share), ('nothing known', base[k])): x = min(max(x, .002), .998); bits[name].append(-np.log2(x if ok else 1 - x))
            table[min(9, int(q * 10))].append(ok)
print(len(bits['nothing known']), 'questions;', {k: round(float(np.mean(v)), 3) for k, v in bits.items()}, 'bits wrong per question (lower is better)')
for b in sorted(table): print(f'said {b * 10:2}-{b * 10 + 10} %: happened {100 * np.mean(table[b]):.0f} % of {len(table[b])}')
