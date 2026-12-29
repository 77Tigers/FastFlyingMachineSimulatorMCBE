"""Shows out/mend.jsonl: per graph and way the level at the start and at the end; the middle over seeds, and the mean difference against `on`."""
import collections, json, math, os, statistics as st, sys
import compare, next_step
rows = [r for r in map(json.loads, open(f'{compare.HERE}/out/mend.jsonl')) if len(sys.argv) < 2 or r['seconds'] == float(sys.argv[1])]; got = collections.defaultdict(list); ways = []
for r in rows:
    got[r['graph'], r['way']].append(r); ways += [r['way']] if r['way'] not in ways else []
names = list(dict.fromkeys(r['graph'] for r in rows)); lv = lambda r, k: next_step.level(r[k])
names = [n for n in names if all(got[n, w] for w in ways)]
for n in names: print(f"{n[:34]:34} start {st.mean(lv(r, 'first') for r in got[n, ways[0]]):.2f}", ' | '.join(f"{w} {st.mean(lv(r, 'loads') for r in got[n, w]):.2f} (tries {st.mean(r['tries'] for r in got[n, w]):.0f}, wins {st.mean(r['wins'] for r in got[n, w]):.0f})" for w in ways if got[n, w]))
base = ways[0]
for w in ways[1:]:
    d = [st.mean(lv(r, 'loads') for r in got[n, w]) - st.mean(lv(r, 'loads') for r in got[n, base]) for n in names if got[n, w] and got[n, base]]
    if len(d) > 1: print(f'{w} against {base}: {st.mean(d):+.2f} +- {st.stdev(d) / math.sqrt(len(d)):.2f}')
