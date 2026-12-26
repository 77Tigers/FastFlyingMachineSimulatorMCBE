"""Which number tells best how good a flyer will get? closeness.py PAIRS.jsonl..   (lines {how, before, after}: loads before and after the same treatment, see make_pairs.py)
Of two flyers with the same graph and treatment, does the one with the lower number also end better? Ties count half, so 50 % is luck. 'Better' is measured in several ways, as no single one is right: by PL, by PL and then all segments, and by the blocks above a limit, here
the lowest PL that any flyer of that group reached, minus 1 (so there is no push limit in here that was chosen for one speed)."""
import collections, itertools, json, random, sys
import numpy as np
import screen
above = lambda l, g: sum(max(0, x - g) for x in l); full = lambda l: max(l) + sum(1.6 ** (x - max(l)) for x in l) / 1e3
groups = collections.defaultdict(list)
for f in sys.argv[1:]:
    for r in map(json.loads, open(f)): groups[f, r['how'], len(r['before'])].append((r['before'], r['after']))
C = {'PL': lambda l, g: max(l), "the builder's score: PL, then all": lambda l, g: full(l), 'blocks above the next limit': above, **{f'worth, {t} left': (lambda t: lambda l, g: screen.worth(l, t))(t) for t in (1, 1.5, 2, 3, 5)}, **{f'sum of {b}^load': (lambda b: lambda l, g: sum(b ** (x - max(l)) for x in l) * b ** (max(l) - 20.))(b) for b in (1.6, 2, 3)}}
O = {'PL': lambda l, g: max(l), 'PL, then all': lambda l, g: full(l), 'blocks above': above}; rng = random.Random(0); right = collections.defaultdict(list)
for key, L in groups.items():
    if len(L) < 8: continue
    g = min(max(a) for _, a in L) - 1; pairs = list(itertools.combinations(L, 2)); pairs = rng.sample(pairs, min(len(pairs), 3000))
    for n, f in C.items():
        for o, h in O.items():
            v = [(f(a[0], g) - f(b[0], g)) * (h(a[1], g) - h(b[1], g)) for a, b in pairs if h(a[1], g) != h(b[1], g)]
            if len(v) >= 15: right[n, o].append(np.mean([1 if x > 1e-9 else .5 if x > -1e-9 else 0 for x in v]))
print(sum(len(L) >= 8 for L in groups.values()), 'groups,', sum(len(L) for L in groups.values() if len(L) >= 8), 'flyers; every group counts the same'); print(f'{"":36}' + ''.join(f'{o:>15}' for o in O) + '           all')
for n in sorted(C, key=lambda n: -np.mean([np.mean(right[n, o]) for o in O])): print(f'{n:36}' + ''.join(f'{100 * np.mean(right[n, o]):15.1f}' for o in O) + f'{100 * np.mean([np.mean(right[n, o]) for o in O]):14.1f}')
