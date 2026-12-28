"""What came out of searches: look.py LOG.. The level counts the blocks above the next push limit: 13.4 is PL14 with 40% of the way to go... as `breed.py` prints it. Best per size, and how it goes on in time."""
import json, sys, collections
for f in sys.argv[1:]:
    rows = [json.loads(l) for l in open(f)]; key = lambda r: (max(r['loads']), sum(l == max(r['loads']) for l in r['loads']))
    print(f, len(rows), 'builds', len({r['graph'] for r in rows}), 'graphs'); best = {}
    for i, r in enumerate(rows):
        n = r['size']
        if n not in best or key(r) < key(best[n]): best[n] = {**r, 'i': i}
    for n in sorted(best): r = best[n]; print(f"  {n:3} segments: PL{key(r)[0]} in {key(r)[1]} of them, {r['name']}, build {r['i']}, {r['seconds']} s")
    print('  steps:', dict(collections.Counter(r['name'] for r in rows)))
