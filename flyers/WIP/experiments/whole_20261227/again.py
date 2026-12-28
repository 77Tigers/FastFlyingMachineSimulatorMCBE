"""The graphs of out/twist.jsonl once more with more steps, the lightest first: again.py BEST STEPS SEEDS"""
import json, sys; from twist import *
best, steps, seeds = map(int, sys.argv[1:4]); rows = [json.loads(l) for l in open(HERE + '/out/twist.jsonl')]; key = lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))); order = []
for r in sorted((r for r in rows if r['loads']), key=key):
    if r['graph'] not in order: order.append(r['graph'])
with ThreadPoolExecutor(8) as pool: got = list(pool.map(one, [((n, m, tuple(a), tuple(b)), steps, 1000 + s) for n, m, a, b in order[:best] for s in range(seeds)]))
open(HERE + '/out/twist.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
for r in sorted((r for r in got if r['loads']), key=key)[:12]: print(r['graph'], r['seed'], 'PL', max(r['loads']), r['loads'], flush=True)
