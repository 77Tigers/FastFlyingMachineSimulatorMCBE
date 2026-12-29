"""Do spare blocks decide which hole can be filled? slack.py: for the holes of out/holes.jsonl (one segment out, no hints): how often it is as light again, against the spare blocks (limit - load) of the segment, and of the segment together with all that push, pull or are moved by it."""
import collections, json, os, statistics as st
import compare, graphs
exe = os.path.abspath('out/dear.exe'); by = collections.defaultdict(list)
for r in map(json.loads, open('out/holes.jsonl')):
    if not r['more']: by[r['graph'], r['seg']].append(r['level'] <= r['good'] + 1e-6)
rows = []; good = {}
for (n, s), v in by.items():
    if n not in good:
        near = collections.defaultdict(set)
        for l in open(compare.timing(n)):
            p = l.split()
            if p[0] == 'arrow': near[int(p[1])].add(int(p[3])); near[int(p[3])].add(int(p[1]))
        good[n] = graphs.look(exe, compare.bank(n))[1], near
    loads, near = good[n]; top = max(loads); spare = [top - l for l in loads]; rows.append((n, s, st.mean(v), spare[s], sum(spare[x] for x in near[s] | {s}), len(near[s])))
json.dump(rows, open('out/slack.json', 'w'))
def table(k, name):
    print(name); g = collections.defaultdict(list); [g[min(r[k], 6)].append(r[2]) for r in rows]
    for x in sorted(g): print(f'  {x}{"+" if x == 6 else " "}: {len(g[x]):3} holes, filled {st.mean(g[x]):.0%}, never {sum(y == 0 for y in g[x])}, always {sum(y == 1 for y in g[x])}')
table(3, 'spare blocks of the segment'); table(4, 'spare blocks of it and its partners'); table(5, 'number of partners')
print('within a graph: correlation of the share filled with spare here / with partners / number of partners')
for n in good:
    R = [r for r in rows if r[0] == n]; c = lambda k: st.correlation([r[2] for r in R], [r[k] for r in R]) if len({r[k] for r in R}) > 1 and len({r[2] for r in R}) > 1 else float('nan')
    print(f'  {n:32} {len(R):3} {c(3):+.2f} {c(4):+.2f} {c(5):+.2f}  spare blocks in all {sum(max(good[n][0]) - l for l in good[n][0])}')
