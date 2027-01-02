"""Do the additions of the estimate to single segments fit flyers that searches made light? For every segment of the lightest build per graph: built minus said, by what the estimate added for stretching or power elsewhere. strained.py EXE MOST LOG..  (graphs with a level up to MOST)"""
import collections, json, os, statistics as st, sys
sys.path.append('../../../../tools'); import graphs, next_step
exe, most, best = os.path.abspath(sys.argv[1]), float(sys.argv[2]), {}
for f in sys.argv[3:]:
    for r in graphs.rows_of(f):
        if r.get('loads') and r.get('text') and (l := next_step.level(r['loads'])) <= most and l < best.get(r['graph'], (99,))[0]: best[r['graph']] = l, r['loads'], r['text']
print(len(best), 'graphs'); got = collections.defaultdict(list); whole = []
for l, loads, text in best.values():
    s = graphs.estimate(exe, graphs.parse(text))
    if not s or 'text' not in s['timing'] : continue
    pushed = collections.Counter(); pulled = collections.Counter()
    torn = [0.0] * len(loads); A = [l.split() for l in text.splitlines() if l.startswith('arrow')]; assert len(A) == len(s['strain'])
    for a, x in zip(A, s['strain']): torn[int(a[1])] += x; torn[int(a[3])] += x
    for line in text.splitlines():
        p = line.split()
        if p[:1] == ['arrow']: (pushed if p[2] == 'push' else pulled)[int(p[1])] += int(float(p[4]))
    n = len(loads); whole.append(s['expected'] - l)
    for v in range(n):
        d = loads[v] - s['loads'][v]
        got['moves pulled', pulled[v]].append(d); got['stretched with', len(s['stretch'][v])].append(d); got['longer', len(s['longer'][v])].append(d)
        got['strain', min(5, int(torn[v] ** .5))].append(d); got['power beside', s['parts'][v]['power']].append(d); got['pistons', s['parts'][v]['pistons']].append(d)
print('whole flyers: expected - built', round(st.median(whole), 2))
for k in sorted(got): print(*k, len(got[k]), f'built - said {st.fmean(got[k]):.2f}')
