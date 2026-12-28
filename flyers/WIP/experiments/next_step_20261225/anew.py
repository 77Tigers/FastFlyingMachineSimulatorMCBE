"""The size of a change: how many neighbouring segments must be made anew at once before a flyer becomes another one, and does not fall back?
anew.py EXE GRAPH.t OUT BUILDS PICK STEPS AFTER [STEPS_FIRST]    (EXE knows ANEW)
Makes BUILDS flyers of the graph in the folder OUT (those that are there already stay), takes the PICK lightest and the PICK heaviest, and makes 0, 1, 2.. segments of them anew,
STEPS placements for each number. What comes out is improved for AFTER placements, only with changes that make it no heavier. Every try is kept in OUT/tries.jsonl."""
import json, os, re, subprocess, sys
from concurrent.futures import ThreadPoolExecutor
import numpy as np
sys.path.append(os.path.join(os.path.dirname(os.path.abspath(__file__)), *4 * ['..'], 'tools'))
import graphs
exe, file, out = os.path.abspath(sys.argv[1]), sys.argv[2], sys.argv[3]; builds, pick, steps, after = map(int, sys.argv[4:8]); first = sys.argv[8] if len(sys.argv) > 8 else '12000'
os.makedirs(out, exist_ok=True); threads = int(os.environ.get('THREADS', 14)); weight = lambda loads: float(np.log(sum(1.6 ** l for l in loads)) / np.log(1.6))
def run(*more, env={}): return subprocess.run([exe, 'build', '--timing', file, '--builders', '1', *map(str, more)], capture_output=True, text=True, env={**os.environ, 'LEAN': '2.3', **env})
def build(seed):
    keep = f'{out}/{seed}.json'
    if not os.path.exists(keep):
        said = run('--steps', first, '--seed', seed, '-o', f'{out}/{seed}.flyer').stdout; loads = graphs.loads_in(said)
        json.dump(loads if loads and '(0 problems)' in said else None, open(keep, 'w'))
    return json.load(open(keep))
with ThreadPoolExecutor(threads) as pool: made = {s: l for s, l in zip(range(1, builds + 1), pool.map(build, range(1, builds + 1))) if l}
order = sorted(made, key=lambda s: weight(made[s])); n = len(made[order[0]]); w = [weight(made[s]) for s in order]
print(len(order), 'flyers of', n, 'segments; weight', ' '.join(f'{x:.2f}' for x in w)); print('PL', ' '.join(str(max(made[s])) for s in order))
chosen = {'light': order[:pick], 'heavy': order[-pick:]}; border = (w[pick - 1] + w[-pick]) / 2; print(f'light {w[pick - 1]:.2f} or less, heavy {w[-pick]:.2f} or more, the border is {border:.2f}')
def tries(job):
    s, k = job; said = run('--steps', steps, '--seed', 7001 + 2 * k, '--from', f'{out}/{s}.flyer', env={'ANEW': str(k), 'AFTER': str(after)}).stderr
    return [(int(c), int(used), None if x == '-' else float(x), None if pl == '-' else int(pl), [int(v) for v in who.split(',') if v]) for c, used, x, pl, who in re.findall(r'^ANEW \d+ (\d+) (\d+) (\S+) (\S+) ?(\S*)', said, re.M)]
jobs = [(s, k) for v in chosen.values() for s in v for k in range(n + 1)]
with ThreadPoolExecutor(threads) as pool: got = dict(zip(jobs, pool.map(tries, jobs)))
with open(f'{out}/tries.jsonl', 'a') as f:
    for (s, k), v in got.items(): f.write(json.dumps({'from': s, 'loads': made[s], 'anew': k, 'after': after, 'tries': v}) + '\n')
print('segments anew: tries, whole again | light at the end (per flyer) | as at the start (within 0.3) | lighter by 0.3 | middle change of weight | light ones per million placements')
for kind, v in chosen.items():
    print('from', kind)
    for k in range(n + 1):
        all_ = [(s, x) for s in v for x in got[s, k]]; ok = [(s, x) for s, x in all_ if x[2] is not None]
        if not ok: print(f'  {k}: {len(all_)} tries, none whole'); continue
        d = np.array([x[2] - weight(made[s]) for s, x in ok]); good = [x[2] < border for _, x in ok]; per = [np.mean([x[2] < border for t, x in ok if t == s] or [np.nan]) for s in v]
        print(f'  {k}: {len(all_):4d} {len(ok) / len(all_):4.0%} | {np.mean(good):4.0%} ({" ".join(f"{p:.0%}" for p in per)}) | {np.mean(abs(d) < .3):4.0%} | {np.mean(d < -.3):4.0%} | {np.median(d):+.2f} | {sum(good) / sum(x[1] for _, x in all_) * 1e6:.0f}')
