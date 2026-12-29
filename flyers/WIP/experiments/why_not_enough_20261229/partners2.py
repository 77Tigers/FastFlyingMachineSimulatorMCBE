"""Do partners say more than the estimate, or than the number of arrows? partners2.py: strain_20261228/out/asked.jsonl has what the estimate expected and what was built. Within one speed, source and size: how the error of the estimate (built - expected) goes with the partners, and the level with the partners at an equal number of arrows (partial correlation)."""
import collections, json, math, os, statistics as st
import compare
groups = collections.defaultdict(list)
for r in map(json.loads, open(os.path.join(compare.HERE, '..', 'strain_20261228', 'out', 'asked.jsonl'))):
    y = [l for s, l in r['built'] if s and 5000 <= s <= 30000]; n = len(r['words'])
    if not y: continue
    near = collections.defaultdict(set)
    for v, _, s, _ in r['arrows']: near[v].add(s); near[s].add(v)
    p = [len(near[i]) for i in range(n)]; groups[r['speed'], r['source'], n].append((st.mean(y), r['expected'], sum(k >= 4 for k in p), max(p), len(r['arrows'])))
def corr(a, b): return st.correlation(a, b) if len(set(a)) > 1 and len(set(b)) > 1 else None
for speed in sorted({k[0] for k in groups}):
    out = []
    for key, R in groups.items():
        if key[0] != speed or len(R) < 25: continue
        y, e, four, most, arrows = map(list, zip(*R)); err = [a - b for a, b in zip(y, e)]; ya, pa, yp = corr(y, arrows), corr(four, arrows), corr(y, four)
        part = (yp - ya * pa) / math.sqrt((1 - ya ** 2) * (1 - pa ** 2)) if None not in (ya, pa, yp) and abs(pa) < .999 and abs(ya) < .999 else None
        out.append((len(R), corr(err, four), corr(err, most), yp, part, corr(y, e)))
    if out:
        m = lambda k: (lambda v: f'{sum(a * b for a, b in v) / sum(a for a, _ in v):+.2f}' if v else '  -  ')([(o[0], o[k]) for o in out if o[k] is not None])
        print(f'{speed} bps, {sum(o[0] for o in out)} graphs in {len(out)} groups: error of the estimate with segments of 4+ partners {m(1)}, with the most partners {m(2)} | level with 4+ partners {m(3)}, at equal arrows {m(4)} | level with the estimate {m(5)}')
