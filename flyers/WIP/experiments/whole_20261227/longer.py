"""The best graphs of out/copies.jsonl (or timings FILE.t ..) with more steps: longer.py STEPS SEEDS BEST MOVES | longer.py STEPS SEEDS FILE.t .."""
import json, sys; from paths import *
steps, seeds = map(int, sys.argv[1:3])
if sys.argv[3].endswith('.t'): files = [os.path.join(HERE, f[:-2]) for f in sys.argv[3:]]
else:
    best, m = map(int, sys.argv[3:5]); rows = [r for r in map(json.loads, open(HERE + '/out/copies.jsonl')) if r['loads'] and r['text'].split()[1].count('1') == m]; files = []
    for r in sorted(rows, key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads'])))): files += [r['file']] * (r['file'] not in files)
    files = files[:best]
def one(j): return dict(file=j[0], text=open(j[0] + '.t').read(), steps=steps, seed=j[1], loads=build(j[0], steps, j[1]))
with ThreadPoolExecutor(8) as pool: got = [r for r in pool.map(one, [(f, 100 + s) for f in files for s in range(seeds)]) if r['loads']]
open(HERE + '/out/copies.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got)
for r in sorted(got, key=lambda r: (max(r['loads']), r['loads'].count(max(r['loads'])))): print(os.path.basename(r['file']), r['seed'], 'PL', max(r['loads']), r['loads'], flush=True)
