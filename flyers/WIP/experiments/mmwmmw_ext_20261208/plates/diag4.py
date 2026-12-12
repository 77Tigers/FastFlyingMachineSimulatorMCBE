import sys, time, collections
sys.path.insert(0, '../../../../../tools')
from closed4 import build, S, IMG
from route4 import boxes, tie
import spacetime_route as R
d = build()
base = d.check(); basekeys = {repr(e) for e in base}
need = {(e[2], e[1]) for e in base if e[0] == 'no_carrier'}
cov = collections.defaultdict(set); cand = {}
for b, bx in boxes.items():
    body = d.bodies[b]
    for p in R._box(bx):
        if p in body.cells: continue
        body.cells[p] = ('G',); e = d.check(); del body.cells[p]
        if [x for x in e if repr(x) not in basekeys]: continue
        got = need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
        cand[(b, p)] = got
for k, got in cand.items():
    k2 = tie(*k)
    if k2 != k and k2 not in cand: continue
    for g in got: cov[g].add(k[0])
for n in sorted(need): print(n, sorted(cov.get(n, [])), sum(1 for k, g in cand.items() if n in g))
