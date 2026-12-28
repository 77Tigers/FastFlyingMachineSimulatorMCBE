"""Which rule picks the lightest graph out of a set? rules.py SETS.jsonl..  Gain = how much lighter than the middle of its set the picked one is (one build, so luck included), beside the best that a rule with the level itself could get."""
import collections, json, os, sys; import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), '../../../../tools')); import next_step
def look(r):
    L = r['said']; A = [l.split() for l in r['text'].splitlines() if l.startswith('arrow')]; seg = np.zeros(len(L)); near = collections.defaultdict(set)
    for a, q in zip(A, r['strain']): v, s = int(a[1]), int(a[3]); seg[v] += q; seg[s] += q; near[v].add(s); near[s].add(v)
    pair = max(L[int(a[1])] + L[int(a[3])] for a in A) / 2; three = np.sort([len(near[v]) for v in range(len(L))])[::-1]
    return dict(level=next_step.level(L), pair=pair, four=(seg ** 2).sum() ** .25, total=np.sqrt(seg.sum() / 2), worst=np.sqrt(seg.max()), sum=np.log(sum(1.6 ** x for x in L)) / np.log(1.6), top=max(L), partners=float(three[0]), busy=float(sum(max(0, x - 2) for x in three)), dead=float(sum(not any(a[3] == str(v) for a in A) for v in range(len(L)))), size=float(len(L)), **{f'b{b}': np.log(sum(float(b) ** x for x in L)) / np.log(b) for b in (1.3, 1.6, 2, 2.5, 3, 5)})
BASES = (1.3, 1.6, 2, 2.5, 3, 5)
D = {f: [dict(look(r), y=r['level'], set=r['set']) for r in map(json.loads, open(f)) if r['level'] is not None] for f in sys.argv[1:]}
def sets(R): g = collections.defaultdict(list); [g[r['set']].append(r) for r in R]; return [v for v in g.values() if len(v) >= 4]
def centred(R, names):
    X, y = [], []
    for s in sets(R): M = np.array([[r[k] for k in names] for r in s]); z = np.array([r['y'] for r in s]); X.append(M - M.mean(0)); y.append(z - np.median(z))
    return np.concatenate(X), np.concatenate(y)
def gain(R, rule):
    g = [(np.median([r['y'] for r in s]) - np.mean([r['y'] for r in s if rule(r) <= min(map(rule, s)) + 1e-9])) for s in sets(R)]; return np.mean(g), np.std(g) / len(g) ** .5
RULES = {'level (as it was)': dict(level=1), 'burden': dict(pair=1, four=1), **{f'base {b}': {f'b{b}': 1} for b in BASES}, **{f'base {b} + {c} strain': {f'b{b}': 1, 'four': c} for b in (1.6, 2, 3) for c in (.2, .5)}, 'base 2 + pair': dict(b2=1, pair=1), 'base 2, size taken off': dict(b2=1, size=-.1)}
print(f"{'':26}", *[f'{os.path.basename(f)[5:-6]:>14}' for f in D], '      mean'); print(f"{'the lightest itself':26}", *[f'{gain(R, lambda r: r["y"])[0]:14.2f}' for R in D.values()])
for n, w in RULES.items():
    g = [gain(R, lambda r: sum(c * r[k] for k, c in w.items())) for R in D.values()]; print(f'{n:26}', *[f'{a:+7.2f}+-{b:.2f}' for a, b in g], f'{np.mean([a for a, _ in g]):+9.3f}')
for names in (['level', 'four'], ['level', 'pair', 'four'], ['level', 'pair', 'sum', 'four', 'busy'], ['level', 'pair', 'sum', 'total', 'worst', 'busy', 'partners', 'dead', 'size']):
    row = []
    for f in D:
        XY = [centred(R, names) for q, R in D.items() if q != f]
        if not XY: continue
        c = np.linalg.lstsq(np.concatenate([x for x, _ in XY]), np.concatenate([y for _, y in XY]), rcond=None)[0]; row.append(gain(D[f], lambda r: sum(a * r[k] for a, k in zip(c, names))))
    if row: print('learned from the others:', '+'.join(names), *[f'{a:+.2f}+-{b:.2f}' for a, b in row], c.round(2), f'{np.mean([a for a, _ in row]):+.3f}' if row else '')
