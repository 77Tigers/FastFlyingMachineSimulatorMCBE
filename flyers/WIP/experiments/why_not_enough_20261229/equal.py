"""One long build or many short ones for the same steps? From out/compare.jsonl (heat.exe, tune.exe .. whatever ran with SPOT=1000): the expected lightest of N short builds, exact over all choices of the builds there are, against the middle of the long ones."""
import sys; import compare, next_step; import json, collections, itertools, statistics as st
by = collections.defaultdict(lambda: collections.defaultdict(dict))
for l in open('out/compare.jsonl'):
    r = json.loads(l)
    if not r.get('loads') or r['exe'] not in ('heat.exe', 'dear.exe', 'lag.exe', 'few.exe') or r['way'] not in ('SPOT=1000', 'SPOT=1000,HEAT=0.05'): continue
    by[r['graph']][r['factor']][r['way'], r['seed']] = next_step.level(r['loads'])
def least(xs, n):
    xs = sorted(xs); k = len(xs); return sum(x * (((k - i) / k) ** n - ((k - i - 1) / k) ** n) for i, x in enumerate(xs))
for g, f in by.items():
    print(f'{g:32}', ' '.join(f"{k}: n{len(v)} {sum(v.values())/len(v):.2f} |32:{least(list(v.values()), 32/k):.2f}" for k, v in sorted(f.items())))
