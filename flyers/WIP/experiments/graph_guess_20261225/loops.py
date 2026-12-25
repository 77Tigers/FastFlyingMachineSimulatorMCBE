"""All loops of three that weigh LIMIT or less in the logs of hood.py: loops.py LIMIT [LOG..]   One line per kind of graph and split of the loop: loop, front (segments, weight above 14 each, spare), too many, what the loop moves."""
import sys, json, glob, collections, family, bank
lim = int(sys.argv[1]); seen = {}; per = collections.Counter()
for f in sys.argv[2:] or glob.glob('out/l*/log.jsonl'):
    for x in open(f):
        r = json.loads(x); L = {s for q in r['reach'] for s in q[:2]}
        if len(L) != 3 or sum(r['loads'][s] for s in L) > lim: continue
        w, a = (r['w'], r['a']) if r.get('own') else bank.graph(r['file'])[:2]
        if len(w) != len(r['loads']): continue
        front = sorted(r['loads'][i] for i in range(len(w)) if i not in L); jobs = sum(c for *_, s, c in a if s in L); outer = sum(c for v, _, s, c in a if s in L and v not in L)
        key = tuple(sorted((r['loads'][s] for s in L))), tuple(front); per[key] += 1
        if key not in seen: seen[key] = (sum(max(0, y - 14) for y in r['loads']), sum(r['loads'][s] for s in L), [r['loads'][s] for s in sorted(L)], front, sum(front) - 14 * len(front), jobs, outer, sorted(q[2] for q in r['reach']), r['file'].replace('\\', '/'))
for k, v in sorted(seen.items(), key=lambda k: (k[1][0], k[1][1]))[:int(__import__('os').environ.get('TOP', 25))]: print(v[0], 'too many | loop', v[1], v[2], 'reach', v[7], '| front', v[3], v[4], '| loop moves', v[5], 'of them outside', v[6], '|', per[k], 'builds', v[8])
