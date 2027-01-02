"""Per segment of a built graph: who moves it, what the estimate says it is made of, and what the flyer has. take_apart.py EXE LOG [GRAPH]   (the lightest one of the log without GRAPH)"""
import json, os, sys
sys.path.append('../../../../tools'); import graphs, next_step
exe = os.path.abspath(sys.argv[1]); R = [r for r in graphs.rows_of(sys.argv[2]) if r['loads'] and (len(sys.argv) < 4 or r['graph'].startswith(sys.argv[3]))]
r = min(R, key=lambda r: next_step.level(r['loads'])); s = graphs.estimate(exe, graphs.parse(r['text'])); A = [l.split()[1:] for l in r['text'].splitlines() if l.startswith('arrow')]; W = [l.split()[1] for l in r['text'].splitlines() if l.startswith('word')]
print(r['graph'], 'level', round(next_step.level(r['loads']), 2), 'expected', s['expected'], r['flyer'])
for v, w in enumerate(W):
    by = ' '.join(f"{k[:4]}{n}by{b}" for a, k, b, n in A if int(a) == v); torn = sum(x for a, x in zip(A, s['strain']) if v in (int(a[0]), int(a[2]))); p = s['parts'][v]
    print(f"{v:2} {w} built {r['loads'][v]:2} said {s['loads'][v]:4} weight {s['loads'][v] + .5 * p['power'] - p['redstone'] + .5 * torn ** .5:5.1f}  glue {p['glue']} redstone {p['redstone']} power {p['power']} pistons {p['pistons']} torn {torn:4.1f} extra {s['extra'][v]} stretched {len(s['stretch'][v])} longer {s['longer'][v]}  {by}")
