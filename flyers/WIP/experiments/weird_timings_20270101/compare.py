"""What was measured (the lowest PL over rhythms, steps between segments and seeds) next to what predict.py says. usage: python compare.py MEASURED.jsonl.."""
import json, sys, collections
import predict
best = {}; tries = collections.Counter()
for file in (a for a in sys.argv[1:] if a[0] != "-"):
    for line in open(file):
        r = json.loads(line); key = (r['moves'], r['cycle']); tries[key] += len(r.get('pls', [1]))
        if r['pl'] and r['pl'] < 99 and r['pl'] < best.get(key, (99,))[0]: best[key] = (r['pl'], r['word'], r.get('shift', 4))
off = collections.Counter()
for (m, c), (pl, word, shift) in sorted(best.items(), key=lambda b: b[0][0] / b[0][1]):
    said = (predict.first if "--first" in sys.argv else predict.middle)(m, c); off[round(pl - said)] += 1
    i = [k for k, b in enumerate(word) if b == '1']; gaps = [(b - a) % c or c for a, b in zip(i, i[1:] + i[:1])]
    print(f'{m}/{c} {10 * m / c:.2f} bps, {predict.pistons(m, c)} pistons: said {said}, measured {pl} ({pl - said:+.1f}), gaps {gaps}, step {shift}, {tries[m, c]} builds')
print('measured minus said:', dict(sorted(off.items())))
