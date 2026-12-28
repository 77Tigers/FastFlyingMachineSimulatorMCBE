"""The best of out/neat.jsonl (MOVES, LENGTH) for longer, still with the front parts held: neat_on.py MOVES LENGTH FAR BEST STEPS HEAT SEEDS"""
import json, os, subprocess, sys, collections; from concurrent.futures import ThreadPoolExecutor
from neat import HERE, LAB
m, L, far, best, steps = map(int, sys.argv[1:6]); heat = sys.argv[6]; seeds = int(sys.argv[7]); rows = [r for r in map(json.loads, open(HERE + '/out/neat.jsonl')) if r['loads'] and os.path.basename(r['file']).startswith(f'{m}_{L}_')]
key = lambda r: (max(r['loads']), r['loads'].count(max(r['loads']))); files = []; [files.append(r['file']) for r in sorted(rows, key=key) if r['file'] not in files]; field = ','.join('1' if s % L <= far else '0' for s in range(2 * L))
def one(j):
    f, s = j; said = subprocess.run([LAB, 'lab', f + '.t', f + '.flyer', '--phases', f'{steps}:{heat}:0:{field}', '--hold', os.environ.get('HOLD', str({2: 6, 3: 8, 4: 10}[m])), '--seed', str(s), '-o', f'{f}_on{steps}_{s}.flyer'], capture_output=True, text=True); return dict(file=f, on=f'{f}_on{steps}_{s}.flyer', steps=steps, heat=heat, loads=json.loads(said.stdout)['best'] if said.stdout.startswith('{') else None)
with ThreadPoolExecutor(8) as p: got = list(p.map(one, [(f, 50 + s) for s in range(seeds) for f in files[:best]]))
open(HERE + '/out/neat_on.jsonl', 'a').writelines(json.dumps(r) + '\n' for r in got); ok = [r for r in got if r['loads']]; print('PLs', sorted(collections.Counter(max(r['loads']) for r in ok).items()))
for r in sorted(ok, key=key)[:6]: print(os.path.basename(r['on']), 'PL', max(r['loads']), r['loads'][:L], r['loads'][L:], flush=True)
