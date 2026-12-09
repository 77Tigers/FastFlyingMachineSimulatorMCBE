"""Coverage test of clean ring6 chains: is every carrier need coverable by one tied pad cell?  Runs chains of
FILE from index i for up to 4.5 s and appends verdicts to cover.jsonl.   python cover.py FILE i"""
import sys, json, time
import ring6
from spacetime import nb, sx
from spacetime_route import _key
t0 = time.time()
import os
ADJ = bool(os.environ.get('ADJ'))
chains = json.load(open(sys.argv[1])); i0 = int(sys.argv[2])
NAMES = ['X%d' % i for i in range(6)]
def tie(b, p): return (NAMES[(NAMES.index(b) + 3) % 6], ring6.R(p))
out = open('cover.jsonl', 'a')
i = i0
while i < len(chains) and time.time() - t0 < 4.0:
    c = chains[i]
    d = ring6.design(c['o'], [tuple(x) for x in c['p']], tuple(c['shift']))
    base = d.check(); bk = {_key(x) for x in base}
    need = {(x[2], x[1]) for x in base if x[0] == 'no_carrier'}
    left = set(need)
    by = {}
    for p in d.pistons:
        for t in range(6):
            if (p.name, t) not in left: continue
            for b, B in d.bodies.items():
                if not B.word[t]: continue
                for q in nb(p.P[t]) + [sx(p.P[t], -1)]:
                    by.setdefault((p.name, t), set()).add((b, sx(q, -B.D[t])))
    tested = {}
    for nd in sorted(need):
        if nd not in left: continue
        for (b, q) in by.get(nd, ()):
            if (b, q) in tested: continue
            if q in d.bodies[b].cells: continue
            if ADJ and not any(r in d.bodies[b].cells and d.bodies[b].cells[r][0] == 'G' for r in nb(q)): continue
            b2, q2 = tie(b, q)
            if q2 in d.bodies[b2].cells: continue
            d.bodies[b].cells[q] = ('G',); d.bodies[b2].cells[q2] = ('G',)
            e = d.check()
            del d.bodies[b].cells[q]; del d.bodies[b2].cells[q2]
            ok = not any(_key(x) not in bk for x in e)
            tested[(b, q)] = ok
            if ok:
                left -= need - {(x[2], x[1]) for x in e if x[0] == 'no_carrier'}
                if nd not in left: break
    rec = {'file': sys.argv[1], 'i': i, 'adj': ADJ, 'uncovered': c['uncovered'], 'left': sorted(left)}
    out.write(json.dumps(rec) + '\n'); print(i, c['uncovered'], 'left', len(left), flush=True)
    i += 1
print('next', i, '%.1fs' % (time.time() - t0))
