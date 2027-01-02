"""Asks the estimate about everything that was built today at 12,000 steps with one builder: lesson.py OUT LOG..  Lines as in tight_backs_20261229/ask.py."""
import collections, json, sys
from concurrent.futures import ThreadPoolExecutor
import forward, graphs, next_step
by = {}
for f in sys.argv[2:]:
    for r in map(json.loads, open(f)):
        if r.get('level') is None or r['steps'] != 12000 * len(r['words']) // 10: continue
        k = json.dumps([r['words'], r['a']]); by.setdefault(k, [f, []])[1].append(round(r['level'], 3))
def ask(k):
    w, a = json.loads(k); e = graphs.estimate(forward.EXE, (w, {(v, kind, s): c for v, kind, s, c in a})); return e and dict(speed=round(10 * w[0].count('1') / len(w[0]), 2), source=by[k][0], words=w, arrows=a, loads=e['loads'], strain=e['strain'], burden=e['burden'], built=by[k][1])
with ThreadPoolExecutor(14) as p, open(sys.argv[1], 'w') as f: print(len(by), sum(bool(r and f.write(json.dumps(r) + '\n')) for r in p.map(ask, by)))
